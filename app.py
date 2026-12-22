
import streamlit as st
from google import genai
from google.genai import types
import os

st.set_page_config(
    page_title="ZUNO AI",
    page_icon="🤖",
    layout="centered"
)

st.markdown("""
<style>
:root { color-scheme: light; }
.stApp {
    background: radial-gradient(circle at 12% 8%, #eee9ff 0, transparent 34%),
                radial-gradient(circle at 88% 92%, #e5f0ff 0, transparent 32%),
                #f8f7fc;
    color: #25213a;
}
[data-testid="stHeader"] { background: rgba(248,247,252,0.82); }
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #eeeaff 0%, #f5f2ff 55%, #edf3ff 100%);
    border-right: 1px solid #e2dcf5;
}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 { color: #34265f; }
.stApp h1 { color: #39266f; letter-spacing: -1.2px; }
.stApp p, .stApp label { color: #514b68; }
.stButton > button {
    border: 1px solid #d9d0f2; border-radius: 12px;
    background: #ffffff; color: #49377c; transition: all .2s ease;
}
.stButton > button:hover {
    border-color: #9d88df; background: #f0ebff; color: #35215f;
}
[data-testid="stChatMessage"] {
    border: 1px solid #e8e2f5; border-radius: 18px;
    background: rgba(255,255,255,.82); padding: 1rem;
}
[data-testid="stChatInput"] {
    border: 1px solid #dcd3f3; border-radius: 16px;
    background: #ffffff;
}
[data-testid="stChatInput"]:focus-within {
    border-color: #9b85df; box-shadow: 0 0 0 2px rgba(155,133,223,.14);
}
[data-testid="stExpander"] {
    border: 1px solid #e2dcf2; border-radius: 12px; background: rgba(255,255,255,.65);
}
hr { border-color: #e4def2; }
</style>
""", unsafe_allow_html=True)

st.title("✦ ZUNO AI")
st.caption("Your intelligent assistant | Powered by Gemini")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        st.info("Gemini API access is not configured yet.")

import sqlite3
import uuid

if "chat_db" not in st.session_state:
    st.session_state.chat_db = sqlite3.connect(
        ":memory:",
        check_same_thread=False
    )

db = st.session_state.chat_db

db.execute("""
CREATE TABLE IF NOT EXISTS chats (
    id TEXT PRIMARY KEY,
    title TEXT
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id TEXT,
    role TEXT,
    content TEXT
)
""")

db.commit()


def new_chat():
    cid = str(uuid.uuid4())
    db.execute(
        "INSERT INTO chats VALUES (?, ?)",
        (cid, "New Chat")
    )
    db.commit()
    return cid


def get_chats():
    return db.execute(
        "SELECT id, title FROM chats ORDER BY rowid DESC"
    ).fetchall()


def load_messages(cid):
    return [
        {"role": role, "content": content}
        for role, content in db.execute(
            """SELECT role, content FROM messages
            WHERE chat_id=? ORDER BY id""",
            (cid,)
        ).fetchall()
    ]


def save_history():
    messages = st.session_state.messages

    db.execute(
        "DELETE FROM messages WHERE chat_id=?",
        (st.session_state.current_chat,)
    )

    db.executemany(
        """INSERT INTO messages
        (chat_id, role, content) VALUES (?, ?, ?)""",
        [
            (
                st.session_state.current_chat,
                msg["role"],
                msg["content"]
            )
            for msg in messages
        ]
    )

    if messages:
        db.execute(
            """UPDATE chats SET title=?
            WHERE id=? AND title='New Chat'""",
            (
                messages[0]["content"][:35],
                st.session_state.current_chat
            )
        )

    db.commit()


if "current_chat" not in st.session_state:
    chats = get_chats()

    st.session_state.current_chat = (
        chats[0][0] if chats else new_chat()
    )

    st.session_state.messages = load_messages(
        st.session_state.current_chat
    )

if "messages" not in st.session_state:
    st.session_state.messages = load_messages(
        st.session_state.current_chat
    )

save_history()

chat_id = st.session_state.current_chat


with st.sidebar:
    st.header("✦ ZUNO AI")
    st.caption("Your intelligent assistant")

    if st.button("➕ New Chat", use_container_width=True):
        save_history()
        st.session_state.current_chat = new_chat()
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.subheader("💬 Chat History")

    for cid, title in get_chats():
        if st.button(
            title,
            key=cid,
            use_container_width=True
        ):
            save_history()
            st.session_state.current_chat = cid
            st.session_state.messages = load_messages(cid)
            st.rerun()

    st.divider()

    with st.expander("✏️ Rename Chat"):
        title = st.text_input(
            "New title",
            key=f"rename_{chat_id}"
        )

        if st.button("Save Title") and title.strip():
            db.execute(
                "UPDATE chats SET title=? WHERE id=?",
                (title.strip(), chat_id)
            )
            db.commit()
            st.rerun()

    with st.expander("🗑️ Delete Chat"):
        confirm = st.checkbox(
            "Confirm deletion",
            key=f"delete_{chat_id}"
        )

        if st.button("Delete Chat", disabled=not confirm):
            db.execute(
                "DELETE FROM messages WHERE chat_id=?",
                (chat_id,)
            )

            db.execute(
                "DELETE FROM chats WHERE id=?",
                (chat_id,)
            )

            db.commit()

            chats = get_chats()

            st.session_state.current_chat = (
                chats[0][0] if chats else new_chat()
            )

            st.session_state.messages = load_messages(
                st.session_state.current_chat
            )

            st.rerun()

    st.divider()
    st.caption("Built using Python and Streamlit")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask me anything..."):

    st.session_state.messages.append(
        {"role": "user", "content": prompt}
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        if not api_key:
            st.warning("Authorized Gemini API access is required.")
        else:
            try:
                client = genai.Client(api_key=api_key)

                history = [
                    types.Content(
                        role="model" if msg["role"] == "assistant" else "user",
                        parts=[types.Part(text=msg["content"])]
                    )
                    for msg in st.session_state.messages[-6:]
                ]

                with st.spinner("Thinking..."):
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=history,
                        config=types.GenerateContentConfig(
                            max_output_tokens=1024,
                            temperature=0.7
                        )
                    )

                    answer = response.text
                    st.markdown(answer)

                st.session_state.messages.append(
                    {"role": "assistant", "content": answer}
                )
            except Exception as e:
                st.error(f"Error type: {type(e).__name__}")
                st.error(f"Status code: {getattr(e, 'code', 'Unknown')}")
                st.error(f"API status: {getattr(e, 'status', 'Unknown')}")
                st.error(getattr(e, "message", "No details"))
save_history()