# Data Description

*Draft final-article section — MAI 600 Module 6. Full dataset documentation:
`data/data_description.md`.*

## Source and safety

The project uses a corpus of **nine self-created fictional policy documents** for an invented
web agency, "Northline Web Studio". The corpus imitates the structure of a small agency's
operating documentation — the library a project manager consults when deciding whether a
client request is in scope — without reproducing any real agency's material. Every rate,
threshold, tier, and target is fabricated for classroom use.

The data is safe because it is fictional and self-created: no real client, employee,
contract, credential, or employer-sensitive information appears anywhere, and each document
file keeps a fictional-data banner at the top so it cannot be mistaken for real policy if the
repository is shared. No private, confidential, patient, legal, financial, proprietary, or
protected data was used.

## What one unit represents

One row in `data/sample_data.csv` is **one document section** — a `##` heading and its body,
which in this corpus almost always contains one complete, self-sufficient rule. That is why
the section, rather than a fixed-size window, is the natural retrieval unit: citation
accuracy depends on the retrieved passage containing the whole rule rather than half of it.

Fields are `source_document` (the citation label), `section` (the heading),`text` (normalized
body), and the length features `word_count` and `character_count`. The derived file
`data/rag_chunks.csv` adds `chunk_id` in the form `document::section::n`, which is the
citation key the model is instructed to reference.

## Composition

The corpus covers the nine areas that generate recurring scope disputes: the master services
agreement extract (scope boundaries, deliverable definition, review rounds), the change
request policy (change definition, goodwill threshold, approval authority), the retainer and
support SLA (tiers, rollover, priority response targets), the rate card and estimating guide,
the discovery and brief checklist, the QA and accessibility standard (WCAG 2.2 AA, browser
matrix, performance budgets), the hosting and maintenance policy, the handover and warranty
policy, and the client communication and escalation guide.

| Item | Result |
|---|---|
| Documents | 9 |
| Document sections | 73 |
| Retrieval chunks | 74 |
| Total words | 4,283 (≈5,600 tokens) |
| Average words per document | 475.9 |
| Average words per section | 58.7 (min 31, max 125) |
| Duplicates / missing values | 0 / 0 |
| Evaluation questions | 14 (12 answerable, 2 unanswerable probes) |

Only one section exceeded the 120-word chunking window, so chunks and sections are nearly
one-to-one — a deliberate outcome of choosing section-level retrieval for a corpus of short,
rule-shaped passages.

## Evaluation set

Fourteen questions were written from recurring agency scope disputes, each labelled with the
document containing the governing rule. Two of them — referral partner commissions and
television commercial production — are **not answerable from the corpus at all**. They exist
to measure whether the system refuses instead of inventing policy, which turns a hoped-for
property into a metric.

## Preprocessing

Strip the fictional-data banner and title, split on `##` headings, normalize whitespace,
chunk at 120 words with 30-word overlap, attach source metadata to every chunk for citation,
then embed locally and L2-normalize the vectors so that inner-product search in FAISS is
equivalent to cosine similarity.

## Known limitations

The corpus is small and does not model per-client statements of work, which in practice
override house policy — the most important missing layer. Because it was written in one pass
it is more internally consistent than a real policy library, which accumulates contradictions
and stale versions. Several rules are restated across two documents, which is realistic but
depresses a strict source-match retrieval metric and caused the single measured miss at k=3.
There is no temporal dimension: no effective dates, no superseded versions, so the system
cannot reason about which version of a rule applied when.
