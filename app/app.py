"""Databricks App (Streamlit). The app's service principal is granted CAN_QUERY on the LLM endpoint and
SELECT on the index (resources/app.yml); the signed-in user's email arrives in X-Forwarded-Email."""
import os

import streamlit as st
from databricks_langchain import ChatDatabricks

from agent import build_agent, databricks_retriever

CATALOG = os.getenv("CATALOG", "policypilot")
SCHEMA = os.getenv("SCHEMA", "core")


@st.cache_resource
def get_agent():
    llm = ChatDatabricks(endpoint=os.getenv("LLM_ENDPOINT", "policypilot-llm"), temperature=0)
    retr = databricks_retriever(f"{CATALOG}.{SCHEMA}.policy_chunks_index", os.getenv("VS_ENDPOINT", "policypilot-vs"))
    return build_agent(llm, retr)


st.set_page_config(page_title="PolicyPilot", page_icon="🧭")
st.title("🧭 PolicyPilot")
user = st.context.headers.get("X-Forwarded-Email", "unknown")
st.caption(f"Signed in as {user}. Answers come only from governed policy documents.")

if "msgs" not in st.session_state:
    st.session_state.msgs = []
for m in st.session_state.msgs:
    st.chat_message(m["role"]).write(m["content"])

if q := st.chat_input("e.g. What is the waiting period for pre-existing diseases?"):
    st.session_state.msgs.append({"role": "user", "content": q})
    st.chat_message("user").write(q)
    with st.spinner("Searching policies…"):
        out = get_agent().invoke({"question": q})
    st.chat_message("assistant").write(out["answer"])
    with st.expander("Sources"):
        for c in out.get("chunks", []):
            st.markdown(f"**{c['source']}** ({c.get('policy_type')}) — {c['content'][:300]}…")
    st.session_state.msgs.append({"role": "assistant", "content": out["answer"]})
