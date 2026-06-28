"""Parse a structured YAML knowledge-base document into per-complaint-type schemas.

KB document format (one file per organization):

    organization: LESCO
    domain: Electricity
    complaint_types:
      - complaint_type: power_failure          # stable machine key
        label: Power Failure / Outage
        description: No electricity / outage affecting a home or area.
        keywords: [power, outage, bijli, load shedding]
        priority: High                          # Low | Medium | High | Critical
        self_help_en: Check your main breaker first.
        self_help_ur: Pehle apna main breaker check karein.
        fields:
          - name: address
            label: Address / Area
            data_type: text                     # text|longtext|number|phone|cnic|choice|month|date
            validation: "min_length:5"          # simple DSL the conversation service interprets
            required: true
            prompt_en: What is the address where the power is out?
            prompt_ur: Bijli kis ilaqe mein band hai?
            choices: []                          # optional (for data_type: choice)

`parse_kb` validates the structure and raises ValidationAppError on bad input so a
malformed upload is recorded as FAILED rather than crashing the service.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import yaml

from cs_common.errors import ValidationAppError

_VALID_PRIORITIES = {"Low", "Medium", "High", "Critical"}


@dataclass
class ParsedField:
    name: str
    label: str
    data_type: str
    validation: str
    required: bool
    prompt_en: str
    prompt_ur: str
    choices: list[str] = field(default_factory=list)


@dataclass
class ParsedType:
    complaint_type: str
    label: str
    description: str
    keywords: list[str]
    priority: str
    self_help_en: str
    self_help_ur: str
    fields: list[ParsedField]
    emergency: bool = False


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationAppError(message)


def parse_kb(text: str) -> tuple[str, str, list[ParsedType]]:
    """Return (organization_short_name, domain, complaint_types)."""
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ValidationAppError(f"Invalid YAML: {exc}") from exc

    _require(isinstance(data, dict), "KB document must be a YAML mapping.")
    org = str(data.get("organization", "")).strip()
    domain = str(data.get("domain", "")).strip()
    raw_types = data.get("complaint_types")
    _require(isinstance(raw_types, list) and len(raw_types) > 0, "KB document must list 'complaint_types'.")

    types: list[ParsedType] = []
    seen: set[str] = set()
    for index, raw in enumerate(raw_types):
        _require(isinstance(raw, dict), f"complaint_types[{index}] must be a mapping.")
        key = str(raw.get("complaint_type", "")).strip()
        _require(bool(key), f"complaint_types[{index}] is missing 'complaint_type'.")
        _require(key not in seen, f"Duplicate complaint_type '{key}'.")
        seen.add(key)

        priority = str(raw.get("priority", "Medium")).strip() or "Medium"
        _require(priority in _VALID_PRIORITIES, f"'{key}': priority must be one of {sorted(_VALID_PRIORITIES)}.")

        raw_fields = raw.get("fields")
        _require(isinstance(raw_fields, list) and len(raw_fields) > 0, f"'{key}' must have at least one field.")

        fields: list[ParsedField] = []
        for fi, rf in enumerate(raw_fields):
            _require(isinstance(rf, dict), f"'{key}'.fields[{fi}] must be a mapping.")
            name = str(rf.get("name", "")).strip()
            label = str(rf.get("label", "")).strip()
            prompt_en = str(rf.get("prompt_en", "")).strip()
            _require(bool(name), f"'{key}'.fields[{fi}] missing 'name'.")
            _require(bool(label), f"'{key}'.field '{name}' missing 'label'.")
            _require(bool(prompt_en), f"'{key}'.field '{name}' missing 'prompt_en'.")
            choices = rf.get("choices") or []
            _require(isinstance(choices, list), f"'{key}'.field '{name}': choices must be a list.")
            fields.append(
                ParsedField(
                    name=name,
                    label=label,
                    data_type=str(rf.get("data_type", "text")).strip() or "text",
                    validation=str(rf.get("validation", "")).strip(),
                    required=bool(rf.get("required", True)),
                    prompt_en=prompt_en,
                    prompt_ur=str(rf.get("prompt_ur", "")).strip() or prompt_en,
                    choices=[str(c) for c in choices],
                )
            )

        types.append(
            ParsedType(
                complaint_type=key,
                label=str(raw.get("label", key)).strip() or key,
                description=str(raw.get("description", "")).strip(),
                keywords=[str(k) for k in (raw.get("keywords") or [])],
                priority=priority,
                self_help_en=str(raw.get("self_help_en", "")).strip(),
                self_help_ur=str(raw.get("self_help_ur", "")).strip(),
                fields=fields,
                emergency=bool(raw.get("emergency", False)),
            )
        )

    return org, domain, types


def build_schema(ptype: ParsedType) -> dict:
    """Structured schema stored on the entry and returned by /retrieve."""
    return {
        "complaint_type": ptype.complaint_type,
        "label": ptype.label,
        "description": ptype.description,
        "priority": ptype.priority,
        "emergency": ptype.emergency,
        "keywords": ptype.keywords,
        "self_help_en": ptype.self_help_en,
        "self_help_ur": ptype.self_help_ur,
        "fields": [
            {
                "name": f.name,
                "label": f.label,
                "data_type": f.data_type,
                "validation": f.validation,
                "required": f.required,
                "prompt_en": f.prompt_en,
                "prompt_ur": f.prompt_ur,
                "choices": f.choices,
            }
            for f in ptype.fields
        ],
    }


def searchable_text(ptype: ParsedType) -> str:
    """Text embedded for semantic search of this complaint type."""
    field_labels = ", ".join(f.label for f in ptype.fields)
    keywords = ", ".join(ptype.keywords)
    return (
        f"{ptype.label}. {ptype.description} "
        f"Keywords: {keywords}. Fields: {field_labels}."
    ).strip()
