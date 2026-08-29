# Dataset Documentation

## What this dataset is

Nine self-created fictional policy documents for an invented web agency, **Northline Web
Studio**, plus the derived retrieval files and the evaluation question set. The corpus
imitates the *structure* of a small agency's operating documentation — the library a project
manager consults to decide whether a client request is in scope — without reproducing any
real agency's documents.

## Files

| File | Rows / items | What one row represents |
|---|---|---|
| `agency_docs/*.md` | 9 documents | One policy or process document |
| `sample_data.csv` | 73 | One document section (`##` heading + body) |
| `rag_chunks.csv` | 74 | One retrieval chunk with source metadata |
| `rag_evaluation_questions.csv` | 14 | One evaluation question with its expected source |

### `sample_data.csv`

| Field | Type | Meaning |
|---|---|---|
| `source_document` | string | Document the section came from; used as the citation label |
| `section` | string | The `##` heading, e.g. "Goodwill Threshold" |
| `text` | string | Section body, whitespace-normalized |
| `word_count` | int | Words in the section |
| `character_count` | int | Characters in the section |

### `rag_chunks.csv`

| Field | Type | Meaning |
|---|---|---|
| `chunk_id` | string | `document::section::n` — the citation key given to the model |
| `source_document` | string | Source document |
| `section` | string | Source heading |
| `chunk_text` | string | Chunk body (120-word window, 30-word overlap) |
| `word_count` | int | Words in the chunk |

### `rag_evaluation_questions.csv`

| Field | Type | Meaning |
|---|---|---|
| `question_id` | string | Q01–Q14 |
| `question` | string | The scope question as a PM would ask it |
| `expected_source` | string | Document containing the governing rule, or `NONE` |
| `answerable_from_corpus` | bool | `False` for the two deliberate probe questions |

## The documents

| Document | Sections | Words | Governs |
|---|---|---|---|
| `NW_Master_Services_Agreement_Extract` | 7 | 508 | Scope boundaries, deliverable definition, review rounds, IP, payment |
| `NW_Change_Request_Policy` | 7 | 499 | Change definition, goodwill threshold, CR process, approval authority |
| `NW_Hosting_and_Maintenance_Policy` | 9 | 494 | Hosting tiers, backups, update windows, uptime, incidents |
| `NW_Client_Communication_and_Escalation_Guide` | 9 | 475 | Channel of record, reporting, feedback rounds, escalation |
| `NW_Retainer_Support_SLA` | 7 | 473 | Retainer tiers, rollover, priority levels, response targets |
| `NW_QA_and_Accessibility_Standard` | 9 | 464 | WCAG 2.2 AA, browser matrix, performance budgets, launch checklist |
| `NW_Discovery_and_Brief_Checklist` | 9 | 463 | Brief requirements, discovery deliverables, content readiness |
| `NW_Rate_Card_and_Estimating_Guide` | 7 | 462 | Role rates, estimating rules, template pricing, rush, discounts |
| `NW_Handover_and_Warranty_Policy` | 9 | 445 | Warranty window, defect vs enhancement, handover package |
| **Total** | **73** | **4,283** | ≈5,600 tokens |

## Summary statistics

| Item | Result |
|---|---|
| Documents | 9 |
| Sections | 73 |
| Retrieval chunks | 74 (only one section exceeded the 120-word window) |
| Average words per document | 475.9 |
| Average words per section | 58.7 (min 31, max 125) |
| Duplicate section texts | 0 |
| Missing values | 0 |
| Evaluation questions | 14 (12 answerable, 2 unanswerable probes) |

## How the data was created

Written for this course from an outline of what a small agency's policy library contains.
Rules and numeric thresholds were chosen first so the corpus would be internally consistent —
for example, the two-hour goodwill threshold in the change request policy does not contradict
the retainer exclusions, and the 30-day warranty aligns with the retainer start date. The
documents were then drafted with AI assistance and read line by line for consistency (see
`ai_usage_disclosure.md`).

Evaluation questions were written from recurring agency scope disputes, then checked against
the corpus for answerability. Two questions (referral commissions, TV commercial production)
were written to be *unanswerable* on purpose, so the system's refusal behavior can be
measured rather than assumed.

## Preprocessing

1. Strip the fictional-data banner (`> ...` lines) and the H1 title.
2. Split each document on `##` headings — one section per heading.
3. Normalize whitespace; drop empty sections.
4. Chunk at 120 words with 30-word overlap (only the longest section split).
5. Attach `source_document` and `section` metadata to every chunk for citation.
6. Embed locally with `text-embedding-nomic-embed-text-v1.5` and L2-normalize, so FAISS
   inner-product search equals cosine similarity.

## Known limitations

- **Small corpus.** Nine documents; a real agency also has a signed SOW per client, which
  this dataset does not model. Client-specific overrides are the next layer to add.
- **Too consistent.** Written in one pass, so it lacks the contradictions, stale versions,
  and undated amendments a real policy library accumulates.
- **Overlapping coverage.** Several rules are restated in two documents (e.g. written
  approval appears in both the change request policy and the communication guide). This is
  realistic but depresses a strict source-match retrieval metric — the cause of the single
  measured miss at k=3.
- **No temporal dimension.** No effective dates or superseded versions, so the system cannot
  reason about which version of a rule applied when.
- **Single agency, single market.** No multi-currency, multi-region, or subcontractor terms.

## Safety and privacy

Entirely fictional and self-created. No real client, employee, contract, rate, credential, or
employer-sensitive information appears anywhere. Each source document keeps a fictional-data
banner at the top so files cannot be mistaken for real policy if shared. There are no
licensing restrictions on the corpus, and no private, confidential, patient, legal,
financial, proprietary, or protected data was used.

---

## Module 7 addition — the evaluation set

`data/test_cases.csv` holds the 17-case evaluation set with its answer key. Fourteen cases
carry over from the Module 6 proposal; three (T15–T17) were added for the Module 7 milestone to
probe the limitations Module 6 identified.

| Field | Meaning |
|---|---|
| `test_id` | T01–T17 |
| `input_type` | Scope question, policy lookup, support scenario, warranty question, pricing question, process question, unanswerable probe, multi-document scenario, compound request, multi-document pricing |
| `question` | The request as a project manager would ask it |
| `expected_sources` | Pipe-separated documents containing the governing rule; `NONE` if unanswerable |
| `expected_verdict` | Answer-key verdict, or `N/A (informational)` where no verdict applies |
| `answerable_from_corpus` | `False` for the two deliberate probes |
| `expected_answer_notes` | The facts a correct answer must contain — the key used to score groundedness and completeness |
| `origin` | `module6` or `module7_new` |

### The three new cases

| ID | Type | What it probes |
|---|---|---|
| T15 | Multi-document scenario | A Starter-tier client breaks their own site and wants a same-day restore. Requires the hosting policy (backup retention, restore windows, client-error billing) *and* the retainer SLA together |
| T16 | Compound request | A warranty defect and a new feature in one message. A fully correct answer gives the two halves different verdicts |
| T17 | Multi-document pricing | A rush quote for two new templates. Requires the rate card, the change request policy, and the MSA's definition of a template as the unit of scope |

Two cases (T13, T14) are **deliberately unanswerable** — referral commissions and TV
commercial production appear nowhere in the corpus. They measure refusal behaviour rather than
assuming it.

### Answer-key limitation

The answer key is written by the project author from the same corpus the system retrieves
from, so it inherits any ambiguity in the fictional documents. Where two documents state the
same rule, `expected_sources` lists both — a deliberate change from Module 6, which listed one
document and therefore scored a retrieval miss when the system returned a different document
containing the same rule.
