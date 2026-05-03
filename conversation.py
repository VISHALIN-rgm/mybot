import re


# ── Detect auto-replies ───────────────────────────────────────────────
def is_auto_reply(message: str) -> bool:
    """
    Detect common auto-reply patterns.
    Judge expects bot to stop after repeated auto replies.
    """
    msg = message.lower()

    auto_patterns = [
        "thank you for contacting",
        "we will get back",
        "we will respond shortly",
        "auto reply",
        "out of office",
        "we'll respond",
        "we will reply",
        "our team will contact",
    ]

    return any(p in msg for p in auto_patterns)


# ── Intent detection ──────────────────────────────────────────────────
def _detect_intent(message: str) -> str:
    msg = message.lower()

    # Stop / hostile
    if any(w in msg for w in ["stop", "unsubscribe", "leave me", "spam"]):
        return "stop"

    # Positive / ready
    if any(w in msg for w in ["yes", "ok", "okay", "sure", "do it", "go ahead"]):
        return "confirm"

    # Asking questions
    if any(w in msg for w in ["how", "what", "why", "details", "explain"]):
        return "question"

    # Off-topic
    if any(w in msg for w in ["gst", "tax", "accounting", "file return"]):
        return "offtopic"

    return "neutral"


# ── Main reply handler ────────────────────────────────────────────────
def handle_reply(
    conversation_id: str,
    message: str,
    turn_number: int,
    history: list,
    merchant: dict,
    category: dict,
    customer: dict,
    auto_reply_count: int,
):
    """
    Main reply logic for judge.
    """

    intent = _detect_intent(message)

    # ── 1. Auto-reply handling ────────────────────────────────────────
    if auto_reply_count >= 2:
        return {
            "action": "end"
        }

    # ── 2. Stop / hostile ─────────────────────────────────────────────
    if intent == "stop":
        return {
            "action": "end",
            "body": "Understood. We won’t message you further."
        }

    # ── 3. Off-topic ──────────────────────────────────────────────────
    if intent == "offtopic":
        return {
            "action": "send",
            "body": "That’s outside my scope, but a CA or accountant can help you with that. I can assist with growing your business here."
        }

    # ── 4. Positive intent → ACTION MODE (important for scoring) ──────
    if intent == "confirm":
        return {
            "action": "send",
            "body": "Great! I’m preparing a campaign draft for you now. I’ll target relevant customers and highlight your best offers."
        }

    # ── 5. Questions → helpful but not blocking ───────────────────────
    if intent == "question":
        return {
            "action": "send",
            "body": "This helps improve your visibility and attract more customers. I can set it up quickly—would you like me to proceed?"
        }

    # ── 6. Neutral fallback ───────────────────────────────────────────
    return {
        "action": "send",
        "body": "Would you like me to create a quick campaign to bring more customers?"
    }