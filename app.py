"""
Streamlit web chat for the AutoCare Solutions support assistant.

Run locally:   streamlit run app.py
"""
import streamlit as st

import config
from src import agent, ingest

st.set_page_config(
    page_title=f"{config.COMPANY['name']} Support",
    page_icon="tools",
)


# --- Build the knowledge base index on first run -----------------------------
@st.cache_resource(show_spinner="Building the knowledge base index (first run only)...")
def ensure_index():
    """Build the vector index once per server process if it doesn't exist yet."""
    if not ingest.index_exists():
        ingest.build_index()
    return True


ensure_index()


# --- Page header -------------------------------------------------------------
st.title(f"{config.COMPANY['name']} Support Assistant")
st.caption(
    f"Ask a question about our products, or ask me to raise a support ticket. "
    f"Prefer a human? Reach us at {config.COMPANY['support_email']} - "
    f"{config.COMPANY['support_phone']} ({config.COMPANY['hours']})."
)

# --- Conversation state ------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []

if "processed_uploads" not in st.session_state:
    # Tracks file_id of uploads we've already indexed in this session so the
    # same file is not re-processed on every Streamlit re-run.
    st.session_state.processed_uploads = set()


def render_message(message):
    """Render a single message, skipping internal tool messages."""
    role = message.get("role")
    content = message.get("content")

    if role == "user" and content:
        with st.chat_message("user"):
            st.markdown(content)
        return

    if role == "assistant" and content:
        with st.chat_message("assistant"):
            st.markdown(content)
        return
    # tool messages and tool-call-only assistant messages are not shown.


# Replay the conversation so far.
for msg in st.session_state.messages:
    render_message(msg)


# --- Chat input --------------------------------------------------------------
prompt = st.chat_input("Type your question...")
if prompt:
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                st.session_state.messages = agent.chat(st.session_state.messages)
                reply = agent.last_text(st.session_state.messages)
            except Exception as exc:
                reply = (
                    f"Sorry, something went wrong while processing your request: {exc}"
                )
        st.markdown(reply or "_(no response)_")


# --- Sidebar -----------------------------------------------------------------
with st.sidebar:
    st.subheader("About")
    st.write(config.COMPANY["description"])
    st.caption(f"Model: `{config.MODEL_NAME}`")

    st.divider()

    # ---- Knowledge base management -----------------------------------------
    st.subheader("Knowledge base")
    st.caption("Add documents for the assistant to search. Supported: PDF, TXT, MD.")

    uploaded_files = st.file_uploader(
        "Upload documents",
        type=["pdf", "txt", "md"],
        accept_multiple_files=True,
        label_visibility="collapsed",
        key="kb_uploader",
    )

    if uploaded_files:
        # Process only files we haven't indexed yet this session.
        new_files = [
            f for f in uploaded_files
            if getattr(f, "file_id", f.name) not in st.session_state.processed_uploads
        ]
        for uploaded in new_files:
            # Save the uploaded bytes to data/documents/<name>
            target_path = config.DATA_DIR / uploaded.name
            config.DATA_DIR.mkdir(parents=True, exist_ok=True)
            target_path.write_bytes(uploaded.getbuffer())

            with st.spinner(f"Indexing {uploaded.name}..."):
                try:
                    chunk_count = ingest.add_document(target_path)
                    st.success(
                        f"Added '{uploaded.name}' to the knowledge base "
                        f"({chunk_count} chunk(s) indexed)."
                    )
                except Exception as exc:
                    st.error(f"Could not index {uploaded.name}: {exc}")

            st.session_state.processed_uploads.add(
                getattr(uploaded, "file_id", uploaded.name)
            )

    # ---- Currently indexed documents ---------------------------------------
    sources = ingest.list_sources()
    if sources:
        with st.expander(f"Indexed documents ({len(sources)})", expanded=False):
            for source in sources:
                col1, col2 = st.columns([4, 1])
                col1.write(f"- `{source}`")
                if col2.button("Remove", key=f"rm-{source}"):
                    ingest.remove_document(source)
                    # Also delete the file from disk so it isn't re-ingested next launch.
                    file_path = config.DATA_DIR / source
                    if file_path.exists():
                        try:
                            file_path.unlink()
                        except OSError:
                            pass
                    st.rerun()

    st.divider()

    if st.button("Clear conversation"):
        st.session_state.messages = []
        st.rerun()
