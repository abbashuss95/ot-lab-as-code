"""Everything the lab knows about its scenarios, in one place.

The HMI, the intruder page, the report, the tests and the scenario pages all read
from here, so a rule number or a control ID only has to be changed once.

ATT&CK for ICS IDs follow ATT&CK v20 (attack.mitre.org/techniques/ics/).
OTCC control titles are short paraphrases taken from the otcc-mapping project,
not the official text: read the NCA document before relying on a control.
"""

from __future__ import annotations

ATTACK_ICS = {
    "T0846": "Remote System Discovery",
    "T0888": "Remote System Information Discovery",
    "T0861": "Point & Tag Identification",
    "T1692.001": "Unauthorized Message: Command Message",
    "T0836": "Modify Parameter",
    "T0831": "Manipulation of Control",
    "T0879": "Damage to Property",
    "T0814": "Denial of Service",
    "T0815": "Denial of View",
}


def attack_url(technique: str) -> str:
    return "https://attack.mitre.org/techniques/" + technique.replace(".", "/") + "/"


OTCC = {
    "2-2-1-6": "Require dual approval and explicit elevation for sensitive actions",
    "2-3-1-4": "Apply least privilege and least functionality",
    "2-3-1-7": "Dedicate, segment and harden engineering workstations and HMIs",
    "2-3-1-11": "Detect and analyze unauthorized software, scripts and changes",
    "2-4-1-1": "Segment the OT/ICS environment logically or physically from other networks",
    "2-4-1-6": "Minimize communications, services and connections between zones",
    "2-4-1-14": "Restrict industrial protocols and ports to the minimum needed",
    "2-5-1-3": "Allow only approved mobile devices to connect to OT",
    "2-11-1-7": "Detect and analyze malicious events",
    "2-11-1-8": "Alert when new or unauthorized devices connect",
    "2-12-1-3": "Define the sequence of steps to restore normal operations",
    "2-12-1-5": "Include SIS and OT recovery in response and continuity plans",
}

# Detection IDs: Suricata rules are "suricata:<sid>", Zeek notices are "zeek:<notice name>".
DETECTIONS = {
    "suricata:9000001": "Modbus client that is not an approved master",
    "suricata:9000101": "Port scan against the PLC",
    "suricata:9000102": "Modbus Read Device Identification",
    "suricata:9000201": "Modbus write to a holding register from an unapproved host",
    "suricata:9000202": "Modbus write to a coil from an unapproved host",
    "suricata:9000301": "Modbus Force Listen Only Mode command",
    "zeek:OTLab::Unknown_Modbus_Client": "Modbus client that is not an approved master",
    "zeek:OTLab::Device_Identification_Read": "Modbus Read Device Identification",
    "zeek:OTLab::Unauthorized_Register_Write": "Modbus write to a holding register from an unapproved host",
    "zeek:OTLab::Unauthorized_Coil_Write": "Modbus write to a coil from an unapproved host",
    "zeek:OTLab::Listen_Only_Command": "Modbus Force Listen Only Mode command",
}

SCENARIOS = [
    {
        "id": "recon",
        "number": 1,
        "title": "Find the PLC and ask what it is",
        "title_ar": "يدوّر على الـ PLC ويسأله وش هو",
        "what": (
            "A laptop that nobody approved is plugged into the control network. It scans the PLC for open ports, "
            "asks it for its vendor and model, and reads every register to learn what each one does."
        ),
        "what_ar": (
            "لابتوب ما أحد وافق عليه انربط على شبكة التحكم. يفحص المنافذ المفتوحة في الـ PLC، "
            "ويسأله عن الشركة والموديل، ويقرا كل الـ registers عشان يعرف وش يسوي كل واحد."
        ),
        "impact": "Nothing changes in the process yet. This is the attacker's homework before an attack.",
        "impact_ar": "ما يتغير شي في العملية للحين. هذا تحضير المهاجم قبل الهجوم.",
        "see": "Nothing changes on the tank. The alert list fills up: a port scan, a new Modbus client and a device identification read.",
        "see_ar": "ما يتغير شي في الخزان. قائمة التنبيهات تمتلي: فحص منافذ، وجهاز Modbus جديد، وقراءة هوية الجهاز.",
        "try": "Open samples/logs/zeek/known_modbus.log. Zeek lists two masters: the HMI and the intruder. Would you have noticed the second one without an alert?",
        "try_ar": "افتح samples/logs/zeek/known_modbus.log. بتلقى Zeek مسجّل جهازين master: الـ HMI والمهاجم. كنت بتنتبه للثاني بدون تنبيه؟",
        "attack": ["T0846", "T0888", "T0861"],
        "detections": ["suricata:9000101", "suricata:9000102", "zeek:OTLab::Device_Identification_Read"],
        "otcc_prevent": ["2-5-1-3", "2-4-1-14", "2-4-1-6"],
        "otcc_detect": ["2-11-1-8", "2-11-1-7"],
        "grc": "An unknown device reached the PLC and was able to read everything. Only approved devices should connect, and a new device should raise an alert within minutes.",
        "grc_ar": "جهاز غريب وصل للـ PLC وقدر يقرا كل شي. المفروض ما يتصل إلا الأجهزة المعتمدة، وأي جهاز جديد يطلع عليه تنبيه خلال دقائق.",
    },
    {
        "id": "setpoint",
        "number": 2,
        "title": "Raise the pump start level above the top of the tank",
        "title_ar": "يرفع مستوى تشغيل المضخة فوق أعلى الخزان",
        "what": (
            "The same laptop writes 1200 (120 %) into holding register 0, the level at which the pump starts. "
            "The PLC accepts it because Modbus has no login and the PLC does not check the range. The tank can never reach 120 %, so the pump never starts again and the tank fills until it overflows."
        ),
        "what_ar": (
            "نفس اللابتوب يكتب 1200 (يعني 120 %) في holding register 0، وهو المستوى اللي تشتغل عنده المضخة. "
            "الـ PLC يقبل لأن Modbus ما فيه تسجيل دخول والـ PLC ما يتأكد من القيمة. الخزان ما يوصل 120 % أبدًا، فالمضخة ما تشتغل مرة ثانية والخزان يمتلي لين يفيض."
        ),
        "impact": "The tank overflows within about half a minute. In a real plant that is lost product, damaged equipment or a safety incident.",
        "impact_ar": "الخزان يفيض خلال نص دقيقة تقريبًا. في مصنع حقيقي هذا يعني خسارة منتج أو تلف معدات أو حادث سلامة.",
        "see": "The orange start line jumps to the top of the tank and the start level reads 120 %. The pump stays off, the level climbs, the high level alarm comes on, then overflow.",
        "see_ar": "خط التشغيل البرتقالي يطلع لأعلى الخزان، ومستوى التشغيل يصير 120 %. المضخة تبقى واقفة، والمستوى يرتفع، ويطلع إنذار المستوى العالي، وبعدها الفيضان.",
        "try": "Press Restore normal on the HMI. It writes the same register, but from the approved HMI. Check that no new alert appears.",
        "try_ar": "اضغط رجّع الوضع الطبيعي في الـ HMI. هو يكتب نفس الـ register بس من الـ HMI المعتمد. تأكد إنه ما طلع تنبيه جديد.",
        "attack": ["T1692.001", "T0836", "T0879"],
        "detections": ["suricata:9000201", "zeek:OTLab::Unauthorized_Register_Write"],
        "otcc_prevent": ["2-4-1-1", "2-3-1-7", "2-3-1-4", "2-2-1-6"],
        "otcc_detect": ["2-11-1-7", "2-3-1-11"],
        "grc": "A process setting was changed from a device that should never send commands. Commands should only come from the HMI or engineering workstation, and a change from anywhere else should be detected and investigated.",
        "grc_ar": "إعداد في العملية تغيّر من جهاز المفروض ما يرسل أوامر أبدًا. الأوامر لازم تجي من الـ HMI أو محطة الهندسة بس، وأي تغيير من مكان ثاني لازم ينكشف ويتحقق فيه.",
    },
    {
        "id": "pump-stop",
        "number": 3,
        "title": "Switch the pump to manual and turn it off",
        "title_ar": "يحوّل المضخة إلى يدوي ويطفيها",
        "what": (
            "The laptop writes coil 0 (automatic mode) to OFF and coil 1 (manual pump command) to OFF. "
            "The PLC now ignores its own logic and keeps the pump stopped. The level rises past the high alarm and the tank overflows."
        ),
        "what_ar": (
            "اللابتوب يكتب OFF في coil 0 (الوضع الأوتوماتيكي) وOFF في coil 1 (أمر المضخة اليدوي). "
            "الـ PLC صار يتجاهل منطقه ويخلي المضخة واقفة. المستوى يرتفع فوق إنذار المستوى العالي والخزان يفيض."
        ),
        "impact": "Same outcome as scenario 2, reached by taking control instead of changing a setting.",
        "impact_ar": "نفس نتيجة السيناريو 2، بس بالسيطرة على المضخة بدل تغيير الإعداد.",
        "see": "Pump mode changes to manual and the pump stops, even below the start line. The level rises until the tank overflows.",
        "see_ar": "وضع المضخة يصير يدوي والمضخة توقف، حتى لو المستوى تحت خط التشغيل. المستوى يرتفع لين الخزان يفيض.",
        "try": "Compare the alert messages for scenarios 2 and 3. Which one tells an operator exactly what to put back?",
        "try_ar": "قارن رسائل التنبيه في السيناريو 2 و3. أي وحدة تقول للمشغّل بالضبط وش يرجّع؟",
        "attack": ["T1692.001", "T0831", "T0879"],
        "detections": ["suricata:9000202", "zeek:OTLab::Unauthorized_Coil_Write"],
        "otcc_prevent": ["2-4-1-1", "2-3-1-7", "2-3-1-4"],
        "otcc_detect": ["2-11-1-7", "2-3-1-11"],
        "grc": "Someone took manual control of equipment from outside the control room. Operating modes should only be changed by authorised people from approved stations, with an alert when it happens from anywhere else.",
        "grc_ar": "أحد أخذ التحكم اليدوي في معدة من برا غرفة التحكم. تغيير وضع التشغيل لازم يكون من أشخاص مخولين ومن محطات معتمدة، ومع تنبيه إذا صار من أي مكان ثاني.",
    },
    {
        "id": "listen-only",
        "number": 4,
        "title": "Make the PLC go silent",
        "title_ar": "يخلّي الـ PLC يسكت",
        "what": (
            "The laptop sends Modbus Diagnostics sub-function 4, Force Listen Only Mode. The PLC keeps running its logic "
            "but stops answering anyone, including the HMI. The operator loses sight of the tank."
        ),
        "what_ar": (
            "اللابتوب يرسل Modbus Diagnostics بالرقم الفرعي 4، Force Listen Only Mode. الـ PLC يكمل تشغيل منطقه "
            "بس يوقف يرد على أي أحد، حتى الـ HMI. المشغّل ما يعود يشوف الخزان."
        ),
        "impact": "The operator is blind until communications are restarted. In this lab the PLC recovers by itself after 60 seconds, or when you press Restore on the HMI.",
        "impact_ar": "المشغّل أعمى لين يرجع الاتصال. في هذا المختبر الـ PLC يرجع لحاله بعد 60 ثانية، أو لما تضغط Restore في الـ HMI.",
        "see": "The PLC light turns red and a red banner says how long the PLC has been silent. The tank picture freezes on the last value.",
        "see_ar": "لمبة الـ PLC تصير حمرا، وفيه شريط أحمر يقول من كم ثانية الـ PLC ساكت. صورة الخزان توقف على آخر قيمة.",
        "try": "While the PLC is silent, watch the trend line on the HMI stop. The tank is still filling and emptying, but nobody can see it.",
        "try_ar": "والـ PLC ساكت، شوف خط الرسم في الـ HMI كيف يوقف. الخزان للحين يمتلي ويفضى، بس ما أحد يشوفه.",
        "attack": ["T1692.001", "T0814", "T0815"],
        "detections": ["suricata:9000301", "zeek:OTLab::Listen_Only_Command"],
        "otcc_prevent": ["2-4-1-14", "2-4-1-1"],
        "otcc_detect": ["2-11-1-7"],
        "otcc_respond": ["2-12-1-3", "2-12-1-5"],
        "grc": "One packet took away the operator's view of the process. Diagnostic commands should be blocked at the network, detected if they get through, and the steps to recover should be written down and practised.",
        "grc_ar": "باكيت واحد خلّى المشغّل ما يشوف العملية. أوامر التشخيص لازم تنمنع في الشبكة، وتنكشف إذا عدّت، وخطوات الرجوع للوضع الطبيعي تكون مكتوبة ومتدرّب عليها.",
    },
]

# Raised for any scenario run from a device that is not an approved Modbus master
# (in practice by the first one you run), so they are not tied to one scenario.
ANY_SCENARIO = ["suricata:9000001", "zeek:OTLab::Unknown_Modbus_Client"]

# The HMI is the only approved Modbus master. Writes from it are normal operation.
LAB_NETWORK = "10.77.0.0/24"
PLC_IP = "10.77.0.10"
HMI_IP = "10.77.0.20"
INTRUDER_IP = "10.77.0.66"


def scenario(scenario_id: str) -> dict:
    for s in SCENARIOS:
        if s["id"] == scenario_id:
            return s
    raise KeyError(scenario_id)


def detection_id(event: dict) -> str | None:
    """Return the catalog detection ID for a normalised alert (see alerts.py)."""
    key = f"{event['sensor']}:{event['rule']}"
    return key if key in DETECTIONS else None
