from conversation_service.services.catalog import FIELDS
from conversation_service.services.validation import validate, validate_value


def test_validate_value_dsl() -> None:
    assert not validate_value("text", "abcd", validation="min_length:5")[0]
    assert validate_value("text", "abcde", validation="min_length:5")[0]
    assert not validate_value("number", "3", validation="min:5")[0]
    assert validate_value("number", "9", validation="min:5")[0]
    assert validate_value("text", "", required=False)[0] is True  # optional empty is allowed


def test_phone_validation() -> None:
    ok, value, _, _ = validate(FIELDS["contact_phone"], "0300-1234567")
    assert ok and value == "03001234567"
    ok, _, err_en, _ = validate(FIELDS["contact_phone"], "12345")
    assert not ok and "03" in err_en


def test_number_validation() -> None:
    ok, value, _, _ = validate(FIELDS["disputed_amount"], "12,500")
    assert ok and value == "12500"
    assert not validate(FIELDS["disputed_amount"], "-5")[0]
    assert not validate(FIELDS["disputed_amount"], "abc")[0]


def test_choice_validation() -> None:
    ok, value, _, _ = validate(FIELDS["severity"], "it is SEVERE")
    assert ok and value == "severe"
    assert not validate(FIELDS["severity"], "huge")[0]


def test_required_and_min_length() -> None:
    assert not validate(FIELDS["address"], "  ")[0]
    assert not validate(FIELDS["address"], "ab")[0]
    assert validate(FIELDS["address"], "House 12, Johar Town")[0]
