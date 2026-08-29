# Background

*Draft final-article section — MAI 600 Module 6.*

## The decision being supported

Agency scope review is a document-grounded classification task with an evidence requirement.
Given a client request, the answer is one of a small set of verdicts — in scope, goodwill
adjustment, change request, not enough information — and the verdict is only useful if the
governing clause comes with it. The rules are not complex; they are distributed. The clause
that decides a question often sits in a document the project manager did not expect, and it
changes whenever the agency revises a rate card or restructures its SLA tiers.

## Why retrieval rather than prompting or fine-tuning

Four approaches were considered against that task shape.

**Prompting alone** requires either pasting the whole policy library into every request or
relying on the model's general knowledge of how agencies work. The first is feasible at the
current corpus size (~5,600 tokens) but does not survive the addition of per-client
statements of work, and it re-sends everything on every question. The second failed under
measurement: see below.

**Fine-tuning** teaches a model a repeated format or task pattern. It is the right tool when
output shape is the problem. Here it is not — the base model followed the six-field output
contract on 100% of answers in both conditions, from the prompt alone. Fine-tuning also
cannot supply facts that change when a policy is revised; a fine-tuned model would need
retraining on every rate change.

**RAG** matches the task directly. The answer depends on documents, the documents change, and
the output must carry evidence. Updating a policy means re-indexing, which takes seconds.

**Local serving** is a deployment property layered on top of that choice, driven by the
sensitivity of the material in production use — contracts, rates, margins, client names — and
by cost, since a tool consulted dozens of times a day should not meter per query.

The selected approach is therefore **SLM + RAG**: a 3-billion-parameter model and an
embedding model served locally through LM Studio, with a FAISS index over the policy corpus.

## What the measurement showed

The prototype was evaluated on 14 questions written from recurring agency scope disputes: 12
answerable from the corpus, and 2 deliberately unanswerable probes. The baseline held every
variable constant except retrieval — same model, same six-field prompt, same temperature.

Retrieval located the document containing the governing rule in 91.7% of answerable questions
at k=3 and 100% at k=5. The single miss is instructive: asked whether work can start on a
verbal approval, the system retrieved the change request policy instead of the communication
guide. Both state the written-approval rule, so the answer was correct while the strict
source-match metric recorded a failure — evidence that a metric can be harsher than the task
when a corpus restates rules across documents.

The difference in grounding was larger than the difference in retrieval. Without retrieval,
the local model produced a fabricated policy identifier and invented policy URLs, and
answered both unanswerable probes with confident verdicts and citations to sources that do
not exist. With retrieval, the same model cited retrieved chunks on all 14 answers and
returned "not enough information" on both probes. Answers were also 45% shorter and faster
(2.8 s versus 4.2 s mean), because the model stopped padding with invented detail once real
context was present.

One weakness survived retrieval and matters for the final project: retrieving the right
document does not guarantee the model applies the right rule from it. On the question about
adding a second language version late in a project, the verdict was correct but the
justification cited an unrelated content-readiness threshold. Automatic checks cannot catch
this — it is exactly what human groundedness and citation-accuracy scoring is for, and it is
the strongest candidate reason to revisit fine-tuning in a later phase.

## Position relative to prior work

The architecture is the standard retrieve-then-generate pattern established by Lewis et al.
(2020) with dense retrieval in the manner of Karpukhin et al. (2020). Nothing about the
components is novel. What is specific here is the application and the evaluation design: a
professional-services scope decision, a fixed structured output with mandatory citations, a
deliberate unanswerable-question probe set to measure refusal rather than assume it, and a
single-variable baseline that isolates the contribution of retrieval from the contribution of
the model.
