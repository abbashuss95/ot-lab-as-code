##! OT lab detections for Zeek.
##!
##! Zeek already understands Modbus: it writes every request to modbus.log and
##! lists masters and slaves in known_modbus.log. This script adds four notices
##! (they land in notice.log) for things that should not happen in this plant.

@load base/frameworks/notice
@load base/protocols/modbus
@load policy/protocols/modbus/known-masters-slaves
@load policy/misc/stats

# Logs as one JSON object per line, easy to read for people and for the HMI.
redef LogAscii::use_json = T;
redef Stats::report_interval = 10 sec;

module OTLab;

export {
	redef enum Notice::Type += {
		## A device that is not an approved master sent a Modbus request.
		Unknown_Modbus_Client,
		## Someone asked the PLC for its vendor, model and version (function 43/14).
		Device_Identification_Read,
		## A holding register (a setting, such as a setpoint) was written by an unapproved host.
		Unauthorized_Register_Write,
		## A coil (an on/off command, such as auto mode or a pump) was written by an unapproved host.
		Unauthorized_Coil_Write,
		## Diagnostics sub-function 4, Force Listen Only Mode: the PLC stops answering.
		Listen_Only_Command,
	};

	## Devices allowed to send Modbus commands. Add your engineering workstation here.
	option modbus_masters: set[addr] = { 10.77.0.20 };

	## How long to wait before raising the same notice again for the same device.
	option repeat_after = 30 sec;
}

function raise(n: Notice::Type, c: connection, msg: string, sub: string)
	{
	NOTICE([$note=n, $conn=c, $msg=msg, $sub=sub,
	        $identifier=cat(n, c$id$orig_h, sub), $suppress_for=repeat_after]);
	}

event modbus_message(c: connection, headers: ModbusHeaders, is_orig: bool)
	{
	if ( ! is_orig || c$id$orig_h in modbus_masters )
		return;
	NOTICE([$note=Unknown_Modbus_Client, $conn=c,
	        $msg=fmt("%s is talking Modbus to %s but is not an approved master", c$id$orig_h, c$id$resp_h),
	        $identifier=cat(c$id$orig_h, c$id$resp_h), $suppress_for=10 min]);
	}

event modbus_encap_interface_transport_request(c: connection, headers: ModbusHeaders, mei_type: count, data: string)
	{
	if ( mei_type == 14 )
		raise(Device_Identification_Read, c,
		      fmt("%s read the device identification of %s", c$id$orig_h, c$id$resp_h), "43/14");
	}

function register_write(c: connection, function_name: string, address: count, values: string)
	{
	if ( c$id$orig_h in modbus_masters )
		return;
	raise(Unauthorized_Register_Write, c,
	      fmt("%s wrote holding register %d = %s on %s (%s), and is not an approved master",
	          c$id$orig_h, address, values, c$id$resp_h, function_name), fmt("hr%d", address));
	}

function coil_write(c: connection, function_name: string, address: count, values: string)
	{
	if ( c$id$orig_h in modbus_masters )
		return;
	raise(Unauthorized_Coil_Write, c,
	      fmt("%s wrote coil %d = %s on %s (%s), and is not an approved master",
	          c$id$orig_h, address, values, c$id$resp_h, function_name), fmt("coil%d", address));
	}

event modbus_write_single_register_request(c: connection, headers: ModbusHeaders, address: count, value: count)
	{
	register_write(c, "Write Single Register", address, cat(value));
	}

event modbus_write_multiple_registers_request(c: connection, headers: ModbusHeaders, start_address: count, registers: ModbusRegisters)
	{
	register_write(c, "Write Multiple Registers", start_address, cat(registers));
	}

event modbus_write_single_coil_request(c: connection, headers: ModbusHeaders, address: count, value: bool)
	{
	coil_write(c, "Write Single Coil", address, value ? "ON" : "OFF");
	}

event modbus_write_multiple_coils_request(c: connection, headers: ModbusHeaders, start_address: count, coils: ModbusCoils)
	{
	coil_write(c, "Write Multiple Coils", start_address, cat(coils));
	}

event modbus_diagnostics_request(c: connection, headers: ModbusHeaders, subfunction: count, data: string)
	{
	if ( subfunction == 4 )
		raise(Listen_Only_Command, c,
		      fmt("%s told %s to stop answering (Diagnostics: Force Listen Only Mode)", c$id$orig_h, c$id$resp_h), "8/4");
	}
