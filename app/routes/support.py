from flask import Blueprint, jsonify
from app.services import support_llm
from app.services.delay import delay_reason
from app.services.tracking import snapshot
from app.utils.validation import body
from app.utils.security import auth, own_order

bp = Blueprint("support", __name__)

@bp.post("/api/support/ask")
@auth("customer", "admin")
def support():
    d = body(order_id=int, question=str)
    o = own_order(d["order_id"])        # the "tool": real data, ownership checked
    s, why = snapshot(o), delay_reason(o)
    answer = f"Order {o.id} is {o.status}."
    if s["eta_seconds"] is not None:
        answer += f" ETA about {max(1, s['eta_seconds'] // 60)} min."
    if "late" in d["question"].lower():
        answer += f" Delay check: {why.replace('_', ' ').lower()}."
    llm = support_llm.ask(d["question"][:500], lambda: s | {"delay_reason": why})
    return jsonify(answer=llm or answer, source="groq" if llm else "rules", delay_reason=why, data=s)
