"""The guided-conversation state machine (UC-2).

The knowledge base (via rag-service `/retrieve`) is the SINGLE SOURCE OF TRUTH for
complaint types, fields, validation, prompts (EN/Roman Urdu), priority, emergency
flag and self-help (FR-07). Adding/editing a type or organization is a KB upload +
reindex with zero code change here.

Resolution is RAG-only by default. The built-in catalog is used ONLY when
`enable_catalog_fallback` is set AND RAG is unreachable / returns no match — never
silently. If RAG can't classify, the citizen gets a clear message (no stale data).

`process` mutates the session and returns this turn's assistant replies.
"""

from __future__ import annotations

from typing import Awaitable, Callable, Protocol

from ..config import get_settings
from .catalog import FIELDS, get_type
from .validation import validate_value


class _LLM(Protocol):
    async def detect_language(self, text: str) -> str: ...
    async def classify(self, text: str, domain: str) -> str | None: ...


# retrieve_fn(org_id, query) -> structured RetrieveResponse dict | None (None on error)
RetrieveFn = Callable[[int, str], Awaitable[dict | None]]

# Universal contact fields, appended after the KB (org-specific) fields. These are
# not organization-specific, so they live here rather than in every KB document.
CONTACT_FIELDS: list[dict] = [
    {"name": "contact_name", "label_en": "Name", "label_ur": "Naam",
     "prompt_en": "What is your full name?", "prompt_ur": "Aapka poora naam kya hai?",
     "data_type": "text", "required": True, "choices": [], "validation": "min_length:3"},
    {"name": "contact_phone", "label_en": "Phone", "label_ur": "Phone",
     "prompt_en": "Your mobile number? (03XXXXXXXXX)", "prompt_ur": "Aapka mobile number? (03XXXXXXXXX)",
     "data_type": "phone", "required": True, "choices": [], "validation": ""},
]

T: dict[str, dict[str, str]] = {
    "greeting": {
        "en": "Hello! I'll help you file a complaint with {org}.",
        "ur": "Assalam-o-alaikum! Main {org} ke liye aapki shikayat darj karne mein madad karunga.",
    },
    "ask_describe": {
        "en": "Please describe your problem in a sentence or two.",
        "ur": "Baraye meharbani apna masla ek do jumlon mein bayan karein.",
    },
    "no_match": {
        "en": "I couldn't match your description to a known complaint type for {org}. "
        "Please describe the problem a bit differently.",
        "ur": "Main aapki tafseel ko {org} ki kisi maaroof shikayat qism se match nahi kar saka. "
        "Baraye meharbani masla thora mukhtalif andaaz mein bayan karein.",
    },
    "rag_unavailable": {
        "en": "Sorry — I can't reach the complaint catalogue right now. Please try again in a moment.",
        "ur": "Maazrat — abhi complaint catalogue tak rasai nahi ho pa rahi. Baraye meharbani thori dair baad koshish karein.",
    },
    "classified": {"en": "Got it — this looks like: {label}.", "ur": "Theek hai — yeh lagta hai: {label}."},
    "self_help": {"en": "💡 Tip: {tip}", "ur": "💡 Mashwara: {tip}"},
    "safety": {"en": "⚠️ {tip}", "ur": "⚠️ {tip}"},
    "safety_default": {
        "en": "⚠️ This is an emergency — please follow safety precautions and call the emergency helpline now.",
        "ur": "⚠️ Yeh emergency hai — ehtiyati tadabeer ikhtiyar karein aur emergency helpline ko abhi call karein.",
    },
    "ask_location": {
        "en": "Now, where is the problem located? Share your location on the map, or type the address.",
        "ur": "Ab batayein masla kahan hai? Map par apni location share karein, ya address type karein.",
    },
    "location_set": {"en": "📍 Location noted: {addr}", "ur": "📍 Location darj: {addr}"},
    "ask_photo": {
        "en": "Optional: attach a photo as evidence, or type 'skip' to continue.",
        "ur": "Aikhtiyari: saboot ke tor par tasveer lagayein, ya jari rakhne ke liye 'skip' likhein.",
    },
    "photo_verified": {
        "en": "📷 Photo attached and AI-verified as relevant.",
        "ur": "📷 Tasveer lag gayi aur AI ne munasib tasdeeq kar di.",
    },
    "photo_unverified": {
        "en": "📷 Photo attached (couldn't auto-verify; an officer will review it).",
        "ur": "📷 Tasveer lag gayi (khudkar tasdeeq nahi ho saki; officer review karega).",
    },
    "photo_skipped": {"en": "No photo added.", "ur": "Koi tasveer nahi lagai gayi."},
    "dup_found": {
        "en": "⚠️ A similar complaint that is still open already exists near this location:",
        "ur": "⚠️ Is maqam ke qareeb ek isi tarah ki shikayat pehle se mojood hai jo abhi khatam nahi hui:",
    },
    "dup_options": {
        "en": "Would you like to:\n• type 'subscribe' to get updates on it, or\n• type 'submit' to file a new complaint anyway?",
        "ur": "Aap kya karna chahenge:\n• 'subscribe' likhein us par updates ke liye, ya\n• 'submit' likhein nayi shikayat darj karne ke liye?",
    },
    "dup_reprompt": {
        "en": "Please type 'subscribe' to follow the existing complaint, or 'submit' to file a new one.",
        "ur": "Baraye meharbani 'subscribe' likhein mojooda shikayat follow karne ke liye, ya 'submit' nayi ke liye.",
    },
    "dup_subscribed": {
        "en": "✅ Done — you're now subscribed to updates on {cid}. You can track it anytime with that ID.",
        "ur": "✅ Ho gaya — ab aap {cid} ke updates ke liye subscribe hain. Is ID se kabhi bhi track kar sakte hain.",
    },
    "summary_header": {"en": "Here's a summary of your complaint:", "ur": "Aapki shikayat ka khulasa:"},
    "review_intro": {
        "en": "Almost done! Please review your complaint summary below, then tap "
        "“Submit Complaint” to send it.",
        "ur": "Taqreeban ho gaya! Neeche apni shikayat ka khulasa dekh lein, phir "
        "“Submit Complaint” par tap karein.",
    },
    "confirm_prompt": {
        "en": "Type 'confirm' to submit, or 'cancel' to discard.",
        "ur": "Submit karne ke liye 'confirm' likhein, ya radd karne ke liye 'cancel'.",
    },
    "completed": {
        "en": "✅ Thank you, {name}! Your {type} complaint for {org} has been recorded "
        "(priority: {priority}). Submission, the official PDF and SMS/email updates will be "
        "enabled once the complaint service is connected.",
        "ur": "✅ Shukriya, {name}! Aapki {type} shikayat {org} ke liye record kar li gayi hai (priority: {priority}).",
    },
    "cancelled": {
        "en": "No problem — I've discarded this draft. You can start again anytime.",
        "ur": "Koi baat nahi — maine yeh draft radd kar diya. Aap dobara shuru kar sakte hain.",
    },
    "already_done": {
        "en": "This conversation is already complete. Start a new chat to file another complaint.",
        "ur": "Yeh guftugu mukammal ho chuki hai. Nayi shikayat ke liye naya chat shuru karein.",
    },
}

_DESCRIPTION_LABEL = {"en": "Description", "ur": "Tafseel"}
_CONFIRM_WORDS = {"confirm", "yes", "haan", "han", "ok", "okay", "theek", "submit"}
_CANCEL_WORDS = {"cancel", "radd"}
_SKIP_WORDS = {"skip", "no", "nahi", "nahin", "later", "baad"}
# Duplicate-warning choices.
_SUBSCRIBE_WORDS = {"subscribe", "updates", "follow", "notify", "1"}
_SUBMIT_ANYWAY_WORDS = {"submit", "anyway", "new", "naya", "phir", "2"}


def _t(key: str, lang: str, **kwargs) -> str:
    template = T[key].get(lang, T[key]["en"])
    return template.format(**kwargs) if kwargs else template


def _field_label(f: dict, lang: str) -> str:
    return (f.get("label_ur") if lang == "ur" else None) or f.get("label_en") or f.get("name", "")


def _field_prompt(f: dict, lang: str) -> str:
    return (f.get("prompt_ur") if lang == "ur" else None) or f.get("prompt_en") or _field_label(f, lang)


def _type_label(schema: dict, lang: str) -> str:
    return (schema.get("label_ur") if lang == "ur" else None) or schema.get("label_en", "")


def _self_help(schema: dict, lang: str) -> str:
    return (schema.get("self_help_ur") if lang == "ur" else None) or schema.get("self_help_en", "")


def greeting(session) -> list[str]:
    org = session.collected.get("_org_name", "the organization")
    return [_t("greeting", "en", org=org), _t("ask_describe", "en")]


# --------------------------------------------------------------------------- #
# Schema resolution (RAG single source; catalog only behind explicit flag)
# --------------------------------------------------------------------------- #
def _rag_schema(match: dict) -> dict:
    fields = [
        {
            "name": f["name"],
            "label_en": f.get("label") or f["name"],
            "label_ur": f.get("label") or f["name"],
            "prompt_en": f.get("prompt_en") or f.get("label") or f["name"],
            "prompt_ur": f.get("prompt_ur") or f.get("prompt_en") or f.get("label") or f["name"],
            "data_type": f.get("data_type", "text"),
            "required": bool(f.get("required", True)),
            "choices": f.get("choices") or [],
            "validation": f.get("validation", ""),
        }
        for f in match.get("fields", [])
    ]
    return {
        "complaint_type": match["complaint_type"],
        "label_en": match.get("label") or match["complaint_type"],
        "label_ur": match.get("label") or match["complaint_type"],
        "priority": match.get("priority", "Medium"),
        "emergency": bool(match.get("emergency")),
        "self_help_en": match.get("self_help_en", ""),
        "self_help_ur": match.get("self_help_ur", ""),
        "source": "rag",
        "fields": fields + CONTACT_FIELDS,
    }


async def _catalog_schema(session, text: str, llm: _LLM) -> dict | None:
    type_key = await llm.classify(text, session.domain)
    if not type_key:
        return None
    ctype = get_type(session.domain, type_key)
    if ctype is None:
        return None
    fields = [
        {
            "name": FIELDS[k].key, "label_en": FIELDS[k].label_en, "label_ur": FIELDS[k].label_ur,
            "prompt_en": FIELDS[k].label_en, "prompt_ur": FIELDS[k].label_ur,
            "data_type": FIELDS[k].ftype, "required": FIELDS[k].required,
            "choices": list(FIELDS[k].choices or []), "validation": "",
        }
        for k in ctype.field_keys
    ]
    return {
        "complaint_type": ctype.key, "label_en": ctype.label_en, "label_ur": ctype.label_ur,
        "priority": ctype.priority, "emergency": ctype.emergency,
        "self_help_en": ctype.self_help_en, "self_help_ur": ctype.self_help_ur,
        "source": "catalog", "fields": fields + CONTACT_FIELDS,
    }


async def _resolve_schema(session, text: str, llm: _LLM, retrieve_fn: RetrieveFn) -> tuple[dict | None, str | None]:
    """Return (schema, error). error ∈ {None, 'rag_unavailable', 'no_match'}."""
    settings = get_settings()
    response = await retrieve_fn(session.org_id, text)

    if response is None:  # RAG unreachable
        if settings.enable_catalog_fallback:
            fallback = await _catalog_schema(session, text, llm)
            if fallback:
                return fallback, None
        return None, "rag_unavailable"

    matches = response.get("matches") or []
    if matches and float(matches[0].get("score", 0)) >= settings.rag_match_threshold:
        return _rag_schema(matches[0]), None

    # Reachable but no usable match.
    if settings.enable_catalog_fallback:
        fallback = await _catalog_schema(session, text, llm)
        if fallback:
            return fallback, None
    return None, "no_match"


def _current_field(session) -> dict | None:
    schema = session.collected.get("_schema")
    if not schema:
        return None
    for fld in schema["fields"]:
        if fld["name"] not in session.collected:
            return fld
    return None


def field_progress(session) -> tuple[int, int]:
    """(collected, total) over the resolved schema fields — for the UI progress bar."""
    schema = session.collected.get("_schema")
    if not schema:
        return 0, 0
    fields = schema["fields"]
    done = sum(1 for f in fields if f["name"] in session.collected)
    return done, len(fields)


def build_summary(session, lang: str) -> dict:
    """Structured complaint summary for the confirmation card (rendered by the UI).

    Returns {"items": [{"label", "value"}...], "photo": {...}|None, "priority": str}.
    """
    schema = session.collected.get("_schema", {})
    items: list[dict] = [
        {"label": "Organization" if lang == "en" else "Idara", "value": session.collected.get("_org_name", "")},
        {"label": "Type" if lang == "en" else "Qism", "value": _type_label(schema, lang)},
    ]
    if "description" in session.collected:
        items.append({"label": _DESCRIPTION_LABEL[lang], "value": session.collected["description"]})
    for fld in schema.get("fields", []):
        if fld["name"] in session.collected:
            items.append({"label": _field_label(fld, lang), "value": str(session.collected[fld["name"]])})
    if session.collected.get("_location_address"):
        items.append({
            "label": "Location" if lang == "en" else "Maqam",
            "value": session.collected["_location_address"],
        })

    photo = None
    if session.collected.get("_photo_path"):
        photo = {"attached": True, "verified": bool(session.collected.get("_photo_verified"))}

    return {"items": items, "photo": photo, "priority": session.priority}


def _summary(session, lang: str) -> list[str]:
    """Plain-text summary (kept for message history / non-card fallback)."""
    schema = session.collected.get("_schema", {})
    lines = [_t("summary_header", lang)]
    lines.append(f"• {'Organization' if lang == 'en' else 'Idara'}: {session.collected.get('_org_name', '')}")
    lines.append(f"• {'Type' if lang == 'en' else 'Qism'}: {_type_label(schema, lang)}")
    lines.append(f"• {'Priority' if lang == 'en' else 'Priority'}: {session.priority}")
    if "description" in session.collected:
        lines.append(f"• {_DESCRIPTION_LABEL[lang]}: {session.collected['description']}")
    for fld in schema.get("fields", []):
        if fld["name"] in session.collected:
            lines.append(f"• {_field_label(fld, lang)}: {session.collected[fld['name']]}")
    if session.collected.get("_location_address"):
        loc_label = "Location" if lang == "en" else "Maqam"
        lines.append(f"• {loc_label}: {session.collected['_location_address']}")
    if session.collected.get("_photo_path"):
        verified = session.collected.get("_photo_verified")
        tag = ("verified" if verified else "unverified") if lang == "en" else (
            "tasdeeq-shuda" if verified else "ghair-tasdeeq")
        photo_label = "Photo" if lang == "en" else "Tasveer"
        lines.append(f"• {photo_label}: attached ({tag})")
    return ["\n".join(lines), _t("confirm_prompt", lang)]


def _review_replies(session, lang: str) -> list[str]:
    """The confirmation turn: a short intro; the details render in the UI summary card."""
    return [_t("review_intro", lang)]


def expects_for(session) -> str:
    """UI input to render next: 'location' | 'photo' | 'duplicate' | 'confirm' | 'text'."""
    if session.stage == "LOCATION":
        return "location"
    if session.stage == "PHOTO":
        return "photo"
    if session.stage == "DUPLICATE_CHECK":
        return "duplicate"
    if session.stage == "CONFIRM":
        return "confirm"
    return "text"


def _dup_detail(match: dict, lang: str) -> str:
    cid = match.get("complaint_id", "")
    status = match.get("status", "")
    dist = match.get("distance_m")
    away = f"{round(dist)} m" if isinstance(dist, (int, float)) else "?"
    if lang == "ur":
        return f"• ID: {cid}\n• Status: {status}\n• Taqreeban {away} door"
    return f"• ID: {cid}\n• Status: {status}\n• About {away} away"


def duplicate_messages(session) -> list[str]:
    """The bilingual duplicate-warning turn (warning + the two options)."""
    lang = session.language
    match = session.collected.get("_dup") or {}
    return [f"{_t('dup_found', lang)}\n{_dup_detail(match, lang)}", _t("dup_options", lang)]


def subscribed_message(session, complaint_id: str) -> list[str]:
    return [_t("dup_subscribed", session.language, cid=complaint_id)]


def _advance_after_fields(session, lang: str) -> list[str]:
    """All fields collected → move to the LOCATION step."""
    session.stage = "LOCATION"
    return [_t("ask_location", lang)]


def set_location(session, *, lat: float | None, lng: float | None, method: str, address: str | None) -> list[str]:
    """Record a location (GPS/pin/manual) and advance to the PHOTO step."""
    lang = session.language
    session.collected = {
        **session.collected,
        "_lat": lat,
        "_lng": lng,
        "_location_method": method,
        "_location_address": address,
    }
    session.stage = "PHOTO"
    replies = []
    if address:
        replies.append(_t("location_set", lang, addr=address))
    replies.append(_t("ask_photo", lang))
    return replies


def set_photo(session, *, photo_path: str, verified: bool | None) -> list[str]:
    """Record an attached photo and advance to CONFIRM."""
    lang = session.language
    session.collected = {**session.collected, "_photo_path": photo_path, "_photo_verified": verified}
    session.stage = "CONFIRM"
    intro = _t("photo_verified", lang) if verified else _t("photo_unverified", lang)
    return [intro, *_review_replies(session, lang)]


def skip_photo(session) -> list[str]:
    lang = session.language
    session.stage = "CONFIRM"
    return [_t("photo_skipped", lang), *_review_replies(session, lang)]


async def process(session, text: str, *, llm: _LLM, retrieve_fn: RetrieveFn) -> list[str]:
    if session.status != "ACTIVE":
        return [_t("already_done", session.language)]

    # ---- Stage: classify + retrieve schema from the KB (RAG) --------------- #
    if session.stage == "SELECT_TYPE":
        session.language = await llm.detect_language(text)
        lang = session.language

        schema, error = await _resolve_schema(session, text, llm, retrieve_fn)
        if schema is None:
            org = session.collected.get("_org_name", "")
            return [_t("rag_unavailable", lang)] if error == "rag_unavailable" else [_t("no_match", lang, org=org)]

        session.complaint_type = schema["complaint_type"]
        session.priority = schema["priority"]
        session.collected = {**session.collected, "description": text.strip(), "_schema": schema}

        replies = [_t("classified", lang, label=_type_label(schema, lang))]
        tip = _self_help(schema, lang)
        if schema.get("emergency"):
            replies.append(_t("safety", lang, tip=tip) if tip else _t("safety_default", lang))
        elif tip:
            replies.append(_t("self_help", lang, tip=tip))

        session.stage = "COLLECT"
        nxt = _current_field(session)
        if nxt is None:
            replies.extend(_advance_after_fields(session, lang))
        else:
            replies.append(_field_prompt(nxt, lang))
        return replies

    # ---- Stage: collect fields one at a time ------------------------------- #
    if session.stage == "COLLECT":
        lang = session.language
        fld = _current_field(session)
        if fld is None:
            return _advance_after_fields(session, lang)
        ok, value, err_en, err_ur = validate_value(
            fld["data_type"], text,
            choices=fld.get("choices"), required=fld.get("required", True), validation=fld.get("validation", ""),
        )
        if not ok:
            return [err_ur if lang == "ur" else err_en]
        session.collected = {**session.collected, fld["name"]: value}
        nxt = _current_field(session)
        if nxt is None:
            return _advance_after_fields(session, lang)
        return [_field_prompt(nxt, lang)]

    # ---- Stage: location (typing here = manual-address fallback) ----------- #
    if session.stage == "LOCATION":
        lang = session.language
        address = text.strip()
        if len(address) < 3:
            return [_t("ask_location", lang)]
        return set_location(session, lat=None, lng=None, method="manual", address=address)

    # ---- Stage: optional photo (type 'skip'; upload via /photo endpoint) --- #
    if session.stage == "PHOTO":
        lang = session.language
        low = text.strip().lower()
        if any(word == low or word in low.split() for word in _SKIP_WORDS):
            return skip_photo(session)
        return [_t("ask_photo", lang)]

    # ---- Stage: confirm or cancel ------------------------------------------ #
    if session.stage == "CONFIRM":
        lang = session.language
        low = text.strip().lower()
        if any(word == low or word in low.split() for word in _CONFIRM_WORDS):
            # Hand off to the orchestration layer, which runs the duplicate gate and
            # then creates the real complaint (complaint-service) before COMPLETED.
            session.stage = "SUBMITTING"
            return []
        if any(word == low or word in low.split() for word in _CANCEL_WORDS):
            session.stage = "DONE"
            session.status = "ABANDONED"
            return [_t("cancelled", lang)]
        return [_t("confirm_prompt", lang)]

    # ---- Stage: duplicate found — subscribe or submit anyway (FR-13) ------- #
    if session.stage == "DUPLICATE_CHECK":
        lang = session.language
        low = text.strip().lower()
        if any(word == low or word in low.split() for word in _SUBSCRIBE_WORDS):
            session.stage = "SUBSCRIBING"  # orchestration subscribes + finalizes
            return []
        if any(word == low or word in low.split() for word in _SUBMIT_ANYWAY_WORDS):
            session.collected = {**session.collected, "_dup_decided": True}
            session.stage = "SUBMITTING"  # orchestration creates a new complaint
            return []
        return [_t("dup_reprompt", lang)]

    return [_t("already_done", session.language)]
