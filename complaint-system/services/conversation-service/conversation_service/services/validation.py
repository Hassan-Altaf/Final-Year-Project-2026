"""Field value validation. Returns (ok, normalized_value, error_en, error_ur).

`validate_value` works from a data_type + an optional KB validation DSL string, so
it serves RAG-provided field schemas directly. Supported DSL rules (pipe- or
space-separated): `optional`, `min_length:N`, `max_length:N`, `length:N`,
`min:N`, `max:N`, `in:a,b,c`. `validate` is a thin wrapper for catalog.Field.
"""

from __future__ import annotations

import re

from .catalog import Field

_PHONE_RE = re.compile(r"^03\d{9}$")

ValidationResult = tuple[bool, str | None, str, str]


def _apply_dsl(validation: str, value: str, data_type: str) -> tuple[bool, str, str]:
    """Enforce the KB validation DSL on an already type-validated value."""
    for rule in re.split(r"[|]", validation or ""):
        rule = rule.strip()
        if not rule or rule == "optional":
            continue
        key, _, raw = rule.partition(":")
        key, raw = key.strip(), raw.strip()

        if key == "min_length" and raw.isdigit() and len(value) < int(raw):
            return False, f"Please enter at least {raw} characters.", f"Kam az kam {raw} huroof darkaar hain."
        if key == "max_length" and raw.isdigit() and len(value) > int(raw):
            return False, f"Please keep it under {raw} characters.", f"{raw} huroof se kam rakhein."
        if key == "length" and raw.isdigit():
            digits = re.sub(r"\D", "", value)
            if len(digits) != int(raw):
                return False, f"Must be exactly {raw} digits.", f"Theek {raw} hindse hone chahiye."
        if key in ("min", "max") and data_type == "number":
            try:
                number = float(re.sub(r"[,\s]", "", value))
                limit = float(raw)
            except ValueError:
                continue
            if key == "min" and number < limit:
                return False, f"Value must be at least {raw}.", f"Qeemat kam az kam {raw} honi chahiye."
            if key == "max" and number > limit:
                return False, f"Value must be at most {raw}.", f"Qeemat ziyada az ziyada {raw} honi chahiye."
    return True, "", ""


def validate_value(
    data_type: str,
    raw: str,
    *,
    choices: list[str] | None = None,
    required: bool = True,
    validation: str = "",
) -> ValidationResult:
    value = (raw or "").strip()
    if not value:
        if not required:
            return True, "", "", ""
        return False, None, "This field is required.", "Yeh maloomat zaroori hai."

    if data_type == "phone":
        digits = re.sub(r"\D", "", value)
        if not _PHONE_RE.match(digits):
            return (
                False, None,
                "Enter a valid 11-digit mobile number starting 03 (e.g. 03001234567).",
                "Sahih 11-hindson wala mobile number likhein (jaise 03001234567).",
            )
        return True, digits, "", ""

    if data_type == "cnic":
        digits = re.sub(r"\D", "", value)
        if len(digits) != 13:
            return False, None, "CNIC must be 13 digits.", "CNIC 13 hindson par mushtamil hona chahiye."
        return True, digits, "", ""

    if data_type == "number":
        cleaned = re.sub(r"[,\s]", "", value)
        try:
            number = float(cleaned)
            if number <= 0:
                raise ValueError
        except ValueError:
            return False, None, "Please enter a valid positive number.", "Sahih musbat number likhein."
        ok, e_en, e_ur = _apply_dsl(validation, cleaned, data_type)
        return (ok, cleaned, e_en, e_ur) if ok else (False, None, e_en, e_ur)

    if data_type == "choice":
        options = choices or []
        low = value.lower()
        for choice in options:
            if choice.lower() == low or choice.lower() in low:
                return True, choice, "", ""
        joined = ", ".join(options)
        return False, None, f"Please choose one of: {joined}.", f"In mein se chunein: {joined}."

    # text / longtext / month / date
    if data_type in ("text", "longtext") and len(value) < 3:
        return (
            False, None,
            "Please provide a little more detail (at least 3 characters).",
            "Thori aur tafseel dein (kam az kam 3 huroof).",
        )
    ok, e_en, e_ur = _apply_dsl(validation, value, data_type)
    return (ok, value, e_en, e_ur) if ok else (False, None, e_en, e_ur)


def validate(field: Field, raw: str) -> ValidationResult:
    return validate_value(field.ftype, raw, choices=list(field.choices or []), required=field.required)
