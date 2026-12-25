# Glossary · قاموس المصطلحات

Short definitions of the words used in this lab. Each one says what it means here.

| Term | English | <div dir="rtl">بالعربي</div> |
|---|---|---|
| **OT** | Operational technology: the computers and networks that run physical processes, like pumps, valves and turbines. | <div dir="rtl">التقنيات التشغيلية: الأجهزة والشبكات اللي تشغّل العمليات الفيزيائية مثل المضخات والصمامات والتوربينات.</div> |
| **ICS** | Industrial control system: the PLCs, HMIs and servers that control a plant. | <div dir="rtl">نظام التحكم الصناعي: الـ PLC والـ HMI والسيرفرات اللي تتحكم بالمصنع.</div> |
| **PLC** | Programmable logic controller: a small rugged computer that reads sensors and drives equipment. Here it controls the tank's pump. | <div dir="rtl">المتحكم المنطقي القابل للبرمجة: كمبيوتر صغير يقرا الحساسات ويشغّل المعدات. هنا يتحكم بمضخة الخزان.</div> |
| **HMI** | Human-machine interface: the operator's screen. Here it shows the tank and the alerts. | <div dir="rtl">واجهة المشغّل: الشاشة اللي يشوف منها المشغّل العملية. هنا تعرض الخزان والتنبيهات.</div> |
| **Engineering workstation** | The computer engineers use to program PLCs. Usually allowed to send commands too. | <div dir="rtl">محطة الهندسة: الكمبيوتر اللي يبرمج فيه المهندسين الـ PLC. عادة مسموح له يرسل أوامر.</div> |
| **Modbus TCP** | A simple, old industrial protocol on TCP port 502. No login and no encryption. | <div dir="rtl">بروتوكول صناعي قديم وبسيط على منفذ 502. ما فيه تسجيل دخول ولا تشفير.</div> |
| **Master / client** | The device that asks (reads or writes). Here, the HMI. | <div dir="rtl">الجهاز اللي يسأل أو يأمر (يقرا أو يكتب). هنا الـ HMI.</div> |
| **Slave / server** | The device that answers. Here, the PLC. | <div dir="rtl">الجهاز اللي يرد. هنا الـ PLC.</div> |
| **Coil** | A Modbus on/off value you can write, like "pump in automatic mode". | <div dir="rtl">قيمة تشغيل/إطفاء في Modbus تقدر تكتبها، مثل "المضخة على أوتوماتيك".</div> |
| **Discrete input** | A Modbus on/off value you can only read, like "high level alarm". | <div dir="rtl">قيمة تشغيل/إطفاء تنقرا بس، مثل "إنذار المستوى العالي".</div> |
| **Holding register** | A Modbus number you can write, like a setpoint. | <div dir="rtl">رقم في Modbus تقدر تكتبه، مثل نقطة الضبط.</div> |
| **Input register** | A Modbus number you can only read, like the tank level. | <div dir="rtl">رقم ينقرا بس، مثل مستوى الخزان.</div> |
| **Setpoint** | The target value the PLC works towards, like "start the pump at 80 %". | <div dir="rtl">القيمة اللي يشتغل عليها الـ PLC، مثل "شغّل المضخة عند 80 %".</div> |
| **Function code** | The number in a Modbus request that says what to do: 3 read registers, 6 write one register, 8 diagnostics, 43 device identification. | <div dir="rtl">الرقم في طلب Modbus اللي يحدد العملية: 3 قراءة، 6 كتابة register، 8 تشخيص، 43 هوية الجهاز.</div> |
| **Listen-only mode** | A Modbus diagnostics state where the device stops answering until it is told to restart communications. | <div dir="rtl">وضع في Modbus الجهاز فيه يوقف يرد لين يجيه أمر إعادة تشغيل الاتصال.</div> |
| **SPAN / mirror port** | A switch port that receives a copy of another port's traffic, so a sensor can watch without being in the path. | <div dir="rtl">منفذ في السويتش ياخذ نسخة من ترافيك منفذ ثاني، عشان الحسّاس يراقب بدون ما يكون في الطريق.</div> |
| **IDS** | Intrusion detection system: watches traffic and raises alerts. It does not block. | <div dir="rtl">نظام كشف التسلل: يراقب الترافيك ويطلّع تنبيهات، وما يمنع شي.</div> |
| **Suricata** | An open-source IDS that matches traffic against rules. | <div dir="rtl">نظام كشف تسلل مفتوح المصدر يطابق الترافيك مع قواعد.</div> |
| **Zeek** | An open-source network monitor that turns traffic into readable logs and can raise notices. | <div dir="rtl">أداة مراقبة شبكة مفتوحة المصدر تحوّل الترافيك لسجلات مقروءة وتطلّع تنبيهات.</div> |
| **Allowlist** | A list of what is allowed. Here, the devices allowed to send Modbus commands. | <div dir="rtl">قائمة المسموح. هنا الأجهزة المسموح لها ترسل أوامر Modbus.</div> |
| **False positive** | An alert for something that was actually fine. | <div dir="rtl">تنبيه على شي طلع طبيعي.</div> |
| **pcap** | A file with recorded network traffic. Opens in Wireshark. | <div dir="rtl">ملف فيه ترافيك شبكة مسجّل. ينفتح في Wireshark.</div> |
| **ATT&CK for ICS** | MITRE's catalog of attacker techniques against industrial systems. Each has an ID like T0836. | <div dir="rtl">كتالوج MITRE لأساليب المهاجمين ضد الأنظمة الصناعية. لكل أسلوب رقم مثل T0836.</div> |
| **OTCC** | NCA's Operational Technology Cybersecurity Controls (OTCC-1:2022), the Saudi OT security requirements. | <div dir="rtl">ضوابط الأمن السيبراني للأنظمة التشغيلية من الهيئة الوطنية للأمن السيبراني (OTCC-1:2022).</div> |
| **IEC 62443** | The international standard series for industrial cybersecurity. | <div dir="rtl">سلسلة المعايير الدولية للأمن السيبراني الصناعي.</div> |
| **Zone / conduit** | IEC 62443 terms: a zone is a group of assets with the same security needs; a conduit is the path between zones. | <div dir="rtl">مصطلحات IEC 62443: الـ zone مجموعة أجهزة لها نفس متطلبات الحماية، والـ conduit هو الطريق بين الـ zones.</div> |
| **Docker / container** | A way to run a program with everything it needs, isolated from your computer. | <div dir="rtl">طريقة تشغّل فيها البرنامج مع كل اللي يحتاجه، معزول عن جهازك.</div> |
| **Codespaces** | A computer in GitHub's cloud that opens in your browser. | <div dir="rtl">كمبيوتر في سحابة GitHub ينفتح في المتصفح.</div> |
