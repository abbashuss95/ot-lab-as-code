# ot-lab-as-code

**A small OT plant you can attack and watch, from the defender's side.** One command starts a water tank PLC, an operator screen, an "intruder laptop" and two network sensors (Suricata and Zeek). Press a button to run an attack, watch the tank overflow, and see which sensor caught it and which NCA OTCC control would have stopped it.

[![ci](https://github.com/abbashuss95/ot-lab-as-code/actions/workflows/ci.yml/badge.svg)](https://github.com/abbashuss95/ot-lab-as-code/actions/workflows/ci.yml)
[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/abbashuss95/ot-lab-as-code?quickstart=1)

> **ملخص بالعربي:** مختبر OT صغير يشتغل بأمر واحد: PLC وهمي يتحكم بخزان ماء على Modbus، وشاشة مشغّل (HMI)، و"لابتوب مهاجم"، وحسّاسين يراقبون الشبكة (Suricata وZeek). تضغط زر يشغّل هجوم، تشوف الخزان يفيض، وتشوف أي حسّاس كشف الهجوم، ورقمه في MITRE ATT&CK for ICS، ووش ضابط OTCC اللي كان بيمنعه. ما تحتاج تكتب أي كود: كل شي أزرار في المتصفح، وفيه تقرير HTML وملف Excel جاهز لشغل الـ GRC. المختبر كله وهمي ومعزول، وما يلمس أي جهاز حقيقي.

![The operator screen during scenario 2: the tank is overflowing and both sensors have raised alerts](docs/images/hmi.png)

*The operator screen during scenario 2. Someone changed the pump start level to 120 %, the tank is overflowing, and Suricata and Zeek both raised alerts.*

---

## Who it is for

| You are | You get |
|---|---|
| **New to OT security** | A plant you can break safely. You see what an attack looks like on the operator's screen and on the network, without any hardware or coding. |
| **GRC or compliance** | One page per attack in plain words, the OTCC controls that would prevent or detect it, and an Excel report you can drop into a training deck or a gap assessment. |
| **SOC or OT engineer** | Working Suricata rules and a Zeek script for Modbus, a recorded capture, and a lab to test your own detections against. |

## Try it in 5 minutes

There are three ways. Pick the first one that works for you.

### 1. Just look, nothing to install

Everything the lab produces is already in this repository:

- [The example report](docs/images/report.png) (picture) and [the same report as Excel](examples/lab-report.xlsx). Download `examples/lab-report.html` and open it in your browser for the full page.
- [The four attack scenarios](scenarios/README.md), one page each.
- [A recorded capture](samples/ot-lab.pcap) of the whole run, ready for Wireshark, and the [alerts it produced](samples/logs/).

### 2. In your browser with GitHub Codespaces (no Docker on your computer)

1. Press the **Open in GitHub Codespaces** button above, then **Create new codespace**.
2. Wait 2 to 4 minutes. The lab starts by itself.
3. Open the **Ports** tab at the bottom. Click the globe next to port **8080** (operator screen) and port **8081** (intruder laptop).

Codespaces is free for a monthly allowance of hours on personal accounts. Stop the codespace when you finish.

### 3. On your own computer with Docker

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows, Mac or Linux), and about 1.5 GB of disk for the images.

1. Download this repository (green **Code** button, then **Download ZIP**) and unzip it, or `git clone` it.
2. Open a terminal in the folder and run:

   ```bash
   docker compose up -d
   ```

   The first run downloads Suricata and Zeek, which takes a few minutes. After that it starts in seconds.
3. Open **http://localhost:8080** (the operator screen) and **http://localhost:8081** (the intruder laptop) side by side.

When you are done, `docker compose down -v` stops the lab and deletes everything it created.

## What to do once it is running

```mermaid
flowchart LR
    A["1. Watch the tank<br/>on the operator screen<br/>(no alerts)"] --> B["2. Press a scenario<br/>on the intruder laptop"]
    B --> C["3. Watch the tank<br/>and the alert list"]
    C --> D["4. Press Restore normal<br/>(no alert: the HMI is allowed)"]
    D --> E["5. Open the report<br/>or download Excel"]
```

1. **Watch the tank for a minute.** The pump starts at 80 % and stops at 30 %, so the level goes up and down. The alert list stays empty: this screen is the approved Modbus master.
2. **Open the intruder laptop page and press a scenario.**
3. **Go back to the operator screen** and watch the tank and the alerts. Each alert shows the sensor, what happened, the scenario number and the ATT&CK for ICS technique.
4. **Press Restore normal.** It writes the same registers the attacker changed, but from the HMI, so it raises no alert. That is the whole idea of an allowlist.
5. **Open the report** (top right) or **Download Excel**. It shows, per scenario, whether Suricata and Zeek caught it and which OTCC controls apply.

| The intruder laptop | When the PLC goes silent (scenario 4) |
|---|---|
| ![Intruder laptop page with one button per scenario](docs/images/intruder.png) | ![Operator screen with a red banner: no answer from the PLC](docs/images/hmi-silent.png) |

Both pages switch to Arabic with one button, and work on a phone:

| بالعربي | On a phone |
|---|---|
| ![Operator screen in Arabic](docs/images/hmi-ar.png) | <img src="docs/images/hmi-mobile.png" alt="Operator screen on a phone" width="260"> |

## The four attack scenarios

| # | Scenario | What the attacker does | ATT&CK for ICS | Caught by |
|---|---|---|---|---|
| 1 | [Find the PLC and ask what it is](scenarios/1-recon.md) | Port scan, read the device identity, read every register | T0846, T0888, T0861 | Suricata + Zeek |
| 2 | [Raise the pump start level above the top of the tank](scenarios/2-setpoint.md) | Writes 1200 (120 %) to the start level, so the pump never starts | T1692.001, T0836, T0879 | Suricata + Zeek |
| 3 | [Switch the pump to manual and turn it off](scenarios/3-pump-stop.md) | Writes two coils: auto mode off, pump off | T1692.001, T0831, T0879 | Suricata + Zeek |
| 4 | [Make the PLC go silent](scenarios/4-listen-only.md) | Sends Modbus "force listen only": the PLC stops answering the HMI | T1692.001, T0814, T0815 | Suricata + Zeek |

Every scenario page explains what happened in plain words (English and Arabic), shows the exact rule that caught it, lists the OTCC controls that would prevent, detect or recover from it, and ends with a small exercise.

## What is inside

```mermaid
flowchart LR
    YOU(["You, in the browser"])
    subgraph net["Lab network 10.77.0.0/24, inside Docker"]
        HMI["Operator screen (HMI)<br/>10.77.0.20<br/>approved Modbus master"]
        INT["Intruder laptop<br/>10.77.0.66<br/>not approved"]
        PLC["PLC: water tank controller<br/>10.77.0.10, Modbus TCP 502"]
        SENS["Suricata and Zeek<br/>see every packet of the PLC,<br/>like a SPAN port"]
    end
    YOU --> HMI
    YOU --> INT
    HMI -- "reads every second,<br/>Restore writes" --> PLC
    INT -- "attack scenarios" --> PLC
    PLC -. "copy of the traffic" .-> SENS
    SENS -- "alerts" --> HMI
```

| Part | What it is | Where |
|---|---|---|
| **PLC** | A simulated water tank controller that speaks real Modbus TCP. 1000-litre tank, inlet valve, drain pump, start and stop levels. | [lab/otlab/plc.py](lab/otlab/plc.py) |
| **Operator screen (HMI)** | Reads the PLC once a second, shows the tank and the sensors' alerts, builds the report. | [lab/otlab/hmi.py](lab/otlab/hmi.py) |
| **Intruder laptop** | Runs the four scenarios from a web page (or the command line). | [lab/otlab/intruder.py](lab/otlab/intruder.py) |
| **Suricata** | Network IDS with six Modbus rules. | [sensors/suricata/ot-lab.rules](sensors/suricata/ot-lab.rules) |
| **Zeek** | Network monitor. Writes `modbus.log` for every request, lists masters and slaves in `known_modbus.log`, and raises five notices. | [sensors/zeek/ot-lab.zeek](sensors/zeek/ot-lab.zeek) |
| **Scenario catalog** | One file with every scenario, ATT&CK technique, rule and OTCC control. The pages, report and tests read it. | [lab/otlab/catalog.py](lab/otlab/catalog.py) |

The lab code uses only the Python standard library: nothing to install inside the containers, and easy to read. Docker images are pinned: `python:3.12-slim`, `jasonish/suricata:7.0.17`, `zeek/zeek:7.0.11` (all have amd64 and arm64 builds).

### How an attack gets caught

```mermaid
sequenceDiagram
    participant I as Intruder 10.77.0.66
    participant P as PLC 10.77.0.10
    participant S as Suricata and Zeek
    participant H as HMI 10.77.0.20
    I->>P: Modbus function 6: write holding register 0 = 1200
    P-->>I: OK (Modbus has no login)
    Note over S: same packet, copied from the PLC's interface
    S->>S: writer 10.77.0.66 is not in MODBUS_MASTERS
    S->>H: alert 9000201 and notice Unauthorized_Register_Write
    H->>P: reads every second: pump stays off, level rises
    Note over H: high level alarm, then overflow
```

## For GRC: what you can take from it

- **The report** (`/report` on the operator screen, or [examples/lab-report.xlsx](examples/lab-report.xlsx)) has three sheets: coverage per scenario, OTCC controls with their role (prevent, detect, recover), and every alert.
- **The finding in plain words** for each scenario, in English and Arabic, ready for a slide. For example: *"A process setting was changed from a device that should never send commands. Commands should only come from the HMI or engineering workstation, and a change from anywhere else should be detected and investigated."*
- **OTCC controls used:** 2-2-1-6, 2-3-1-4, 2-3-1-7, 2-3-1-11, 2-4-1-1, 2-4-1-6, 2-4-1-14, 2-5-1-3, 2-11-1-7, 2-11-1-8, 2-12-1-3, 2-12-1-5. Titles are short paraphrases from the otcc-mapping project, not the official NCA text.
- **A test of "detect" claims:** the lab shows the difference between "we have an IDS" and "this specific write from an unapproved device raised an alert within a second".

![The report: each scenario, whether Suricata and Zeek caught it, and the OTCC controls](docs/images/report.png)

## Check that everything works

One command runs all four scenarios, presses Restore after each, and checks that both sensors caught every one and that normal operation stayed quiet:

```bash
docker compose exec hmi python -m otlab.selftest
```

```
#  Scenario                                                Suricata  Zeek
1  Find the PLC and ask what it is                         yes       yes
2  Raise the pump start level above the top of the tank    yes       yes
3  Switch the pump to manual and turn it off               yes       yes
4  Make the PLC go silent                                  yes       yes

PASS: every scenario was caught by both sensors, and normal operation stayed quiet.
```

GitHub Actions runs the same check on every push, plus a replay of the recorded capture through Suricata and Zeek. See [.github/workflows/ci.yml](.github/workflows/ci.yml).

## Use the traffic in other tools

The operator screen has a **Download the traffic (pcap)** button. Suricata records everything the PLC sends and receives.

- Open it in **Wireshark** and filter `modbus`. Compare the HMI's reads with the intruder's writes.
- Feed it to **pcap2inventory** to build an asset inventory and a draft of IEC 62443 zones and conduits from the lab traffic.

More in [docs/use-the-capture.md](docs/use-the-capture.md).

## Change it

- **Allow another device to send commands** (for example an engineering workstation): add its address to `MODBUS_MASTERS` in [sensors/suricata/suricata.yaml](sensors/suricata/suricata.yaml) and to `modbus_masters` in [sensors/zeek/ot-lab.zeek](sensors/zeek/ot-lab.zeek), then `docker compose restart suricata zeek`.
- **Add a scenario:** add a function in `intruder.py`, an entry in `catalog.py`, a rule, then run `python scripts/build_docs.py` to regenerate the pages.
- **Write your own detection:** edit the rules or the Zeek script, restart the sensors, run the scenario again. `docker compose logs suricata zeek` shows errors.

## Good to know

- **Lab only.** Everything runs inside Docker on a private network. The intruder can only reach the simulated PLC. Never point the scenarios at real equipment: Modbus has no login, so a real PLC would accept the same writes.
- **A simulated PLC, not OpenPLC.** The PLC is a small Python program so the lab starts with one command and no setup. It speaks standard Modbus TCP, so any Modbus tool works against it.
- **Zeek uses its built-in Modbus analyzer.** CISA's ICSNPP plugins add more detail and are a good next step; they are not included because they are built from GitHub at install time.
- **Tested** on Linux with Docker 29 and Compose 5, end to end. Docker Desktop on Windows and Mac and GitHub Codespaces use the same Linux containers, but were not tested by hand.
- **Problems?** See [docs/FAQ.md](docs/FAQ.md): port already in use, network range clash, sensor lights red.

## Words you will see

PLC, HMI, Modbus, coil, register, master, SPAN, IDS, zone, conduit: short definitions in English and Arabic in [docs/glossary.md](docs/glossary.md).

## Related projects

- **otcc-mapping:** NCA OTCC controls as open data, mapped to IEC 62443 and NIST 800-82. The control titles in this lab come from there.
- **pcap2inventory:** turns a capture like the one this lab records into an asset inventory and a zones-and-conduits draft.

## License

MIT, see [LICENSE](LICENSE).

ATT&CK technique IDs and names: © The MITRE Corporation. This work is reproduced and distributed with the permission of The MITRE Corporation. ATT&CK is a registered trademark of The MITRE Corporation. OTCC is published by the National Cybersecurity Authority of Saudi Arabia; the control titles here are short paraphrases, not the official text. This project is not affiliated with MITRE or NCA.
