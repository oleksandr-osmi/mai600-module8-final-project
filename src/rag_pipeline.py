"""
Northline Web Studio — Scope Review Assistant (Module 7 prototype pipeline).

Carried forward from the Module 6 proposal and extended for Module 7 with a portable
backend layer so that every stage runs in Colab, on an AU lab machine, or on a laptop.

    load_sections -> chunk_sections -> embed_texts -> build_index -> retrieve
    -> build_rag_prompt / build_baseline_prompt -> generate

Backend resolution (checked once, at first use):

    embeddings  LM Studio local server  ->  sentence-transformers  ->  TF-IDF (sklearn)
    generation  LM Studio local server  ->  Ollama local server    ->  extractive template

The extractive template is NOT a language model. It is a deterministic fallback that
assembles a Scope Review Card from the top retrieved chunk so the notebook still produces
output and metrics in an environment with no local model runtime. Any result produced by
it is labelled `extractive_fallback` in the benchmark files.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import requests

LMSTUDIO_BASE_URL = "http://localhost:1234/v1"
OLLAMA_BASE_URL = "http://localhost:11434"
EMBEDDING_MODEL = "text-embedding-nomic-embed-text-v1.5"
GENERATION_MODEL = "ministral-3-3b"
OLLAMA_FALLBACK_MODEL = "qwen2.5:1.5b"
SENTENCE_TRANSFORMER_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

REQUIRED_CARD_FIELDS = [
    "Client Request",
    "Scope Verdict",
    "Supporting Policy Evidence",
    "Handling Path",
    "Missing Information",
    "Source Citation",
]

VALID_VERDICTS = ["In scope", "Goodwill adjustment", "Change request", "Not enough information"]

SYSTEM_RULES = (
    "You are the scope review assistant for Northline Web Studio, a web agency. "
    "You help project managers decide whether a client request is covered by the signed "
    "scope, should be absorbed as a goodwill adjustment, or must become a paid change "
    "request. You never invent policy."
)


# ---------------------------------------------------------------------------
# 0. Backend detection
# ---------------------------------------------------------------------------

_BACKENDS: dict[str, str] = {}


def _server_alive(url: str, timeout: float = 2.0) -> bool:
    try:
        return requests.get(url, timeout=timeout).status_code == 200
    except Exception:
        return False


def detect_backends(force: bool = False) -> dict[str, str]:
    """Resolve which embedding and generation backends are available in this environment."""
    if _BACKENDS and not force:
        return _BACKENDS

    lmstudio = _server_alive(f"{LMSTUDIO_BASE_URL}/models")
    ollama = _server_alive(f"{OLLAMA_BASE_URL}/api/version")

    if lmstudio:
        embedding = "lmstudio"
    else:
        try:
            import sentence_transformers  # noqa: F401
            embedding = "sentence_transformers"
        except ImportError:
            embedding = "tfidf"

    if lmstudio:
        generation = "lmstudio"
    elif ollama:
        generation = "ollama"
    else:
        generation = "extractive_fallback"

    _BACKENDS.clear()
    _BACKENDS.update({"embedding": embedding, "generation": generation})
    return _BACKENDS


def backend_report() -> str:
    backends = detect_backends()
    labels = {
        "lmstudio": f"LM Studio local server ({LMSTUDIO_BASE_URL})",
        "ollama": f"Ollama local server ({OLLAMA_BASE_URL})",
        "sentence_transformers": f"sentence-transformers ({SENTENCE_TRANSFORMER_MODEL})",
        "tfidf": "TF-IDF (scikit-learn, no neural embeddings)",
        "extractive_fallback": "extractive template (deterministic, NOT a language model)",
    }
    return (
        f"embeddings : {labels[backends['embedding']]}\n"
        f"generation : {labels[backends['generation']]}"
    )


# ---------------------------------------------------------------------------
# 1. Document loading and sectioning
# ---------------------------------------------------------------------------

def load_sections(docs_dir: Path) -> pd.DataFrame:
    """Split each fictional agency document into its `## ` sections."""
    rows = []
    for path in sorted(Path(docs_dir).glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        body = re.sub(r"^> .*$", "", raw, flags=re.MULTILINE)
        parts = re.split(r"^## ", body, flags=re.MULTILINE)[1:]
        for part in parts:
            heading, _, text = part.partition("\n")
            text = " ".join(text.split())
            if not text:
                continue
            rows.append({"source_document": path.stem, "section": heading.strip(), "text": text})
    df = pd.DataFrame(rows)
    df["word_count"] = df["text"].str.split().str.len()
    df["character_count"] = df["text"].str.len()
    return df


# ---------------------------------------------------------------------------
# 2. Chunking
# ---------------------------------------------------------------------------

def chunk_text_by_words(text: str, chunk_size: int = 120, overlap: int = 30) -> list[str]:
    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than overlap")
    words = text.split()
    chunks, start = [], 0
    while start < len(words):
        end = start + chunk_size
        chunks.append(" ".join(words[start:end]))
        if end >= len(words):
            break
        start = end - overlap
    return chunks


def chunk_sections(sections_df: pd.DataFrame, chunk_size: int = 120, overlap: int = 30) -> pd.DataFrame:
    rows = []
    for _, row in sections_df.iterrows():
        for number, chunk in enumerate(chunk_text_by_words(row["text"], chunk_size, overlap), start=1):
            rows.append({
                "chunk_id": f"{row['source_document']}::{row['section']}::{number}",
                "source_document": row["source_document"],
                "section": row["section"],
                "chunk_text": chunk,
                "word_count": len(chunk.split()),
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 3. Embeddings (three backends) + index
# ---------------------------------------------------------------------------

_st_model = None
_tfidf_vectorizer = None


def _normalize(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix / np.clip(norms, 1e-12, None)


def _embed_lmstudio(texts: list[str], model: str, batch_size: int = 32) -> np.ndarray:
    vectors = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        response = requests.post(
            f"{LMSTUDIO_BASE_URL}/embeddings",
            json={"model": model, "input": batch},
            timeout=180,
        )
        response.raise_for_status()
        payload = sorted(response.json()["data"], key=lambda item: item["index"])
        vectors.extend(item["embedding"] for item in payload)
    return np.asarray(vectors, dtype="float32")


def _embed_sentence_transformers(texts: list[str]) -> np.ndarray:
    global _st_model
    from sentence_transformers import SentenceTransformer

    if _st_model is None:
        _st_model = SentenceTransformer(SENTENCE_TRANSFORMER_MODEL)
    return _st_model.encode(texts, convert_to_numpy=True).astype("float32")


def fit_tfidf(corpus: list[str]) -> None:
    """TF-IDF needs the corpus before it can embed a query, so it is fitted explicitly."""
    global _tfidf_vectorizer
    from sklearn.feature_extraction.text import TfidfVectorizer

    _tfidf_vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    _tfidf_vectorizer.fit(corpus)


def _embed_tfidf(texts: list[str]) -> np.ndarray:
    if _tfidf_vectorizer is None:
        raise RuntimeError("call fit_tfidf(corpus) before embedding with the TF-IDF backend")
    return _tfidf_vectorizer.transform(texts).toarray().astype("float32")


def embed_texts(texts: list[str], model: str = EMBEDDING_MODEL, batch_size: int = 32) -> np.ndarray:
    """Embed with whichever backend this environment supports; always L2-normalized."""
    backend = detect_backends()["embedding"]
    if backend == "lmstudio":
        matrix = _embed_lmstudio(texts, model, batch_size)
    elif backend == "sentence_transformers":
        matrix = _embed_sentence_transformers(texts)
    else:
        matrix = _embed_tfidf(texts)
    return _normalize(matrix)


def build_index(embeddings: np.ndarray):
    """FAISS inner-product index; vectors are normalized, so this is cosine similarity."""
    import faiss

    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)
    return index


def retrieve(question: str, index, chunks_df: pd.DataFrame, top_k: int = 3) -> pd.DataFrame:
    query = embed_texts([question])
    scores, indices = index.search(query, top_k)
    rows = []
    for rank, position in enumerate(indices[0], start=1):
        row = chunks_df.iloc[int(position)].to_dict()
        row["rank"] = rank
        row["similarity_score"] = round(float(scores[0][rank - 1]), 4)
        rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 4. Prompts
# ---------------------------------------------------------------------------

CARD_INSTRUCTIONS = """Answer with exactly this markdown structure and nothing else:

**Client Request:** <one sentence restating the request>
**Scope Verdict:** <In scope | Goodwill adjustment | Change request | Not enough information>
**Supporting Policy Evidence:** <the rule that decides it, with a citation marker>
**Handling Path:** <what the project manager should do next>
**Missing Information:** <what you would still need, or "None">
**Source Citation:** <the citation markers used, e.g. [1], [2]>"""


def build_rag_prompt(question: str, retrieved_df: pd.DataFrame) -> str:
    blocks = []
    for position, (_, row) in enumerate(retrieved_df.iterrows(), start=1):
        blocks.append(f"[{position}] {row['source_document']} — {row['section']}\n{row['chunk_text']}")
    context = "\n\n".join(blocks)
    return f"""Use only the retrieved policy context below to review the client request.

Rules:
1. Use only the retrieved context. Do not rely on general knowledge about agencies.
2. If the context does not decide the question, set the verdict to "Not enough information".
3. Cite every factual claim with a marker such as [1], [2], or [3].
4. Be concise and professional.

Retrieved policy context:
{context}

Client request:
{question}

{CARD_INSTRUCTIONS}
"""


def build_baseline_prompt(question: str) -> str:
    """Baseline: same task, same model, no retrieval — the comparison condition."""
    return f"""Review this client request against Northline Web Studio's policies.

Client request:
{question}

{CARD_INSTRUCTIONS}
"""


# ---------------------------------------------------------------------------
# 5. Generation (three backends)
# ---------------------------------------------------------------------------

@dataclass
class Generation:
    text: str
    seconds: float
    completion_tokens: int
    backend: str
    model: str

    @property
    def tokens_per_second(self) -> float:
        return round(self.completion_tokens / self.seconds, 2) if self.seconds else 0.0


def _extractive_card(prompt: str, retrieved_df: pd.DataFrame | None) -> str:
    """Deterministic fallback. Assembles a card from the top chunk. Not a language model."""
    question = prompt.split("Client request:")[-1].split("Answer with exactly")[0].strip()
    if retrieved_df is None or retrieved_df.empty:
        return (
            f"**Client Request:** {question}\n"
            "**Scope Verdict:** Not enough information\n"
            "**Supporting Policy Evidence:** No retrieval context was available in this environment.\n"
            "**Handling Path:** Re-run with a retrieval backend available.\n"
            "**Missing Information:** Retrieved policy context.\n"
            "**Source Citation:** None"
        )
    top = retrieved_df.iloc[0]
    evidence = " ".join(top["chunk_text"].split()[:45])
    return (
        f"**Client Request:** {question}\n"
        "**Scope Verdict:** Not enough information\n"
        f"**Supporting Policy Evidence:** {evidence}... [1]\n"
        f"**Handling Path:** Review {top['source_document']} — {top['section']} and decide manually.\n"
        "**Missing Information:** A language model runtime; this is an extractive fallback answer.\n"
        "**Source Citation:** [1]"
    )


def generate(
    prompt: str,
    model: str = GENERATION_MODEL,
    temperature: float = 0.2,
    max_tokens: int = 500,
    retrieved_df: pd.DataFrame | None = None,
) -> Generation:
    """Generate with whichever backend is available. `retrieved_df` is only used by the fallback."""
    backend = detect_backends()["generation"]
    started = time.time()

    if backend == "lmstudio":
        response = requests.post(
            f"{LMSTUDIO_BASE_URL}/chat/completions",
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": SYSTEM_RULES},
                    {"role": "user", "content": prompt},
                ],
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=600,
        )
        elapsed = time.time() - started
        response.raise_for_status()
        payload = response.json()
        return Generation(
            text=payload["choices"][0]["message"]["content"].strip(),
            seconds=round(elapsed, 2),
            completion_tokens=int(payload.get("usage", {}).get("completion_tokens", 0)),
            backend=backend,
            model=model,
        )

    if backend == "ollama":
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": OLLAMA_FALLBACK_MODEL,
                "prompt": f"{SYSTEM_RULES}\n\n{prompt}",
                "stream": False,
                "options": {"temperature": temperature},
            },
            timeout=600,
        )
        elapsed = time.time() - started
        response.raise_for_status()
        payload = response.json()
        return Generation(
            text=payload.get("response", "").strip(),
            seconds=round(elapsed, 2),
            completion_tokens=int(payload.get("eval_count", 0)),
            backend=backend,
            model=OLLAMA_FALLBACK_MODEL,
        )

    text = _extractive_card(prompt, retrieved_df)
    return Generation(
        text=text,
        seconds=round(time.time() - started, 4),
        completion_tokens=len(text.split()),
        backend=backend,
        model="none",
    )


# ---------------------------------------------------------------------------
# 6. Automatic scoring helpers
# ---------------------------------------------------------------------------

def format_adherence(answer: str) -> float:
    """Share of the six required card fields present in the answer."""
    present = sum(1 for field in REQUIRED_CARD_FIELDS if field.lower() in answer.lower())
    return round(present / len(REQUIRED_CARD_FIELDS), 3)


def has_citation(answer: str) -> bool:
    return bool(re.search(r"\[\d+\]", answer))


def says_not_enough_information(answer: str) -> bool:
    lowered = answer.lower()
    return "not enough information" in lowered or "do not contain enough" in lowered


def extract_verdict(answer: str) -> str:
    """Pull the Scope Verdict field out of a card, normalized to one of VALID_VERDICTS."""
    match = re.search(r"\*\*Scope Verdict:?\*\*\s*(.+)", answer, flags=re.IGNORECASE)
    if not match:
        return "unparsed"
    raw = match.group(1).strip().strip("*").strip()
    for verdict in VALID_VERDICTS:
        if verdict.lower() in raw.lower():
            return verdict
    return raw[:60]


def cited_markers(answer: str) -> list[int]:
    return sorted({int(m) for m in re.findall(r"\[(\d+)\]", answer)})


def citation_validity(answer: str, n_context_slots: int) -> float | None:
    """Share of [n] markers that point at a context slot that was actually supplied.

    Fully deterministic, no model involved. With no retrieval (n_context_slots = 0) every
    marker is by definition invalid, because there was no source to cite. Returns None when
    the answer contains no markers at all.
    """
    markers = cited_markers(answer)
    if not markers:
        return None
    valid = [m for m in markers if 1 <= m <= n_context_slots]
    return round(len(valid) / len(markers), 3)


# ===========================================================================
# MODULE 8 IMPROVEMENTS
#
# Four defects measured in the Module 7 prototype are addressed here. The
# Module 7 code paths above are left untouched so both versions can be run
# over the same test set and compared directly.
#
#   M7 defect                                   M8 fix
#   -----------------------------------------   ------------------------------
#   T08: verdict contradicted its own evidence  explicit Evidence Direction step
#   compound requests got one verdict (T16)     per-part verdicts
#   6 answer keys expected "N/A (informational)" "Informational" added to the
#     while the card contract forced a verdict    controlled vocabulary
#   completeness 3.81/5 on multi-doc questions  adaptive top-k
# ===========================================================================

VALID_VERDICTS_V2 = [
    "In scope",
    "Goodwill adjustment",
    "Change request",
    "Informational",
    "Not enough information",
]

REQUIRED_CARD_FIELDS_V2 = [
    "Client Request",
    "Request Parts",
    "Evidence Direction",
    "Scope Verdict",
    "Supporting Policy Evidence",
    "Handling Path",
    "Missing Information",
    "Source Citation",
]

# Cues used by the deterministic contradiction check. Heuristic by design: it
# flags cards for inspection, it does not score them.
EXCLUSION_CUES = [
    "exclude", "excluded", "excludes", "out of scope", "not covered",
    "does not cover", "not included", "billable", "requires a change request",
    "voids", "is not covered", "separate", "surcharge",
]
INCLUSION_CUES = [
    "is included", "are included", "at no charge", "no charge", "covered by",
    "within scope", "absorbed", "included in the project fee", "free of charge",
]

CARD_INSTRUCTIONS_V2 = """Answer with exactly this markdown structure and nothing else:

**Client Request:** <one sentence restating the request>
**Request Parts:** <"Single request", or list each separable part as "1) ... 2) ..." when the
message contains more than one thing to decide>
**Evidence Direction:** <for each rule you rely on, state whether it COVERS the request or
EXCLUDES it, e.g. "[1] EXCLUDES — third-party API changes are outside the warranty">
**Scope Verdict:** <one of: In scope | Goodwill adjustment | Change request | Informational |
Not enough information. If the request has parts that resolve differently, give one verdict
per part as "1) Change request 2) In scope">
**Supporting Policy Evidence:** <the rule that decides it, with a citation marker>
**Handling Path:** <what the project manager should do next>
**Missing Information:** <what you would still need, or "None">
**Source Citation:** <the citation markers used, e.g. [1], [2]>"""

VERDICT_GUIDANCE_V2 = """Choosing the verdict — work through these in order.

STEP 1 — Is the request even addressed by the retrieved context?
Look for a rule that speaks to the SUBJECT of this request.

  HARD GATE: if you would write "None" in the Supporting Policy Evidence field, the verdict
  is "Not enough information". Stop there. This applies no matter how the question is
  phrased — including questions that merely ask what a policy says.

Silence in the policy library is never evidence that something is excluded, billable, or a
change request. An exclusion means a retrieved rule explicitly places the request outside
coverage; it does not mean the topic is absent from the context. Never write that something
is "excluded from scope unless explicitly added" on the basis of silence.

STEP 2 — Does the exclusion actually apply to these facts?
A rule only applies if its conditions are met. A rule about work caused by client error does
not apply when the Studio caused the problem. Check the facts before applying a rule.

STEP 3 — Choose from the vocabulary:
- "Informational" — the client asked what a policy says rather than asking for work, AND a
  retrieved rule actually answers it. Answer the question; do not force a scope decision onto
  it. If no retrieved rule answers the question, the verdict is "Not enough information", not
  "Informational".
- "In scope" — the signed scope or the retainer already covers this work.
- "Goodwill adjustment" — the work is NOT already covered, but it is small enough to absorb
  under the goodwill threshold and the cap is not yet used. Prefer this over "In scope" when
  the work is extra but the studio is choosing to absorb it.
- "Change request" — the work is additional, explicitly excluded, or billable, so it needs a
  written CR.
- "Not enough information" — reached at Step 1.

Your Scope Verdict must follow your Evidence Direction. If a retrieved rule explicitly EXCLUDES
this request from coverage, the verdict cannot be "In scope"."""


def build_rag_prompt_v2(question: str, retrieved_df: pd.DataFrame) -> str:
    """Module 8 retrieval prompt: evidence direction first, then the verdict."""
    blocks = []
    for position, (_, row) in enumerate(retrieved_df.iterrows(), start=1):
        blocks.append(f"[{position}] {row['source_document']} — {row['section']}\n{row['chunk_text']}")
    context = "\n\n".join(blocks)
    return f"""Use only the retrieved policy context below to review the client request.

Rules:
1. Use only the retrieved context. Do not rely on general knowledge about agencies.
2. Decide the direction of the evidence BEFORE you state a verdict, and make the verdict
   agree with it.
3. If the context does not decide the question, set the verdict to "Not enough information".
4. Cite every factual claim with a marker such as [1], [2], or [3].
5. If the request contains more than one thing to decide, give a verdict for each part.
6. Be concise and professional.

{VERDICT_GUIDANCE_V2}

Retrieved policy context:
{context}

Client request:
{question}

{CARD_INSTRUCTIONS_V2}
"""


def adaptive_top_k(question: str, base_k: int = 3, max_k: int = 5) -> int:
    """Retrieve more context for questions that plainly span several rules.

    Module 7 measured completeness at 3.81/5, with the misses concentrated in
    multi-document questions where three chunks could not hold every governing rule.
    """
    lowered = question.lower()
    multi_part_cues = [
        " and at the same time", " and also", " as well as", " plus ",
        "both ", " two ", " and add ", " and wants ", "what is covered",
        "how do we handle and price",
    ]
    if any(cue in lowered for cue in multi_part_cues):
        return max_k
    if len(question.split()) > 38:
        return max_k
    return base_k


def extract_verdicts_v2(answer: str) -> list[str]:
    """Return every verdict a card states — more than one for a compound request."""
    match = re.search(r"\*\*Scope Verdict:?\*\*\s*(.+)", answer, flags=re.IGNORECASE)
    if not match:
        return ["unparsed"]
    raw = match.group(1).strip().strip("*").strip()
    found = []
    for part in re.split(r"\s*\d\)\s*|\s*\|\s*|\s*;\s*", raw):
        for verdict in VALID_VERDICTS_V2:
            if verdict.lower() in part.lower() and verdict not in found:
                found.append(verdict)
    return found or [raw[:60]]


def primary_verdict_v2(answer: str) -> str:
    """The verdict a project manager acts on: the most restrictive one stated.

    For a compound request the billable part governs what has to happen next.
    """
    order = ["Not enough information", "Change request", "Goodwill adjustment",
             "In scope", "Informational"]
    verdicts = extract_verdicts_v2(answer)
    for candidate in order:
        if candidate in verdicts:
            return candidate
    return verdicts[0]


def _field(answer: str, field: str) -> str:
    pattern = rf"\*\*{re.escape(field)}:?\*\*\s*(.*?)(?=\n\*\*|\Z)"
    match = re.search(pattern, answer, flags=re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else ""


def detect_contradiction(answer: str) -> bool:
    """Heuristic: does the card state exclusion language and then claim coverage?

    This is the T08 failure mode — the card quoted "the warranty excludes breakage caused by
    a third-party API changing its contract" and then returned "In scope". The check flags
    cards for inspection; every flag is reviewed by hand rather than scored automatically.
    """
    verdicts = extract_verdicts_v2(answer)
    evidence = " ".join([
        _field(answer, "Supporting Policy Evidence"),
        _field(answer, "Evidence Direction"),
    ]).lower()
    if not evidence:
        return False

    says_excluded = any(cue in evidence for cue in EXCLUSION_CUES) or "excludes" in evidence
    says_included = any(cue in evidence for cue in INCLUSION_CUES)

    if says_excluded and not says_included and verdicts == ["In scope"]:
        return True
    if says_included and not says_excluded and verdicts == ["Change request"]:
        return True
    return False


def format_adherence_v2(answer: str) -> float:
    present = sum(1 for field in REQUIRED_CARD_FIELDS_V2 if field.lower() in answer.lower())
    return round(present / len(REQUIRED_CARD_FIELDS_V2), 3)
