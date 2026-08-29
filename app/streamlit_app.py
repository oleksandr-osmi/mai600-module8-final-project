"""
Northline Web Studio — Scope Review Assistant (classroom prototype UI).

Run with:  streamlit run app/streamlit_app.py

The app wraps the same pipeline the evaluation uses — src/rag_pipeline.py — so what a
reviewer sees here is exactly what was measured, not a separate demo path.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from rag_pipeline import (  # noqa: E402
    GENERATION_MODEL,
    adaptive_top_k,
    backend_report,
    build_index,
    build_rag_prompt_v2,
    chunk_sections,
    detect_backends,
    detect_contradiction,
    embed_texts,
    extract_verdicts_v2,
    fit_tfidf,
    generate,
    load_sections,
    retrieve,
)

st.set_page_config(page_title="Scope Review Assistant", page_icon="📋", layout="wide")

VERDICT_STYLE = {
    "In scope": ("#0f5132", "#d1e7dd"),
    "Goodwill adjustment": ("#664d03", "#fff3cd"),
    "Change request": ("#842029", "#f8d7da"),
    "Informational": ("#055160", "#cff4fc"),
    "Not enough information": ("#41464b", "#e2e3e5"),
}


@st.cache_resource(show_spinner="Indexing the policy corpus…")
def load_index():
    sections = load_sections(PROJECT_ROOT / "data" / "agency_docs")
    chunks = chunk_sections(sections, chunk_size=120, overlap=30)
    if detect_backends()["embedding"] == "tfidf":
        fit_tfidf(chunks["chunk_text"].tolist())
    index = build_index(embed_texts(chunks["chunk_text"].tolist()))
    return sections, chunks, index


def field(answer: str, name: str) -> str:
    import re
    pattern = rf"\*\*{re.escape(name)}:?\*\*\s*(.*?)(?=\n\*\*|\Z)"
    match = re.search(pattern, answer, flags=re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else ""


st.title("📋 Scope Review Assistant")
st.caption("Northline Web Studio — is this client request in scope, or a change request?")

st.warning(
    "**This system is a classroom prototype.** It answers from a fictional policy corpus and "
    "can be wrong. Every card must be reviewed by a project manager before anything is sent "
    "to a client. It does not make scope decisions and must not be used for real commercial "
    "commitments."
)

with st.sidebar:
    st.subheader("Runtime")
    st.code(backend_report(), language="text")
    st.caption(f"Generation model: `{GENERATION_MODEL}`")
    sections, chunks, index = load_index()
    st.metric("Policy documents", sections.source_document.nunique())
    st.metric("Retrieval chunks", len(chunks))
    st.divider()
    st.subheader("Retrieval")
    manual_k = st.select_slider("Top-k", options=[2, 3, 4, 5], value=3,
                                help="Adaptive routing overrides this unless it is switched off.")
    use_adaptive = st.checkbox("Adaptive top-k for multi-part questions", value=True)

EXAMPLES = [
    "Two weeks before launch the client asks us to add a Spanish version of the whole site. Is that inside the project fee?",
    "Three weeks after launch a form breaks because the client's CRM vendor changed their API. Is the fix free under warranty?",
    "The client wants to add twelve more pages using page templates we already built.",
    "Do we accept cryptocurrency as payment, and is there a surcharge?",
]
choice = st.selectbox("Example requests", ["— type your own —", *EXAMPLES])
default = "" if choice.startswith("—") else choice
question = st.text_area("Client request", value=default, height=110,
                        placeholder="e.g. The client wants a third round of design feedback…")

if st.button("Review scope", type="primary", disabled=not question.strip()):
    k = adaptive_top_k(question) if use_adaptive else manual_k
    with st.spinner(f"Retrieving {k} passages and generating…"):
        retrieved = retrieve(question, index, chunks, top_k=k)
        result = generate(build_rag_prompt_v2(question, retrieved), retrieved_df=retrieved)

    verdicts = extract_verdicts_v2(result.text)
    left, right = st.columns([3, 2])

    with left:
        st.subheader("Scope Review Card")
        for verdict in verdicts:
            colour, background = VERDICT_STYLE.get(verdict, ("#41464b", "#e2e3e5"))
            st.markdown(
                f"<span style='background:{background};color:{colour};padding:6px 14px;"
                f"border-radius:14px;font-weight:600'>{verdict}</span>",
                unsafe_allow_html=True,
            )
        st.write("")
        for name in ["Request Parts", "Evidence Direction", "Supporting Policy Evidence",
                     "Handling Path", "Missing Information", "Source Citation"]:
            value = field(result.text, name)
            if value:
                st.markdown(f"**{name}**")
                st.write(value)

        if detect_contradiction(result.text):
            st.error("⚠️ Consistency check: this card claims coverage while quoting an "
                     "exclusion. Do not act on it without reading the sources.")

    with right:
        st.subheader("Retrieved sources")
        for position, (_, row) in enumerate(retrieved.iterrows(), start=1):
            with st.expander(f"[{position}] {row['source_document']} — {row['section']}  "
                             f"(similarity {row['similarity_score']:.2f})"):
                st.write(row["chunk_text"])
        st.divider()
        st.caption(
            f"{result.backend} · {result.model} · {result.seconds}s · "
            f"{result.tokens_per_second} tok/s · top-k {k}"
        )

    st.download_button(
        "Download this card",
        data=result.text,
        file_name="scope_review_card.md",
        mime="text/markdown",
    )

    with st.expander("Raw model output"):
        st.code(result.text, language="markdown")
