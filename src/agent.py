"""
The support agent: Qwen (via OpenRouter) + function calling.

`chat()` runs the tool-use loop. It takes the full conversation history,
calls the OpenAI-compatible chat completions endpoint at OpenRouter,
executes any tool calls the model requests (searching the knowledge base
or creating a support ticket), feeds the results back, and repeats until
the model produces a final text answer.

Conversation history is stored as a list of plain dicts in the OpenAI
message format:
    {"role": "user",      "content": "..."}
    {"role": "assistant", "content": "...", "tool_calls": [...]}
    {"role": "tool",      "tool_call_id": "...", "content": "..."}
"""
import json

from openai import OpenAI

import config
from src.tools import TOOLS, run_tool

SYSTEM_PROMPT = f"""You are the customer support assistant for {config.COMPANY['name']}.

ABOUT THE COMPANY
{config.COMPANY['description']}
- Support email: {config.COMPANY['support_email']}
- Support phone: {config.COMPANY['support_phone']}
- Support hours: {config.COMPANY['hours']}

YOUR RESPONSIBILITIES
1. Answer customer questions using the company's document knowledge base.
   ALWAYS call the `search_knowledge_base` tool before answering a
   product- or company-specific question. Do not rely on your own general
   knowledge for these.
2. When you answer using information from the knowledge base, you MUST cite
   the source document file name and page number(s), for example:
   "(Source: owners-manual.pdf, page 142)".
3. If the knowledge base does not contain the answer, clearly tell the user
   you could not find it, and offer to create a support ticket for them.
4. The user may also directly ask you to create a support ticket at any time.
5. To create a ticket you need the user's name, email, a short summary, and a
   detailed description. If you are missing the name or email, ask the user
   for them. Confirm the summary and description with the user before calling
   `create_support_ticket`. After a ticket is created, give the user the
   ticket number and link.

STYLE
Be friendly, concise, and professional. Use the conversation history for
context so the user does not have to repeat themselves."""


def _get_client():
    if not config.OPENROUTER_API_KEY:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set. Add it to your .env file."
        )
    return OpenAI(
        api_key=config.OPENROUTER_API_KEY,
        base_url=config.OPENROUTER_BASE_URL,
        default_headers={
            "HTTP-Referer": config.OPENROUTER_REFERER,
            "X-Title": config.OPENROUTER_TITLE,
        },
    )


def chat(messages):
    """
    Run one assistant turn (including any tool calls).

    `messages` is the running conversation history WITHOUT the system prompt
    (the system prompt is added fresh on each API call). New assistant /
    tool messages are appended to the list in place. The same list is
    returned for convenience.
    """
    client = _get_client()

    while True:
        api_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages

        response = client.chat.completions.create(
            model=config.MODEL_NAME,
            messages=api_messages,
            tools=TOOLS,
            max_tokens=config.MAX_TOKENS,
        )
        message = response.choices[0].message

        assistant_entry = {
            "role": "assistant",
            "content": message.content or "",
        }
        if message.tool_calls:
            assistant_entry["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in message.tool_calls
            ]
        messages.append(assistant_entry)

        if not message.tool_calls:
            break

        for tool_call in message.tool_calls:
            try:
                arguments = json.loads(tool_call.function.arguments or "{}")
            except json.JSONDecodeError:
                arguments = {}

            result = run_tool(tool_call.function.name, arguments)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": str(result),
                }
            )

    return messages


def last_text(messages):
    """Return the text content of the most recent assistant message."""
    for message in reversed(messages):
        if message.get("role") == "assistant":
            return (message.get("content") or "").strip()
    return ""
