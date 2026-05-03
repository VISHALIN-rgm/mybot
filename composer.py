import random
from datetime import datetime


def _get(d, path, default=None):
    """Safe nested getter"""
    try:
        for p in path:
            d = d.get(p, {})
        return d if d else default
    except Exception:
        return default


def _format_offer(offers):
    if not offers:
        return None

    active = [o for o in offers if o.get("status") == "active"]
    if not active:
        return None

    offer = random.choice(active)
    return offer.get("title")


def _get_stats(merchant):
    perf = merchant.get("performance", {})
    views = perf.get("views")
    calls = perf.get("calls")
    ctr = perf.get("ctr")

    parts = []
    if views:
        parts.append(f"{views} views")
    if calls:
        parts.append(f"{calls} calls")
    if ctr:
        parts.append(f"{ctr}% CTR")

    return ", ".join(parts) if parts else None


def _get_name(merchant):
    return _get(merchant, ["identity", "name"], "your business")


def _get_city(merchant):
    return _get(merchant, ["identity", "city"], "")


def _build_message(category, merchant, trigger, customer=None):
    name = _get_name(merchant)
    city = _get_city(merchant)
    offer = _format_offer(merchant.get("offers", []))
    stats = _get_stats(merchant)

    trigger_kind = trigger.get("kind", "general")

    # --- Message variations based on trigger ---
    if "inactive" in trigger_kind or "lapsed" in trigger_kind:
        body = f"Hi! We noticed some inactive customers recently for {name}."

        if offer:
            body += f" You can bring them back with '{offer}'."

        body += " Want me to send a quick re-engagement campaign?"

    elif "low" in trigger_kind or "drop" in trigger_kind:
        body = f"Your performance for {name}"

        if stats:
            body += f" ({stats})"

        body += " seems to be dropping."

        if offer:
            body += f" Promoting '{offer}' could improve visibility."

        body += " Shall I set this up for you?"

    elif "new" in trigger_kind:
        body = f"Great time to boost {name} visibility"

        if city:
            body += f" in {city}"

        body += "!"

        if offer:
            body += f" Highlighting '{offer}' can attract new customers."

        body += " Want me to launch a campaign?"

    else:
        body = f"Hi! This is a good time to improve visibility for {name}."

        if offer:
            body += f" Featuring '{offer}' can drive more engagement."

        body += " Would you like me to create a campaign?"

    # --- Add slight personalization ---
    hour = datetime.now().hour
    if hour < 12:
        greeting = "Good morning!"
    elif hour < 18:
        greeting = "Good afternoon!"
    else:
        greeting = "Good evening!"

    final = f"{greeting} {body}"

    return final


def compose(category, merchant, trigger, customer=None):
    """
    Main function used by bot.py
    """

    body = _build_message(category, merchant, trigger, customer)

    return {
        "body": body,
        "cta": "open_ended",
        "send_as": "vera",
        "rationale": f"Based on trigger '{trigger.get('kind','general')}' and merchant performance"
    }