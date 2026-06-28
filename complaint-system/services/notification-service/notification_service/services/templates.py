"""Bilingual (English + Roman Urdu) message templates, one place for all events.

Citizen-facing messages honour the complaint's language (default English). Officer-
facing messages (cluster alerts, escalation notices) are English. Each template
yields a (subject, body); SMS uses the body only.
"""

from __future__ import annotations

# Citizen-facing, by event then language.
CITIZEN: dict[str, dict[str, dict[str, str]]] = {
    "complaint.created": {
        "en": {
            "subject": "Complaint {cid} registered",
            "body": "Your complaint {cid} ({type_label}) has been registered with priority "
                    "{priority}. Track it anytime using this ID.",
        },
        "ur": {
            "subject": "Shikayat {cid} darj ho gayi",
            "body": "Aapki shikayat {cid} ({type_label}) priority {priority} ke sath darj kar li gayi hai. "
                    "Is ID se kabhi bhi status maaloom karein.",
        },
    },
    "complaint.status_changed": {
        "en": {
            "subject": "Update on complaint {cid}",
            "body": "Update on your complaint {cid}: the status is now '{to_status}'.",
        },
        "ur": {
            "subject": "Shikayat {cid} par update",
            "body": "Aapki shikayat {cid} ka status ab '{to_status}' hai.",
        },
    },
    "complaint.escalated": {
        "en": {
            "subject": "Complaint {cid} escalated",
            "body": "Your complaint {cid} has been escalated for urgent attention because the resolution "
                    "deadline passed. A senior officer is now handling it.",
        },
        "ur": {
            "subject": "Shikayat {cid} escalate kar di gayi",
            "body": "Aapki shikayat {cid} ko foran tawajjah ke liye escalate kar diya gaya hai kyunki muddat "
                    "guzar gayi. Ab ek senior officer ise dekh raha hai.",
        },
    },
}

# Officer-facing (English only).
OFFICER: dict[str, dict[str, str]] = {
    "complaint.escalated": {
        "subject": "[Action needed] Complaint {cid} auto-escalated (SLA breach)",
        "body": "Complaint {cid} (priority {priority}) breached its resolution SLA and was auto-escalated. "
                "Please review and action it.",
    },
    "cluster.detected": {
        "subject": "[Cluster alert] {count} related complaints in one area",
        "body": "Cluster alert: {count} related complaints have been reported near the same location for "
                "your organization. This may be an area-wide incident — please review.",
    },
}


def _fmt(template: str, ctx: dict) -> str:
    # Tolerate missing keys so a template never raises mid-dispatch.
    class _Safe(dict):
        def __missing__(self, key: str) -> str:  # noqa: D401
            return ""
    return template.format_map(_Safe(ctx))


def citizen_message(event: str, language: str, ctx: dict) -> tuple[str, str]:
    """(subject, body) for a citizen, in their language (falls back to English)."""
    by_lang = CITIZEN[event]
    chosen = by_lang.get(language if language in by_lang else "en")
    return _fmt(chosen["subject"], ctx), _fmt(chosen["body"], ctx)


def officer_message(event: str, ctx: dict) -> tuple[str, str]:
    """(subject, body) for an officer (English)."""
    tpl = OFFICER[event]
    return _fmt(tpl["subject"], ctx), _fmt(tpl["body"], ctx)
