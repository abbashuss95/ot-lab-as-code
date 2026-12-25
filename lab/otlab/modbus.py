"""A very small Modbus TCP server and client, written with the Python standard library only.

It supports what the lab needs and nothing more:

  1  Read Coils                  5  Write Single Coil
  2  Read Discrete Inputs        6  Write Single Register
  3  Read Holding Registers     15  Write Multiple Coils
  4  Read Input Registers       16  Write Multiple Registers
  8  Diagnostics (sub-functions 0 echo, 1 restart communications, 4 force listen-only)
 43  Read Device Identification (MEI type 14, basic objects)

Modbus TCP has no login and no encryption. Anyone who can reach port 502 can read
and write. That is the point of this lab: the monitoring has to catch what the
protocol itself allows.
"""

from __future__ import annotations

import socket
import socketserver
import struct
import threading
from dataclasses import dataclass, field

READ_COILS = 1
READ_DISCRETE_INPUTS = 2
READ_HOLDING_REGISTERS = 3
READ_INPUT_REGISTERS = 4
WRITE_SINGLE_COIL = 5
WRITE_SINGLE_REGISTER = 6
DIAGNOSTICS = 8
WRITE_MULTIPLE_COILS = 15
WRITE_MULTIPLE_REGISTERS = 16
ENCAPSULATED_INTERFACE = 43

DIAG_RETURN_QUERY = 0
DIAG_RESTART_COMMUNICATIONS = 1
DIAG_FORCE_LISTEN_ONLY = 4
MEI_READ_DEVICE_ID = 14

ILLEGAL_FUNCTION = 1
ILLEGAL_DATA_ADDRESS = 2
ILLEGAL_DATA_VALUE = 3

FUNCTION_NAMES = {
    READ_COILS: "Read Coils",
    READ_DISCRETE_INPUTS: "Read Discrete Inputs",
    READ_HOLDING_REGISTERS: "Read Holding Registers",
    READ_INPUT_REGISTERS: "Read Input Registers",
    WRITE_SINGLE_COIL: "Write Single Coil",
    WRITE_SINGLE_REGISTER: "Write Single Register",
    DIAGNOSTICS: "Diagnostics",
    WRITE_MULTIPLE_COILS: "Write Multiple Coils",
    WRITE_MULTIPLE_REGISTERS: "Write Multiple Registers",
    ENCAPSULATED_INTERFACE: "Read Device Identification",
}


class ModbusError(Exception):
    """The device answered with a Modbus exception, or did not answer properly."""


@dataclass
class DataBank:
    """The four Modbus data tables. The PLC logic reads and writes these directly."""

    coils: list[bool] = field(default_factory=lambda: [False] * 16)
    discrete_inputs: list[bool] = field(default_factory=lambda: [False] * 16)
    holding_registers: list[int] = field(default_factory=lambda: [0] * 16)
    input_registers: list[int] = field(default_factory=lambda: [0] * 16)
    lock: threading.RLock = field(default_factory=threading.RLock)


def _pack_bits(bits: list[bool]) -> bytes:
    out = bytearray((len(bits) + 7) // 8)
    for i, bit in enumerate(bits):
        if bit:
            out[i // 8] |= 1 << (i % 8)
    return bytes(out)


def _unpack_bits(data: bytes, count: int) -> list[bool]:
    return [bool(data[i // 8] >> (i % 8) & 1) for i in range(count)]


class Device:
    """Answers Modbus requests against a DataBank.

    on_write(kind, address, values, peer) is called after every successful write, so the
    PLC can log who changed what. listen_only mirrors the Modbus "listen only" state:
    the device keeps running but stops answering, until it gets a restart request.
    """

    def __init__(self, bank: DataBank, identity: dict[int, str], unit_id: int = 1, on_write=None, on_diag=None):
        self.bank = bank
        self.identity = identity
        self.unit_id = unit_id
        self.on_write = on_write
        self.on_diag = on_diag
        self.listen_only = False

    def handle(self, pdu: bytes, peer: str = "") -> bytes | None:
        """Return the response PDU, or None when the device stays silent."""
        if not pdu:
            return None
        function = pdu[0]
        if self.listen_only and not (
            function == DIAGNOSTICS and len(pdu) >= 3 and struct.unpack(">H", pdu[1:3])[0] == DIAG_RESTART_COMMUNICATIONS
        ):
            return None
        try:
            return self._dispatch(function, pdu[1:], peer)
        except _Exception as exc:
            return bytes([function | 0x80, exc.code])
        except (struct.error, IndexError):
            return bytes([function | 0x80, ILLEGAL_DATA_VALUE])

    def _dispatch(self, function: int, body: bytes, peer: str) -> bytes | None:
        bank = self.bank
        if function in (READ_COILS, READ_DISCRETE_INPUTS):
            address, count = struct.unpack(">HH", body[:4])
            table = bank.coils if function == READ_COILS else bank.discrete_inputs
            _check_range(table, address, count, 2000)
            with bank.lock:
                data = _pack_bits(table[address : address + count])
            return bytes([function, len(data)]) + data
        if function in (READ_HOLDING_REGISTERS, READ_INPUT_REGISTERS):
            address, count = struct.unpack(">HH", body[:4])
            table = bank.holding_registers if function == READ_HOLDING_REGISTERS else bank.input_registers
            _check_range(table, address, count, 125)
            with bank.lock:
                values = table[address : address + count]
            return bytes([function, 2 * count]) + struct.pack(f">{count}H", *values)
        if function == WRITE_SINGLE_COIL:
            address, raw = struct.unpack(">HH", body[:4])
            if raw not in (0x0000, 0xFF00):
                raise _Exception(ILLEGAL_DATA_VALUE)
            _check_range(bank.coils, address, 1, 1)
            with bank.lock:
                bank.coils[address] = raw == 0xFF00
            self._written("coil", address, [raw == 0xFF00], peer)
            return bytes([function]) + body[:4]
        if function == WRITE_SINGLE_REGISTER:
            address, value = struct.unpack(">HH", body[:4])
            _check_range(bank.holding_registers, address, 1, 1)
            with bank.lock:
                bank.holding_registers[address] = value
            self._written("holding register", address, [value], peer)
            return bytes([function]) + body[:4]
        if function == WRITE_MULTIPLE_COILS:
            address, count, nbytes = struct.unpack(">HHB", body[:5])
            _check_range(bank.coils, address, count, 1968)
            values = _unpack_bits(body[5 : 5 + nbytes], count)
            with bank.lock:
                bank.coils[address : address + count] = values
            self._written("coil", address, values, peer)
            return bytes([function]) + body[:4]
        if function == WRITE_MULTIPLE_REGISTERS:
            address, count, nbytes = struct.unpack(">HHB", body[:5])
            _check_range(bank.holding_registers, address, count, 123)
            if nbytes != 2 * count:
                raise _Exception(ILLEGAL_DATA_VALUE)
            values = list(struct.unpack(f">{count}H", body[5 : 5 + nbytes]))
            with bank.lock:
                bank.holding_registers[address : address + count] = values
            self._written("holding register", address, values, peer)
            return bytes([function]) + body[:4]
        if function == DIAGNOSTICS:
            (sub,) = struct.unpack(">H", body[:2])
            data = body[2:]
            if sub == DIAG_RETURN_QUERY:
                return bytes([function]) + body
            if sub == DIAG_RESTART_COMMUNICATIONS:
                was_silent = self.listen_only
                self.listen_only = False
                if self.on_diag:
                    self.on_diag("restart communications", peer)
                # Modbus sends no reply when leaving listen-only mode, and echoes otherwise.
                return None if was_silent else bytes([function]) + body[:2] + data
            if sub == DIAG_FORCE_LISTEN_ONLY:
                self.listen_only = True
                if self.on_diag:
                    self.on_diag("force listen only", peer)
                return None  # the standard says this request gets no response
            raise _Exception(ILLEGAL_FUNCTION)
        if function == ENCAPSULATED_INTERFACE:
            mei, code, first = body[0], body[1], body[2]
            if mei != MEI_READ_DEVICE_ID or code not in (1, 2, 3, 4):
                raise _Exception(ILLEGAL_FUNCTION)
            objects = [(k, v) for k, v in sorted(self.identity.items()) if k >= first]
            payload = bytearray([function, mei, code, 0x01, 0x00, 0x00, len(objects)])
            for key, text in objects:
                raw = text.encode()
                payload += bytes([key, len(raw)]) + raw
            return bytes(payload)
        raise _Exception(ILLEGAL_FUNCTION)

    def _written(self, kind: str, address: int, values: list, peer: str) -> None:
        if self.on_write:
            self.on_write(kind, address, values, peer)


class _Exception(Exception):
    def __init__(self, code: int):
        super().__init__(code)
        self.code = code


def _check_range(table: list, address: int, count: int, limit: int) -> None:
    if not 1 <= count <= limit:
        raise _Exception(ILLEGAL_DATA_VALUE)
    if address + count > len(table):
        raise _Exception(ILLEGAL_DATA_ADDRESS)


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    data = b""
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:
            raise ConnectionError("connection closed")
        data += chunk
    return data


class _Handler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        device: Device = self.server.device  # type: ignore[attr-defined]
        peer = self.client_address[0]
        sock: socket.socket = self.request
        sock.settimeout(300)
        while True:
            try:
                header = _recv_exact(sock, 7)
                tid, pid, length, unit = struct.unpack(">HHHB", header)
                if pid != 0 or not 2 <= length <= 254:
                    return
                pdu = _recv_exact(sock, length - 1)
            except (ConnectionError, TimeoutError, OSError):
                return
            if unit not in (device.unit_id, 0, 255):
                continue  # not for us: a real gateway would answer "target failed", we stay quiet
            reply = device.handle(pdu, peer)
            if reply is None:
                continue
            try:
                sock.sendall(struct.pack(">HHHB", tid, 0, len(reply) + 1, unit) + reply)
            except OSError:
                return


class ModbusServer(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], device: Device):
        super().__init__(address, _Handler)
        self.device = device


class ModbusClient:
    """Blocking Modbus TCP client. One request at a time."""

    def __init__(self, host: str, port: int = 502, unit_id: int = 1, timeout: float = 3.0):
        self.host, self.port, self.unit_id, self.timeout = host, port, unit_id, timeout
        self.sock: socket.socket | None = None
        self._tid = 0

    def connect(self) -> ModbusClient:
        self.sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
        return self

    def close(self) -> None:
        if self.sock:
            self.sock.close()
            self.sock = None

    def __enter__(self) -> ModbusClient:
        return self.connect()

    def __exit__(self, *exc) -> None:
        self.close()

    def request(self, pdu: bytes, expect_reply: bool = True) -> bytes | None:
        if self.sock is None:
            self.connect()
        assert self.sock is not None
        self._tid = (self._tid + 1) % 0x10000
        self.sock.sendall(struct.pack(">HHHB", self._tid, 0, len(pdu) + 1, self.unit_id) + pdu)
        if not expect_reply:
            return None
        header = _recv_exact(self.sock, 7)
        _, _, length, _ = struct.unpack(">HHHB", header)
        reply = _recv_exact(self.sock, length - 1)
        if reply[0] & 0x80:
            raise ModbusError(f"device returned exception code {reply[1]} for function {reply[0] & 0x7F}")
        return reply

    def read_coils(self, address: int, count: int) -> list[bool]:
        reply = self.request(struct.pack(">BHH", READ_COILS, address, count))
        return _unpack_bits(reply[2:], count)

    def read_discrete_inputs(self, address: int, count: int) -> list[bool]:
        reply = self.request(struct.pack(">BHH", READ_DISCRETE_INPUTS, address, count))
        return _unpack_bits(reply[2:], count)

    def read_holding_registers(self, address: int, count: int) -> list[int]:
        reply = self.request(struct.pack(">BHH", READ_HOLDING_REGISTERS, address, count))
        return list(struct.unpack(f">{count}H", reply[2 : 2 + 2 * count]))

    def read_input_registers(self, address: int, count: int) -> list[int]:
        reply = self.request(struct.pack(">BHH", READ_INPUT_REGISTERS, address, count))
        return list(struct.unpack(f">{count}H", reply[2 : 2 + 2 * count]))

    def write_coil(self, address: int, value: bool) -> None:
        self.request(struct.pack(">BHH", WRITE_SINGLE_COIL, address, 0xFF00 if value else 0))

    def write_register(self, address: int, value: int) -> None:
        self.request(struct.pack(">BHH", WRITE_SINGLE_REGISTER, address, value))

    def write_registers(self, address: int, values: list[int]) -> None:
        pdu = struct.pack(f">BHHB{len(values)}H", WRITE_MULTIPLE_REGISTERS, address, len(values), 2 * len(values), *values)
        self.request(pdu)

    def diagnostics(self, sub: int, data: int = 0, expect_reply: bool = True) -> bytes | None:
        return self.request(struct.pack(">BHH", DIAGNOSTICS, sub, data), expect_reply=expect_reply)

    def read_device_identification(self) -> dict[int, str]:
        reply = self.request(bytes([ENCAPSULATED_INTERFACE, MEI_READ_DEVICE_ID, 1, 0]))
        count, pos, out = reply[6], 7, {}
        for _ in range(count):
            key, size = reply[pos], reply[pos + 1]
            out[key] = reply[pos + 2 : pos + 2 + size].decode(errors="replace")
            pos += 2 + size
        return out
