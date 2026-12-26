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
    data = body(order_id=int, question=str)
    order = own_order(data["order_id"])

    order_snapshot = snapshot(order)
    reason = delay_reason(order)

    fallback_answer = f"Order {order.id} is {order.status}."
    if order_snapshot["eta_seconds"] is not None:
        eta_minutes = max(1, order_snapshot["eta_seconds"] // 60)
        fallback_answer += f" ETA about {eta_minutes} min."

    if "late" in data["question"].lower():
        readable_reason = reason.replace("_", " ").lower()
        fallback_answer += f" Delay check: {readable_reason}."

    def get_facts():
        facts = dict(order_snapshot)
        facts["delay_reason"] = reason
        return facts

    llm_answer = support_llm.ask(data["question"][:500], get_facts)

    if llm_answer:
        final_answer = llm_answer
        source = "groq"
    else:
        final_answer = fallback_answer
        source = "rules"

    return jsonify(
        answer=final_answer,
        source=source,
        delay_reason=reason,
        data=order_snapshot,
    )
