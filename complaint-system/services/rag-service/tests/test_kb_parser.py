import pytest

from cs_common.errors import ValidationAppError
from rag_service.services.kb_parser import build_schema, parse_kb, searchable_text

VALID = """
organization: SNGPL
domain: Natural Gas
complaint_types:
  - complaint_type: gas_leakage
    label: Gas Leakage
    description: Smell of gas or a suspected leak.
    keywords: [leak, smell, gas]
    priority: Critical
    self_help_en: Evacuate immediately.
    self_help_ur: Foran bahar niklein.
    fields:
      - name: address
        label: Exact Location
        data_type: text
        validation: "min_length:5"
        required: true
        prompt_en: Where is the leak?
        prompt_ur: Leak kahan hai?
"""


def test_parse_valid() -> None:
    org, domain, types = parse_kb(VALID)
    assert org == "SNGPL" and domain == "Natural Gas"
    assert len(types) == 1
    gas = types[0]
    assert gas.complaint_type == "gas_leakage"
    assert gas.priority == "Critical"
    assert gas.fields[0].name == "address"
    assert gas.fields[0].prompt_ur == "Leak kahan hai?"


def test_build_schema_shape() -> None:
    _, _, types = parse_kb(VALID)
    schema = build_schema(types[0])
    assert schema["complaint_type"] == "gas_leakage"
    assert schema["fields"][0]["data_type"] == "text"
    assert schema["fields"][0]["required"] is True
    assert "leak" in searchable_text(types[0]).lower()


def test_bad_yaml_raises() -> None:
    with pytest.raises(ValidationAppError):
        parse_kb("organization: X\ncomplaint_types: not-a-list")


def test_missing_fields_raises() -> None:
    bad = "organization: X\ndomain: Y\ncomplaint_types:\n  - complaint_type: t\n    label: T\n"
    with pytest.raises(ValidationAppError):
        parse_kb(bad)
