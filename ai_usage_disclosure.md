# AI Usage Disclosure

MAI 600: Natural Language Processing — Capstone
Oleksandr Osmichenko · Atlantis University · Instructor: Ivan Suarez

Local RAG Assistant for Web Agency Scope and Change-Request Review

## AI Tools Used

- **ChatGPT:** not used for this submission.
- **Claude:** used via Claude Code (below).
- **Gemini:** not used. (`google/gemma-4-12b` is an open-weight model run locally through LM
  Studio, not the hosted Gemini service.)
- **GitHub Copilot:** not used.
- **Claude Code (Claude Opus):** drafting the fictional policy corpus, writing the retrieval
  pipeline, the evaluation module, the LLM-judge scoring, the experiment driver, the Streamlit
  app, the notebook, the diagrams, and drafting this documentation and the article.
- **Hugging Face:** model card review for the embedding and small-model options.
- **Ollama:** not used directly; supported as a fallback code path for environments without
  LM Studio.
- **LM Studio:** the local runtime for all three models in this project.
- **Other:** `ministral-3-3b` (the system under test), `text-embedding-nomic-embed-text-v1.5`
  (retrieval embeddings), `google/gemma-4-12b` (**used as part of the evaluation**, scoring
  groundedness and completeness — this is an AI tool inside the measurement, not only an
  authoring aid, and its output is labelled as automated scoring throughout).

## How I Used AI

1. **Synthetic data.** The nine fictional agency documents were AI-drafted from my own outline
   of what an agency policy library contains. I specified the structure, the rules and the
   numeric thresholds so the corpus would be internally consistent and answerable.
2. **Code.** The pipeline, evaluation module, judge, driver, app and notebook were AI-written
   against my design decisions: section-level chunking, a single-variable baseline, a fixed
   output contract, a judge drawn from a different model family, and deterministic metrics
   wherever a metric did not require reading comprehension.
3. **Evaluation.** A local model scores two of the eight measures. This is disclosed as a
   methodological choice, with its failure modes reported rather than hidden.
4. **Writing.** Drafting the README, the article and these disclosures, then editing for
   accuracy against the generated result files.

## Prompts Used

Working prompts (the system's own prompts are in `prompts/`, saved verbatim):

- "Create a baseline condition that changes only the retrieval variable: same model, same
  prompt structure, same temperature, no retrieved context."
- "Write test cases that probe the limitations the prototype identified: questions whose
  governing rules span more than one document, and a compound request needing two verdicts."
- "Decide the direction of the evidence before you state a verdict, and make the verdict agree
  with it." (the fix for the Module 7 contradiction; now a rule in the improved prompt)
- "Reserve a score of 1 for genuinely fabricated citations; a missing marker on a claim is a 3
  or a 4." (a rubric correction after the first judge run collapsed the scale)
- "Grade this Scope Review Card against the answer key and the retrieved context." (the judge
  rubric — full text in `src/judge.py`)

## What I Verified Myself

- **The data is fictional and safe.** All nine documents read in full. No real client,
  employee, contract, credential or employer information appears anywhere.
- **Every metric in the README and the article** was re-read from the generated CSVs rather
  than copied from model output. Timings and token counts come from the LM Studio API response.
- **The failures were found by reading outputs, not scores.** The Module 7 verdict/evidence
  contradiction, the refusal regression, the contradiction detector's false positives, and the
  over-strict T14 answer key were all identified by reading cards against the corpus by hand.
- **A statistical claim was corrected during review.** A draft of the README said "41% of
  baseline answers cite sources that do not exist", conflating citation *coverage* with the
  share of answers carrying fabricated markers. The correct figure, recomputed from
  `generated_outputs.csv`, is 73% (19 of 26).
- **The Streamlit app was run and exercised**, not just written: the screenshot in `images/`
  shows the live system answering the case the prototype got wrong.

## Failures or Limitations

Where AI gave weak, incorrect, or unsupported help:

- **The judge's first rubric was broken.** It awarded 1 whenever any claim lacked a citation
  marker, so every valid case scored exactly 1 — zero variance. Rewritten; the original scores
  are preserved in the Module 7 results for comparison. Rewriting a rubric after seeing results
  carries a real overfitting risk, which is why the citation metric was ultimately replaced with
  a deterministic check that needs no model at all.
- **The judge degenerates.** It occasionally collapses into repetition loops
  (`"account_s_title; account_s_title; ..."`) and emits a meaningless low score. A detector now
  catches this and retries; unresolved cases are recorded as missing rather than zero.
- **The judge missed a real error.** In the Module 7 evaluation it scored a wrong-reasoning
  answer as correct because the verdict matched — the clearest argument against relying on
  automated scoring alone.
- **A fix I designed caused a regression.** The improved prompt's first version broke refusal on
  unanswerable questions by treating silence in the corpus as evidence of exclusion. Three
  revisions improved it without fully resolving it. Both earlier runs are kept in `results/`.
- **Prompt iteration risks overfitting.** Each revision was driven by observed failures on the
  evaluation set. Two held-out probes were added after the fix as a partial mitigation; a larger
  held-out split is needed before the refusal behaviour can be claimed to generalise.
- **AI-suggested framing was rejected where it overclaimed.** Language presenting the 95%
  retrieval hit rate as an improvement over Module 6 was replaced with the accurate explanation
  that the metric definition changed. Language describing the Module 8 changes as an unqualified
  improvement was replaced with the measured trade-off.

## Academic Integrity Statement

I confirm that AI was used as a learning and support tool, not as a replacement for my own work.
The problem selection, system design, evaluation protocol, answer key, data safety review, and
the interpretation of results are my own, and every reported metric was checked against the
generated result files before inclusion.
