# Sample data from one recorded run

Recorded from the running lab with `python -m otlab.selftest --baseline 30 --watch 35`: 30 seconds of normal operation, then the four scenarios, each followed by Restore normal from the HMI.

> **بالعربي:** بيانات مسجّلة من تشغيل حقيقي للمختبر: 30 ثانية تشغيل طبيعي، بعدها الأربع سيناريوهات، وبعد كل واحد ضغطة "رجّع الوضع الطبيعي".

| File | What it is |
|---|---|
| `ot-lab.pcap` | Every packet to and from the PLC, recorded by Suricata. Open it in Wireshark. |
| `logs/suricata/eve.json` | Suricata's alerts (other event types removed). |
| `logs/zeek/notice.log` | Zeek's OT lab notices. |
| `logs/zeek/known_modbus.log` | Devices Zeek saw as Modbus masters and slaves. |
| `logs/zeek/modbus.log` | Modbus requests. Trimmed: the first 24 HMI polls, then only the intruder's requests. |

All addresses are in the lab's own network, 10.77.0.0/24. Nothing here comes from a real plant.

The example report in [../examples](../examples) is built from these logs by `python scripts/build_docs.py`.
