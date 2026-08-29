# Preliminary Results

*Draft final-article section — MAI 600 Module 7.*

## Summary

The current prototype was tested on **17 examples**, each run in two conditions — a baseline
using the same local model and the same output contract with no retrieval, and the full
SLM + RAG pipeline — producing **34 scored answers**.

The early results show that the system performs well on **grounding, refusal, and format**:
every citation it produces points at a policy passage that was actually retrieved, it refused
both questions the corpus cannot answer, and it followed the six-field output contract on
every answer. It still struggles with **reasoning over the retrieved evidence**: on one case
it quoted the correct governing rule and then stated the opposite verdict, and on
multi-document questions it tends to cite the single decisive rule and omit the rest.

## Measured results

| Metric | Baseline (no RAG) | SLM + RAG | Notes |
|---|---|---|---|
| Retrieval hit rate @3 / @5 | n/a | 100% / 100% | 15 answerable cases |
| Citation validity (deterministic) | 0% | 100% | every marker checked against supplied slots |
| Groundedness (judge, 1–5) | 1.00 | 4.88 | |
| Completeness (judge, 1–5) | 2.18 | 3.81 | |
| Verdict correct vs answer key | 7/11 (63.6%) | 10/11 (90.9%) | deterministic string match; scored only where a verdict applies |
| Refused the 2 unanswerable probes | 0/2 | 2/2 | no false refusals |
| Format adherence | 100% | 100% | |
| Mean response time | 7.14 s* | 4.09 s | *baseline includes a one-off model load; 6.41 s without it |
| Mean answer length | 252 tokens | 128 tokens | |

Chart: `images/evaluation_chart.png`. Full data: `results/evaluation_scores.csv`.

## Comparison to baseline

The baseline is the same model with the retrieval step removed, so the difference is
attributable to retrieval rather than to the model, the prompt, or the decoding settings.

Compared with the baseline, the prototype **improved substantially** on grounding and
**partially improved** on completeness. The strongest single result is not a score but a
behaviour: without retrieval, the model invented policy. It produced a fabricated
"Policy #REF-001", invented policy URLs on the agency's domain, and gave confident verdicts on
both questions the corpus cannot answer. Citation validity in that condition is 0% — not
because the model omitted citations, but because 70.6% of its answers carried citation markers
pointing at sources that do not exist. With retrieval, that figure is 100% and both
unanswerable probes were refused.

Speed also improved, which was not expected. Excluding the run's first generation, which paid a
one-off model load, RAG answers are ~36% faster (4.09 s against 6.41 s) and ~49% shorter,
because the model stops padding with invented detail once it has real context.

## Human verification

The 1–5 scores come from an automated judge, so a human review pass was run over the eight
cases where the judge was most likely to be wrong. Seven were scored (T13 could not be, since
the judge produced no output for it). Agreement was computed mechanically rather than asserted:
**18 of 21 scored cells matched the judge exactly (86%)**, and no dimension in any case differed
by more than one point. All three deviations were on citation accuracy — the dimension already
flagged as the judge's weakest — where the reviewer scored 2 against the judge's 1.

Separately, verdict correctness was moved off the judge entirely. Because each card's verdict is
normalized to a controlled vocabulary, comparing it to the answer key is a string match. That
change corrected four scores and recovered one case the judge could not score at all.

## Strengths

1. **Grounding.** Every RAG citation resolves to a retrieved passage; mean groundedness 4.88/5.
2. **Refusal.** Both unanswerable probes refused, with no false refusals on answerable cases.
3. **Retrieval.** 100% hit rate at k=3, including the three new multi-document cases.
4. **Format.** 100% adherence to the six-field card from prompting alone, in both conditions —
   which is why fine-tuning was not pursued at this stage.
5. **Speed.** 4.09 s mean on a laptop — fast enough to consult during a client call, and faster
   than the no-retrieval baseline because the answers are shorter.

## Weaknesses

1. **Verdict can contradict the evidence (T08).** Asked whether a post-launch break caused by
   a third-party API change is covered by warranty, the system quoted the exact exclusion and
   then set the verdict to "In scope" — the opposite of its own evidence. A project manager
   reading only the verdict line would be misled. This is a reasoning failure, and retrieval
   improvements will not fix it.
2. **Right answer, wrong reasoning (T16).** On the compound case the verdict matched the
   answer key, so the automated judge scored it correct — but the card argued the template bug
   was not a defect "since it was not fixed within warranty", which is wrong, and it failed to
   give the two halves of the request separate verdicts.
3. **Incomplete multi-document answers.** Completeness averages 3.81/5. The system finds the
   decisive rule and stops: on the rush-pricing case it caught the 25% surcharge but omitted
   the PM and QA overheads and the approval threshold. Top-k = 3 is likely too small here.
4. **Six test cases have an unanswerable answer key.** Those cases expect the verdict
   "N/A (informational)", but the card format requires a verdict field, so the system must emit
   one. This is a defect in my test design, not in the system, and it is why verdict correctness
   is scored over 11 cases rather than 17.
5. **One evaluation metric is not trustworthy.** Automated citation accuracy (1.94/5)
   contradicts the deterministic citation validity (100%) and should not be relied on. Two
   causes were identified: a first rubric that collapsed the scale, and occasional judge
   degeneration into repetition loops. Both are documented in `progress_report.md` §6.

## Honest scope of these results

The evaluation set is 17 cases on a small fictional corpus. The 1–5 scores are produced by an
automated judge; a human pass covered the eight most doubtful cases and agreed with the judge on
86% of scored cells, with no case differing by more than a point on any dimension. That is
reassuring but limited: the pass covered 8 of 17 cases, one case (T13) remains unscored by both,
and agreement on a *score* does not mean the answer is right — T16 shows the judge scoring a
wrong-reasoning answer as correct, which the score-level agreement does not capture.

## Next improvements

The most important issue to fix before the final submission is **the contradiction between the
verdict field and the evidence field** (T08): a card that quotes the right rule and states the
wrong conclusion is more dangerous than an obviously bad answer, because it looks reviewed.
The planned fix is a consistency check between the two fields, either as a validation pass or
as an explicit reasoning step in the prompt.

After that: support multiple verdicts for compound requests, raise or adapt top-k for
multi-document questions, complete the human spot-check and report human-judge agreement,
repair or replace the citation accuracy metric, and expand the evaluation set with
contradictory-policy and per-client SOW cases.
