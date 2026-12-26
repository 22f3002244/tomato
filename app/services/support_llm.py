import os, json
from groq import Groq

MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
STATUSES = {"PLACED", "ACCEPTED", "READY", "PICKED_UP", "DELIVERED", "CANCELLED"}
TOOL = {"type": "function", "function": {
    "name": "get_order_status",
    "description": "Live status, payment, ETA and delay reason of the customer's order.",
    "parameters": {"type": "object", "properties": {}}}}   # no args: model cannot pick another order

def ask(question, facts):
    """Returns a grounded answer, or None so the caller can use its fallback."""
    try:
        client = Groq(timeout=8, max_retries=1)            # reads GROQ_API_KEY
        msgs = [{"role": "system", "content":
                 "You are Tomato support. Answer in 1-2 sentences using only the tool result. "
                 "Always write the status exactly as given, in capitals. Never guess a reason or time."},
                {"role": "user", "content": question}]
        first = client.chat.completions.create(model=MODEL, messages=msgs, tools=[TOOL],
            tool_choice={"type": "function", "function": {"name": "get_order_status"}})
        call = first.choices[0].message.tool_calls[0]
        msgs += [{"role": "assistant", "tool_calls": [{"id": call.id, "type": "function",
                    "function": {"name": "get_order_status", "arguments": "{}"}}]},
                 {"role": "tool", "tool_call_id": call.id, "content": json.dumps(facts())}]
        text = client.chat.completions.create(model=MODEL, messages=msgs, tools=[TOOL],
            tool_choice="none").choices[0].message.content or ""
        status = facts()["status"]
        wrong = any(s in text for s in STATUSES - {status})
        return text if status in text and not wrong else None
    except Exception as e:
        print("groq fallback:", type(e).__name__, e)
        return None
