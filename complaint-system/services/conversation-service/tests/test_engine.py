"""Engine tests. The KB (RAG) is the single source of truth; the engine is driven
by a mocked RAG client. Catalog fallback is exercised only behind the flag.
No DB or network required."""

import asyncio

from conversation_service.config import get_settings
from conversation_service.models.session import ConversationSession
from conversation_service.services import engine
from conversation_service.services.llm import RuleLLM

FIELD_LOC = {"name": "location", "label": "Location", "data_type": "text",
             "validation": "min_length:5", "required": True,
             "prompt_en": "Where is the problem?", "prompt_ur": "Masla kahan hai?", "choices": []}
FIELD_SEV = {"name": "severity", "label": "Severity", "data_type": "choice", "validation": "",
             "required": True, "prompt_en": "How severe? (minor/moderate/severe)",
             "prompt_ur": "Kitna shadeed?", "choices": ["minor", "moderate", "severe"]}


def _new_session(domain="Electricity"):
    return ConversationSession(id="t", org_id=1, domain=domain, language="en", stage="SELECT_TYPE",
                               status="ACTIVE", collected={"_org_name": "LESCO", "_org_short": "LESCO"})


def _match(complaint_type="water_leak", label="Water Leak", priority="High",
           emergency=False, fields=None, score=0.9, self_help_en=""):
    return {"complaint_type": complaint_type, "label": label, "description": "d", "priority": priority,
            "emergency": emergency, "keywords": [], "self_help_en": self_help_en, "self_help_ur": "",
            "fields": fields or [], "score": score}


def _rag_fn(matches):
    async def fn(org_id, query):
        return {"org_id": org_id, "query": query, "matches": matches, "context_chunks": []}
    return fn


async def _none_fn(org_id, query):
    return None


def _process(session, text, retrieve_fn):
    return asyncio.run(engine.process(session, text, llm=RuleLLM(), retrieve_fn=retrieve_fn))


def test_rag_driven_full_flow() -> None:
    rag = _rag_fn([_match(fields=[FIELD_LOC, FIELD_SEV])])
    s = _new_session()
    replies = _process(s, "water is leaking on my street", rag)
    assert s.complaint_type == "water_leak"           # type from RAG, not catalog
    assert s.priority == "High"
    assert any("where is the problem" in r.lower() for r in replies)  # RAG prompt_en
    _process(s, "Street 5, Model Town", rag)          # location
    r = _process(s, "severe", rag)                    # severity (choice)
    assert any("name" in x.lower() for x in r)        # then universal contact field
    _process(s, "Hassan Altaf", rag)                  # contact_name
    _process(s, "03001234567", rag)                    # contact_phone -> LOCATION step
    assert s.stage == "LOCATION"
    _process(s, "House 5, Model Town, Lahore", rag)    # manual address -> PHOTO step
    assert s.stage == "PHOTO"
    _process(s, "skip", rag)                           # skip photo -> CONFIRM
    assert s.stage == "CONFIRM"
    # On confirm the engine hands off to orchestration via the SUBMITTING stage.
    _process(s, "confirm", rag)
    assert s.stage == "SUBMITTING"


def test_location_and_photo_steps() -> None:
    rag = _rag_fn([_match(fields=[FIELD_LOC])])
    s = _new_session()
    _process(s, "water leaking on my street", rag)     # classify -> asks FIELD_LOC
    _process(s, "Street 5, Model Town", rag)           # field -> contact_name
    _process(s, "Hassan", rag)                          # -> contact_phone
    _process(s, "03001234567", rag)                     # -> LOCATION
    assert s.stage == "LOCATION" and engine.expects_for(s) == "location"

    engine.set_location(s, lat=31.52, lng=74.35, method="gps", address="Mall Road, Lahore")
    assert s.stage == "PHOTO" and engine.expects_for(s) == "photo"
    assert s.collected["_lat"] == 31.52 and s.collected["_location_address"] == "Mall Road, Lahore"

    replies = engine.set_photo(s, photo_path="data/photos/x.jpg", verified=True)
    assert s.stage == "CONFIRM"
    assert s.collected["_photo_path"] == "data/photos/x.jpg" and s.collected["_photo_verified"] is True
    assert any("summary" in r.lower() or "khulasa" in r.lower() for r in replies)


def test_skip_photo_goes_to_confirm() -> None:
    s = _new_session()
    s.stage = "PHOTO"
    s.collected = {**s.collected, "_schema": {"fields": [], "label_en": "X"}}
    replies = engine.skip_photo(s)
    assert s.stage == "CONFIRM"
    assert any("summary" in r.lower() or "khulasa" in r.lower() for r in replies)


def _dup_session():
    s = _new_session()
    s.stage = "DUPLICATE_CHECK"
    s.collected = {
        **s.collected,
        "_dup": {"complaint_id": "WASA-2026-00001", "status": "Submitted", "distance_m": 42.0},
    }
    return s


def test_duplicate_check_subscribe_goes_to_subscribing() -> None:
    s = _dup_session()
    assert engine.expects_for(s) == "duplicate"
    replies = _process(s, "subscribe", _rag_fn([]))
    assert s.stage == "SUBSCRIBING" and replies == []


def test_duplicate_check_submit_anyway_goes_to_submitting() -> None:
    s = _dup_session()
    replies = _process(s, "submit", _rag_fn([]))
    assert s.stage == "SUBMITTING" and replies == []
    assert s.collected.get("_dup_decided") is True


def test_duplicate_check_unrecognized_reprompts() -> None:
    s = _dup_session()
    replies = _process(s, "what?", _rag_fn([]))
    assert s.stage == "DUPLICATE_CHECK"  # stays put
    assert any("subscribe" in r.lower() for r in replies)


def test_duplicate_messages_show_existing_id() -> None:
    s = _dup_session()
    msgs = engine.duplicate_messages(s)
    assert any("WASA-2026-00001" in m for m in msgs)


def test_rag_emergency_path() -> None:
    rag = _rag_fn([_match(complaint_type="gas_leakage", label="Gas Leakage", priority="Critical",
                          emergency=True, self_help_en="Evacuate immediately.", fields=[FIELD_LOC])])
    s = _new_session(domain="Natural Gas")
    replies = _process(s, "i can smell gas", rag)
    assert s.priority == "Critical"
    assert any("⚠️" in r for r in replies)
    assert any("evacuate" in r.lower() for r in replies)   # KB self-help as the safety text


def test_rag_unavailable_is_graceful() -> None:
    s = _new_session()
    replies = _process(s, "my power is out", _none_fn)
    assert s.stage == "SELECT_TYPE" and s.status == "ACTIVE"   # no silent fallback
    assert s.complaint_type is None
    assert any("can't reach" in r.lower() or "rasai" in r.lower() for r in replies)


def test_no_match_is_graceful() -> None:
    s = _new_session()
    replies = _process(s, "asdfgh qwerty", _rag_fn([]))
    assert s.stage == "SELECT_TYPE"
    assert any("couldn't match" in r.lower() or "match nahi" in r.lower() for r in replies)


def test_low_score_is_no_match() -> None:
    s = _new_session()
    _process(s, "vague", _rag_fn([_match(score=0.05, fields=[FIELD_LOC])]))
    assert s.complaint_type is None and s.stage == "SELECT_TYPE"


def test_validation_dsl_min_length_enforced() -> None:
    rag = _rag_fn([_match(fields=[FIELD_LOC])])
    s = _new_session()
    _process(s, "leak in my street", rag)        # -> asks location
    _process(s, "abc", rag)                        # too short (<5) -> rejected
    assert "location" not in s.collected
    _process(s, "Street 5, Model Town", rag)       # ok
    assert s.collected.get("location") == "Street 5, Model Town"


def test_roman_urdu_uses_ur_prompt() -> None:
    rag = _rag_fn([_match(fields=[FIELD_LOC])])
    s = _new_session()
    replies = _process(s, "mere ghar mein pani nahi aa raha", rag)
    assert s.language == "ur"
    assert any("masla kahan hai" in r.lower() for r in replies)   # RAG prompt_ur


def test_catalog_fallback_only_when_enabled() -> None:
    settings = get_settings()
    settings.enable_catalog_fallback = True
    try:
        s = _new_session(domain="Electricity")
        _process(s, "there is a power failure in my area", _none_fn)  # RAG down -> catalog
        assert s.complaint_type == "power_failure"
    finally:
        settings.enable_catalog_fallback = False
