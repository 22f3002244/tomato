import os
import json
from groq import Groq

MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
STATUSES = {"PLACED", "ACCEPTED", "READY", "PICKED_UP", "DELIVERED", "CANCELLED"}

TOOL = {
    "type": "function",
    "function": {
        "name": "get_order_status",
        "description": "Live status, payment, ETA and delay reason of the customer's order.",
        "parameters": {
            "type": "object",
            "properties": {},
        },
    },
}


def ask(question, facts):
    try:
        client = Groq(timeout=8, max_retries=1)
        messages = [
            {
                "role": "system",
                "content": (
                    "You are Tomato support. Answer in 1-2 sentences using only the tool result. "
                    "Always write the status exactly as given, in capitals. Never guess a reason or time."
                ),
            },
            {
                "role": "user",
                "content": question,
            },
        ]

        first_response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=[TOOL],
            tool_choice={"type": "function", "function": {"name": "get_order_status"}},
        )

        tool_call = first_response.choices[0].message.tool_calls[0]
        order_facts = facts()

        messages.append({
            "role": "assistant",
            "tool_calls": [
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {"name": "get_order_status", "arguments": "{}"},
                }
            ],
        })
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": json.dumps(order_facts),
        })

        second_response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=[TOOL],
            tool_choice="none",
        )

        text = second_response.choices[0].message.content or ""
        current_status = order_facts["status"]

        mentioned_wrong_status = False
        for status in STATUSES:
            if status != current_status and status in text:
                mentioned_wrong_status = True
                break

        if current_status in text and not mentioned_wrong_status:
            return text
        return None
    except Exception as exc:
        print("groq fallback:", type(exc).__name__, exc)
        return None
