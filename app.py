"""Streamlit GraphRAG explorer: ask an investigative question, see the generated Cypher,
the traversed subgraph, and an LLM answer grounded in it.
"""
from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from graph.neo4j_client import Neo4jClient
from rag.llm import ClaudeLLM
from rag.pipeline import run_query
from viz.graph_renderer import render

st.set_page_config(page_title="corpgraph-rag", page_icon=":material/hub:", layout="centered")
# the theme's teal is bright, so its button needs dark text
st.html("<style>[data-testid=stBaseButton-primary] { color: #07090C; }</style>")
st.title("Who is connected to whom?")
st.markdown(
    "Ask about companies, directors, auditors and SEBI orders. The answer comes with the Cypher query "
    "that was run and the part of the graph it was read from."
)

PRESETS = [
    "Show SEBI repeat offenders",
    "Find common directors between two companies",
    "Which auditors have most penalized clients",
]


@st.cache_resource
def _client():
    return Neo4jClient()


@st.cache_resource
def _llm():
    return ClaudeLLM()


if "question" not in st.session_state:
    st.session_state.question = ""

cols = st.columns(len(PRESETS))
for col, preset in zip(cols, PRESETS):
    if col.button(preset, width="stretch"):
        st.session_state.question = preset

question = st.text_input("Your question", value=st.session_state.question, placeholder="Which directors sit on the boards of two penalised companies?")

if st.button("Run query", type="primary") and question:
    with st.spinner("Writing Cypher, walking the graph, writing the answer..."):
        result = run_query(question, client=_client(), llm=_llm())

    if result.error:
        st.error(result.error)
    else:
        with st.expander(":material/code: Generated Cypher", expanded=False):
            st.code(result.cypher, language="cypher")

        st.subheader("Answer")
        st.write(result.answer.answer)

        if result.answer.key_findings:
            st.subheader("Key findings")
            for f in result.answer.key_findings:
                st.markdown(f"- {f}")

        if result.answer.evidence:
            st.subheader("Evidence in the graph")
            for e in result.answer.evidence:
                st.markdown(f"- {e}")

        if result.graph_rows:
            st.subheader("Subgraph")
            path = render(result.graph_rows, out_path="_streamlit_graph.html")
            with open(path, encoding="utf-8") as f:
                components.html(f.read(), height=620, scrolling=True)

        if result.answer.follow_ups:
            st.subheader("Ask next")
            for i, fu in enumerate(result.answer.follow_ups):
                if st.button(fu, key=f"followup_{i}"):
                    st.session_state.question = fu
                    st.rerun()
