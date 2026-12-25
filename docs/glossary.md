# Glossary · قاموس المصطلحات

Short definitions of the words used in this lab. Each one says what it means here.

| Term | English | بالعربي |
|---|---|---|
| **OT** | Operational technology: the computers and networks that run physical processes, like pumps, valves and turbines. | التقنيات التشغيلية: الأجهزة والشبكات اللي تشغّل العمليات الفيزيائية مثل المضخات والصمامات والتوربينات. |
| **ICS** | Industrial control system: the PLCs, HMIs and servers that control a plant. | نظام التحكم الصناعي: الـ PLC والـ HMI والسيرفرات اللي تتحكم بالمصنع. |
| **PLC** | Programmable logic controller: a small rugged computer that reads sensors and drives equipment. Here it controls the tank's pump. | المتحكم المنطقي القابل للبرمجة: كمبيوتر صغير يقرا الحساسات ويشغّل المعدات. هنا يتحكم بمضخة الخزان. |
| **HMI** | Human-machine interface: the operator's screen. Here it shows the tank and the alerts. | واجهة المشغّل: الشاشة اللي يشوف منها المشغّل العملية. هنا تعرض الخزان والتنبيهات. |
| **Engineering workstation** | The computer engineers use to program PLCs. Usually allowed to send commands too. | محطة الهندسة: الكمبيوتر اللي يبرمج فيه المهندسين الـ PLC. عادة مسموح له يرسل أوامر. |
| **Modbus TCP** | A simple, old industrial protocol on TCP port 502. No login and no encryption. | بروتوكول صناعي قديم وبسيط على منفذ 502. ما فيه تسجيل دخول ولا تشفير. |
| **Master / client** | The device that asks (reads or writes). Here, the HMI. | الجهاز اللي يسأل أو يأمر (يقرا أو يكتب). هنا الـ HMI. |
| **Slave / server** | The device that answers. Here, the PLC. | الجهاز اللي يرد. هنا الـ PLC. |
| **Coil** | A Modbus on/off value you can write, like "pump in automatic mode". | قيمة تشغيل/إطفاء في Modbus تقدر تكتبها، مثل "المضخة على أوتوماتيك". |
| **Discrete input** | A Modbus on/off value you can only read, like "high level alarm". | قيمة تشغيل/إطفاء تنقرا بس، مثل "إنذار المستوى العالي". |
| **Holding register** | A Modbus number you can write, like a setpoint. | رقم في Modbus تقدر تكتبه، مثل نقطة الضبط. |
| **Input register** | A Modbus number you can only read, like the tank level. | رقم ينقرا بس، مثل مستوى الخزان. |
| **Setpoint** | The target value the PLC works towards, like "start the pump at 80 %". | القيمة اللي يشتغل عليها الـ PLC، مثل "شغّل المضخة عند 80 %". |
| **Function code** | The number in a Modbus request that says what to do: 3 read registers, 6 write one register, 8 diagnostics, 43 device identification. | الرقم في طلب Modbus اللي يحدد العملية: 3 قراءة، 6 كتابة register، 8 تشخيص، 43 هوية الجهاز. |
| **Listen-only mode** | A Modbus diagnostics state where the device stops answering until it is told to restart communications. | وضع في Modbus الجهاز فيه يوقف يرد لين يجيه أمر إعادة تشغيل الاتصال. |
| **SPAN / mirror port** | A switch port that receives a copy of another port's traffic, so a sensor can watch without being in the path. | منفذ في السويتش ياخذ نسخة من ترافيك منفذ ثاني، عشان الحسّاس يراقب بدون ما يكون في الطريق. |
| **IDS** | Intrusion detection system: watches traffic and raises alerts. It does not block. | نظام كشف التسلل: يراقب الترافيك ويطلّع تنبيهات، وما يمنع شي. |
| **Suricata** | An open-source IDS that matches traffic against rules. | نظام كشف تسلل مفتوح المصدر يطابق الترافيك مع قواعد. |
| **Zeek** | An open-source network monitor that turns traffic into readable logs and can raise notices. | أداة مراقبة شبكة مفتوحة المصدر تحوّل الترافيك لسجلات مقروءة وتطلّع تنبيهات. |
| **Allowlist** | A list of what is allowed. Here, the devices allowed to send Modbus commands. | قائمة المسموح. هنا الأجهزة المسموح لها ترسل أوامر Modbus. |
| **False positive** | An alert for something that was actually fine. | تنبيه على شي طلع طبيعي. |
| **pcap** | A file with recorded network traffic. Opens in Wireshark. | ملف فيه ترافيك شبكة مسجّل. ينفتح في Wireshark. |
| **ATT&CK for ICS** | MITRE's catalog of attacker techniques against industrial systems. Each has an ID like T0836. | كتالوج MITRE لأساليب المهاجمين ضد الأنظمة الصناعية. لكل أسلوب رقم مثل T0836. |
| **OTCC** | NCA's Operational Technology Cybersecurity Controls (OTCC-1:2022), the Saudi OT security requirements. | ضوابط الأمن السيبراني للأنظمة التشغيلية من الهيئة الوطنية للأمن السيبراني (OTCC-1:2022). |
| **IEC 62443** | The international standard series for industrial cybersecurity. | سلسلة المعايير الدولية للأمن السيبراني الصناعي. |
| **Zone / conduit** | IEC 62443 terms: a zone is a group of assets with the same security needs; a conduit is the path between zones. | مصطلحات IEC 62443: الـ zone مجموعة أجهزة لها نفس متطلبات الحماية، والـ conduit هو الطريق بين الـ zones. |
| **Docker / container** | A way to run a program with everything it needs, isolated from your computer. | طريقة تشغّل فيها البرنامج مع كل اللي يحتاجه، معزول عن جهازك. |
| **Codespaces** | A computer in GitHub's cloud that opens in your browser. | كمبيوتر في سحابة GitHub ينفتح في المتصفح. |
