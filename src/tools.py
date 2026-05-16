"""
Tool (function-calling) definitions and dispatch.

`TOOLS` is the schema list passed to the OpenAI-compatible API (OpenRouter).
`run_tool` executes a tool call by name and returns a string result that is
fed back to the model.

Schema format follows the OpenAI tool-calling spec:
    {"type": "function", "function": {"name": ..., "description": ..., "parameters": {...}}}
"""
from src import vectorstore, github_client

# --- Tool schemas exposed to the model --------------------------------------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": (
                "Search the company's document knowledge base (product manuals "
                "and documentation) for information to answer the user's "
                "question. Use this whenever the user asks a question that "
                "could be answered by company documentation. Returns relevant "
                "passages, each labelled with its source document file name "
                "and page number so you can cite them."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "What to look for in the knowledge base.",
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_support_ticket",
            "description": (
                "Create a support ticket in the issue tracking system. Use "
                "this when the knowledge base does not contain the answer to "
                "the user's question, or when the user explicitly asks to "
                "raise a ticket. Before calling this tool you must have the "
                "user's name and email; ask for them if they are missing, and "
                "confirm the summary and description with the user first."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "The user's full name.",
                    },
                    "email": {
                        "type": "string",
                        "description": "The user's email address.",
                    },
                    "summary": {
                        "type": "string",
                        "description": "A short title summarizing the issue.",
                    },
                    "description": {
                        "type": "string",
                        "description": (
                            "A detailed description of the issue, including "
                            "any troubleshooting already discussed."
                        ),
                    },
                },
                "required": ["name", "email", "summary", "description"],
            },
        },
    },
]


def _run_search(tool_input):
    hits = vectorstore.search(tool_input["query"])
    if not hits:
        return "No relevant information was found in the knowledge base."
    blocks = []
    for hit in hits:
        blocks.append(
            f"[Source: {hit['source']}, page {hit['page']}]\n{hit['text']}"
        )
    return "\n\n---\n\n".join(blocks)


def _run_create_ticket(tool_input):
    try:
        result = github_client.create_issue(
            name=tool_input["name"],
            email=tool_input["email"],
            summary=tool_input["summary"],
            description=tool_input["description"],
        )
        return (
            f"Support ticket created successfully. "
            f"Ticket #{result['number']} - {result['url']}"
        )
    except Exception as exc:
        return f"Failed to create the support ticket: {exc}"


def run_tool(name, tool_input):
    """Dispatch a tool call by name and return its result as a string."""
    if name == "search_knowledge_base":
        return _run_search(tool_input)
    if name == "create_support_ticket":
        return _run_create_ticket(tool_input)
    return f"Unknown tool: {name}"
