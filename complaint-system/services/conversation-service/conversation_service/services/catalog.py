"""Built-in complaint-type catalog — EMERGENCY FALLBACK ONLY.

The knowledge base (rag-service `/retrieve`) is the single source of truth for
complaint types and fields (see engine.py / FR-07). This catalog is used ONLY when
`enable_catalog_fallback` is True AND RAG is unreachable or returns no match — it is
never the primary source. Kept as a resilience safety net so the citizen flow can
still function during a RAG outage; disabled by default.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Field:
    key: str
    label_en: str
    label_ur: str
    ftype: str  # text | longtext | phone | cnic | number | month | choice
    required: bool = True
    choices: tuple[str, ...] | None = None

    def label(self, lang: str) -> str:
        return self.label_ur if lang == "ur" else self.label_en


@dataclass(frozen=True)
class ComplaintType:
    key: str
    label_en: str
    label_ur: str
    keywords: tuple[str, ...]
    field_keys: tuple[str, ...]
    priority: str  # Low | Medium | High | Critical
    emergency: bool = False
    self_help_en: str = ""
    self_help_ur: str = ""

    def label(self, lang: str) -> str:
        return self.label_ur if lang == "ur" else self.label_en


# --- Reusable field definitions -------------------------------------------- #
FIELDS: dict[str, Field] = {
    "address": Field("address", "What is the address / area of the problem?",
                     "Masla kis address/ilaqe mein hai?", "text"),
    "duration": Field("duration", "How long has this been happening?",
                      "Yeh masla kitni dair se hai?", "text"),
    "reference_no": Field("reference_no", "Your consumer reference number?",
                          "Aapka consumer reference number kya hai?", "text"),
    "billing_month": Field("billing_month", "Which billing month is disputed? (e.g. June 2026)",
                           "Kis maheene ka bill mutnaza hai? (e.g. June 2026)", "text"),
    "disputed_amount": Field("disputed_amount", "What is the disputed amount (PKR)?",
                             "Mutnaza raqam kitni hai (PKR)?", "number"),
    "severity": Field("severity", "How severe is it? (minor / moderate / severe)",
                      "Shiddat kitni hai? (minor / moderate / severe)", "choice",
                      choices=("minor", "moderate", "severe")),
    "details": Field("details", "Please briefly describe the issue.",
                     "Baraye meharbani masle ki mukhtasar tafseel batayein.", "longtext"),
    # Contact fields collected for every complaint.
    "contact_name": Field("contact_name", "What is your full name?",
                          "Aapka poora naam kya hai?", "text"),
    "contact_phone": Field("contact_phone", "Your mobile number? (03XXXXXXXXX)",
                           "Aapka mobile number? (03XXXXXXXXX)", "phone"),
}

CONTACT_FIELD_KEYS = ("contact_name", "contact_phone")


# --- Complaint types per organization domain -------------------------------- #
CATALOG: dict[str, dict[str, ComplaintType]] = {
    "Electricity": {
        "power_failure": ComplaintType(
            "power_failure", "Power failure / outage", "Bijli ki bandish",
            ("power", "outage", "electricity", "light", "bijli", "load shedding", "no power", "trip"),
            ("address", "duration"), "High",
            self_help_en="Check your main breaker first; a tripped breaker is the most common cause.",
            self_help_ur="Pehle apna main breaker check karein; trip hua breaker sab se aam wajah hai.",
        ),
        "high_bill": ComplaintType(
            "high_bill", "High / incorrect bill", "Zyada ya ghalat bill",
            ("bill", "overbill", "amount", "expensive", "zyada bill", "ghalat bill", "billing"),
            ("reference_no", "billing_month", "disputed_amount"), "Medium",
            self_help_en="Keep your reference number and a photo of the meter ready for faster resolution.",
            self_help_ur="Reference number aur meter ki tasveer tayyar rakhein taake jaldi hal ho.",
        ),
    },
    "Water & Sewerage": {
        "no_water": ComplaintType(
            "no_water", "No water supply", "Pani ki supply band",
            ("no water", "water supply", "pani", "supply", "water"),
            ("address", "duration"), "High",
        ),
        "sewerage_overflow": ComplaintType(
            "sewerage_overflow", "Sewerage overflow", "Gutter ka overflow",
            ("sewer", "sewerage", "overflow", "gutter", "drain", "gandapani"),
            ("address", "severity"), "High",
        ),
    },
    "Natural Gas": {
        "gas_leakage": ComplaintType(
            "gas_leakage", "Gas leakage", "Gas leakage",
            ("leak", "smell", "gas leak", "leakage", "smell gas", "boo", "rasao"),
            ("address", "severity"), "Critical", emergency=True,
        ),
        "low_pressure": ComplaintType(
            "low_pressure", "Low gas pressure", "Gas ka kam pressure",
            ("pressure", "low gas", "flame", "choola", "kam gas"),
            ("address", "duration"), "Medium",
        ),
    },
    "Solid Waste": {
        "garbage_not_collected": ComplaintType(
            "garbage_not_collected", "Garbage not collected", "Kachra nahi uthaya gaya",
            ("garbage", "trash", "waste", "kachra", "collection", "rubbish"),
            ("address", "duration"), "Medium",
        ),
        "illegal_dumping": ComplaintType(
            "illegal_dumping", "Illegal dumping", "Ghair qanooni kachra dumping",
            ("dumping", "dump", "illegal", "phenkna"),
            ("address", "details"), "Low",
        ),
    },
}


def get_types(domain: str) -> list[ComplaintType]:
    return list(CATALOG.get(domain, {}).values())


def get_type(domain: str, key: str) -> ComplaintType | None:
    return CATALOG.get(domain, {}).get(key)


def get_field(key: str) -> Field:
    return FIELDS[key]


def fields_for_type(ctype: ComplaintType) -> list[Field]:
    """The ordered fields to collect: type-specific, then contact details."""
    keys = list(ctype.field_keys) + [k for k in CONTACT_FIELD_KEYS if k not in ctype.field_keys]
    return [FIELDS[k] for k in keys]
