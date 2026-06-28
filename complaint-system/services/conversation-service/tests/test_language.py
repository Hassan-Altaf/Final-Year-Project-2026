from conversation_service.services.language import detect_language


def test_detects_english() -> None:
    assert detect_language("My electricity has been out since this morning.") == "en"


def test_detects_roman_urdu() -> None:
    assert detect_language("mere ghar mein bijli nahi aa rahi hai") == "ur"
    assert detect_language("pani ki supply band hai kya karun") == "ur"


def test_empty_defaults_english() -> None:
    assert detect_language("") == "en"
