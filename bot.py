import os
import time
from datetime import datetime, timezone
from typing import Optional
from fastapi import FastAPI
from pydantic import BaseModel

from composer import compose
from conversation import handle_reply, is_auto_reply

app = FastAPI()

contexts = {}
conversations = {}
suppressed = set()

# ---------- Schemas ----------
class ContextBody(BaseModel):
    scope: str
    context_id: str
    version: int
    payload: dict
    delivered_at: Optional[str] = None


class TickBody(BaseModel):
    now: str
    available_triggers: list = []


class ReplyBody(BaseModel):
    conversation_id: str
    merchant_id: str = None
    customer_id: str = None
    from_role: str
    message: str
    received_at: str
    turn_number: int


# ---------- Helpers ----------
def get_ctx(scope, cid):
    return contexts.get((scope, cid), {}).get("payload")


def count_scope(scope):
    return sum(1 for (s, _) in contexts if s == scope)


# ---------- Endpoints ----------
@app.get("/v1/healthz")
async def healthz():
    return {
        "status": "ok",
        "contexts_loaded": {
            "category": count_scope("category"),
            "merchant": count_scope("merchant"),
            "customer": count_scope("customer"),
            "trigger": count_scope("trigger"),
        }
    }


@app.get("/v1/metadata")
async def metadata():
    return {"team_name": "Vera Builder", "model": "gemini-2.0-flash"}


@app.post("/v1/context")
async def context(body: ContextBody):
    key = (body.scope, body.context_id)

    if key in contexts and contexts[key]["version"] >= body.version:
        return {"accepted": False, "reason": "stale_version"}

    contexts[key] = {"version": body.version, "payload": body.payload}
    return {"accepted": True}


# ---------- FIXED TICK ----------
@app.post("/v1/tick")
async def tick(body: TickBody):
    actions = []

    for tid in body.available_triggers:
        trg = get_ctx("trigger", tid)
        if not trg:
            continue

        merchant_id = trg.get("merchant_id")
        if not merchant_id:
            continue

        merchant = get_ctx("merchant", merchant_id)
        if not merchant:
            continue

        cat_slug = merchant.get("category_slug", "").lower()
        category = get_ctx("category", cat_slug)

        # fallback fix
        if not category:
            for (s, _), v in contexts.items():
                if s == "category":
                    category = v["payload"]
                    break

        result = compose(category, merchant, trg)

        actions.append({
            "conversation_id": f"c_{tid}",
            "merchant_id": merchant_id,
            "customer_id": trg.get("customer_id"),
            "trigger_id": tid,
            "body": result["body"],
            "cta": result["cta"],
            "send_as": "vera"
        })

    return {"actions": actions}


@app.post("/v1/reply")
async def reply(body: ReplyBody):
    if is_auto_reply(body.message):
        return {"action": "end"}

    result = handle_reply(body.message)
    return {"action": "send", "body": result}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("bot:app", host="0.0.0.0", port=8080)