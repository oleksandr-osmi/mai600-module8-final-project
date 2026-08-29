# Prompt v2.0 — the refusal regression (kept as evidence)

This directory holds the first Module 8 run, before the verdict guidance was corrected. It is
kept deliberately: the regression is part of the project's evidence, not something to hide.

**What went wrong.** Prompt v2.0 fixed the Module 7 verdict/evidence contradiction (T08) but
broke refusal. All three unanswerable probes — T13 (referral commissions), T14 (TV
commercials), T24 (cryptocurrency payments) — returned "Change request" instead of "Not enough
information". Module 7 answered all three correctly.

**Why.** The v2.0 guidance said "if the evidence EXCLUDES the request from coverage, the
verdict cannot be In scope". The model applied that to *silence*: a topic absent from the
corpus was treated as excluded, and therefore as billable work needing a change request.
Absence of a rule was being read as evidence of exclusion.

**Measured effect (24 cases).**

| Metric | Module 7 | Prompt v2.0 |
|---|---|---|
| Verdict correct | 14/24 | 14/24 (different cases wrong) |
| Unanswerable probes refused | 3/3 | 0/3 |
| Groundedness | 4.63 | 4.38 |
| Citation coverage | 0.667 | 0.905 |
| Mean response time | 4.20 s | 6.39 s |

Prompt v2.1 adds an explicit precedence rule placing "Not enough information" ahead of every
scope verdict, and distinguishes an explicit exclusion from an absent rule.
