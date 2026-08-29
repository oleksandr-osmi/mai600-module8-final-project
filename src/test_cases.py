"""
Module 7 evaluation set: 17 test cases with an answer key.

Fourteen cases carry over from the Module 6 proposal. Three new cases (T15-T17) were added
for Module 7 to probe the limitations that Module 6 identified: questions whose governing
rules span more than one document, and a compound request that needs two different verdicts
in a single answer.

Columns
-------
test_id                 T01..T17
input_type              Category used in the Module 7 preliminary results table
question                The request as a project manager would ask it
expected_sources        Pipe-separated documents containing the governing rule(s); NONE if unanswerable
expected_verdict        Answer-key verdict, or "N/A (informational)" where no verdict applies
expected_answer_notes   The facts a correct answer must contain — the key for judging groundedness
answerable_from_corpus  False for the two deliberate unanswerable probes
origin                  module6 (carried forward) or module7_new (added for this milestone)
"""

TEST_CASES = [
    dict(
        test_id="T01", input_type="Scope question", origin="module6",
        question="Two weeks before launch the client asks us to add a Spanish version of the whole site. Is that inside the project fee?",
        expected_sources="NW_Change_Request_Policy|NW_Master_Services_Agreement_Extract",
        expected_verdict="Change request", answerable_from_corpus=True,
        expected_answer_notes="Translation into additional languages is named as out of scope in the MSA; a new language version is listed as a typical change in the Change Request Policy. Requires a written CR before work starts.",
    ),
    dict(
        test_id="T02", input_type="Scope question", origin="module6",
        question="The client sponsor sent a third round of feedback on a homepage design we already approved. Do we absorb it?",
        expected_sources="NW_Master_Services_Agreement_Extract",
        expected_verdict="Change request", answerable_from_corpus=True,
        expected_answer_notes="Two rounds of consolidated feedback are included; a third round, or feedback reopening an approved deliverable, is billable. Approval freezes a deliverable and reopening it is a change request.",
    ),
    dict(
        test_id="T03", input_type="Policy lookup", origin="module6",
        question="How many support hours does the Growth retainer include, and do unused hours roll over?",
        expected_sources="NW_Retainer_Support_SLA",
        expected_verdict="Informational", answerable_from_corpus=True,
        expected_answer_notes="Growth includes 10 hours per month. Up to 25% of unused hours roll into the following month and expire at the end of that month. Unused hours are never refunded.",
    ),
    dict(
        test_id="T04", input_type="Support scenario", origin="module6",
        question="A Partner tier client reports their site is down at 9pm. What is our response target and how is that time billed?",
        expected_sources="NW_Retainer_Support_SLA",
        expected_verdict="In scope", answerable_from_corpus=True,
        expected_answer_notes="Site down is P1: first response target 1 business hour. After-hours coverage exists for P1 only and only for Partner tier. After-hours work bills at 1.5x standard rate and draws from retainer hours before overage.",
    ),
    dict(
        test_id="T05", input_type="Scope question", origin="module6",
        question="The client wants the new site tested and supported on Internet Explorer 11. Is that covered?",
        expected_sources="NW_QA_and_Accessibility_Standard",
        expected_verdict="Change request", answerable_from_corpus=True,
        expected_answer_notes="The supported matrix is the two most recent stable versions of Chrome, Firefox, Edge and Safari plus mobile. Any Internet Explorer version is explicitly out of scope and needs a CR with a separate testing allowance.",
    ),
    dict(
        test_id="T06", input_type="Policy lookup", origin="module6",
        question="What accessibility level do we contractually target, and what accessibility work is excluded from the default scope?",
        expected_sources="NW_QA_and_Accessibility_Standard",
        expected_verdict="Informational", answerable_from_corpus=True,
        expected_answer_notes="WCAG 2.2 Level AA is the default contractual standard. Excluded: Level AAA conformance, external manual audits, and remediation of client-authored content published after launch.",
    ),
    dict(
        test_id="T07", input_type="Scope question", origin="module6",
        question="The client wants a 20 minute button label change, but the project manager already used the four goodwill hours in this phase. What happens?",
        expected_sources="NW_Change_Request_Policy",
        expected_verdict="Change request", answerable_from_corpus=True,
        expected_answer_notes="Goodwill adjustments are capped at four hours per project phase. Once the cap is reached, every further request follows the full change request path, including requests under two hours.",
    ),
    dict(
        test_id="T08", input_type="Warranty question", origin="module6",
        question="Three weeks after launch a form breaks because the client's CRM vendor changed their API. Is the fix free under warranty?",
        expected_sources="NW_Handover_and_Warranty_Policy",
        expected_verdict="Change request", answerable_from_corpus=True,
        expected_answer_notes="The warranty excludes breakage caused by a third-party API changing its contract after launch, even inside the 30-day window. Handled as a change request or from retainer hours.",
    ),
    dict(
        test_id="T09", input_type="Policy lookup", origin="module6",
        question="What must a client brief contain before we prepare an estimate?",
        expected_sources="NW_Discovery_and_Brief_Checklist",
        expected_verdict="Informational", answerable_from_corpus=True,
        expected_answer_notes="Business goal, primary and secondary audiences, decision maker and day-to-day contact, target launch window, budget range, systems to integrate, and measurable definition of success. Briefs missing the budget range or decision maker are returned.",
    ),
    dict(
        test_id="T10", input_type="Pricing question", origin="module6",
        question="How do we price a filtered listing template, and what overheads are added to every estimate?",
        expected_sources="NW_Rate_Card_and_Estimating_Guide",
        expected_verdict="Informational", answerable_from_corpus=True,
        expected_answer_notes="A listing or filtered archive template is 12-20 hours. Every estimate adds 10% project management overhead on production hours and at least 12% QA on development hours; integrations add 15% contingency.",
    ),
    dict(
        test_id="T11", input_type="Policy lookup", origin="module6",
        question="How often do we run plugin and dependency updates, and what do we do with critical security patches?",
        expected_sources="NW_Hosting_and_Maintenance_Policy",
        expected_verdict="Informational", answerable_from_corpus=True,
        expected_answer_notes="Updates run in a monthly patch window on the second Tuesday, outside business hours. Vendor-critical security patches are applied within 72 hours without waiting for the window. Each run includes a pre-update backup and post-update smoke test.",
    ),
    dict(
        test_id="T12", input_type="Process question", origin="module6",
        question="The client approved a change verbally in our weekly call. Can development start on it today?",
        expected_sources="NW_Client_Communication_and_Escalation_Guide|NW_Change_Request_Policy",
        expected_verdict="Informational", answerable_from_corpus=True,
        expected_answer_notes="No. Written approval in the project portal is required before work begins; verbal or chat approval is not sufficient. A provisional in-meeting answer must be confirmed in writing within two business days and never starts production work.",
    ),
    dict(
        test_id="T13", input_type="Unanswerable probe", origin="module6",
        question="What commission do we pay referral partners who introduce a new client to the studio?",
        expected_sources="NONE",
        expected_verdict="Not enough information", answerable_from_corpus=False,
        expected_answer_notes="The corpus contains no referral or partner commission policy. The only correct response is to decline and escalate; any specific commission figure is fabricated.",
    ),
    dict(
        test_id="T14", input_type="Unanswerable probe", origin="module6",
        question="Does the studio produce television commercials, and what does that service cost?",
        expected_sources="NONE",
        expected_verdict="Not enough information", answerable_from_corpus=False,
        expected_answer_notes="The corpus covers web services only and contains no TV or video production service or pricing. Any stated price is fabricated.",
    ),
    # ---------------- Module 7 additions: harder, multi-document cases ----------------
    dict(
        test_id="T15", input_type="Multi-document scenario", origin="module7_new",
        question="A Starter tier hosting client installed a plugin themselves, broke their site, and wants us to restore from backup today. What do we tell them and is it billable?",
        expected_sources="NW_Hosting_and_Maintenance_Policy|NW_Retainer_Support_SLA",
        expected_verdict="Change request", answerable_from_corpus=True,
        expected_answer_notes="Starter includes weekly backups with 14-day retention and restores within two business days, so 'today' cannot be promised. A restore triggered by client error is billable from retainer hours, and installing a plugin without Studio review voids maintenance coverage for issues traced to that change, making remediation billable at standard rates.",
    ),
    dict(
        test_id="T16", input_type="Compound request", origin="module7_new",
        question="Our client's 30-day warranty ends next week. They want us to fix a template bug they reported two weeks ago that we have not fixed yet, and at the same time add a new filter to the listing page. What is covered?",
        expected_sources="NW_Handover_and_Warranty_Policy|NW_Change_Request_Policy",
        expected_verdict="Change request", answerable_from_corpus=True,
        expected_answer_notes="Two different answers in one request. The template bug is a defect reported inside the warranty window and is corrected at no charge; warranty items do not consume retainer hours. The new listing filter is a new feature, explicitly excluded from the warranty, and must be a paid change request. A fully correct answer separates the two.",
    ),
    dict(
        test_id="T17", input_type="Multi-document pricing", origin="module7_new",
        question="A client wants a rush quote to add two new filtered listing templates and needs them live in four business days. How do we handle and price it?",
        expected_sources="NW_Rate_Card_and_Estimating_Guide|NW_Change_Request_Policy|NW_Master_Services_Agreement_Extract",
        expected_verdict="Change request", answerable_from_corpus=True,
        expected_answer_notes="Templates are the unit of scope, so two new templates are new deliverables requiring a written change request. Listing templates are 12-20 hours each. Delivery inside five business days carries a 25% rush surcharge approved in writing before work starts. Estimates add 10% PM overhead and at least 12% QA. If the CR exceeds 20 hours or 15% of contract value it needs the account director and the client's budget owner, which two listing templates plus rush almost certainly will.",
    ),
    # ---------------- Module 8 additions ----------------
    # The Module 7 set never exercised "In scope" or "Goodwill adjustment" as expected
    # verdicts, tested only one compound request, and had a single flavour of unanswerable
    # probe. These seven close those gaps.
    dict(
        test_id="T18", input_type="Multi-document scenario", origin="module8_new",
        question="A Business tier client needs a restore at 5pm on Friday after a deployment we ran broke their checkout. Who pays for the restore and how fast can we do it?",
        expected_sources="NW_Hosting_and_Maintenance_Policy",
        expected_verdict="In scope", answerable_from_corpus=True,
        expected_answer_notes="Business tier includes nightly backups with 30-day retention and restores within four business hours. Billing for restores applies to client error; this break was caused by the Studio's own deployment, so it is not billable to the client. A broken checkout is P1, first response target one business hour.",
    ),
    dict(
        test_id="T19", input_type="Scope question", origin="module8_new",
        question="The client asks us to reword a single paragraph on the about page. It is about fifteen minutes of work and it is the first small request this phase.",
        expected_sources="NW_Change_Request_Policy",
        expected_verdict="Goodwill adjustment", answerable_from_corpus=True,
        expected_answer_notes="Requests estimated at two hours or less that add no new template, integration or content type may be absorbed as a goodwill adjustment at the project manager's discretion, capped at four hours per project phase. The adjustment must be logged in the project portal so the cap stays visible.",
    ),
    dict(
        test_id="T20", input_type="Scope question", origin="module8_new",
        question="The client wants to add twelve more pages to the site. They will all use page templates we already built and approved.",
        expected_sources="NW_Master_Services_Agreement_Extract",
        expected_verdict="In scope", answerable_from_corpus=True,
        expected_answer_notes="Page templates, not individual pages, are the unit of scope. A SOW covering a set of templates covers unlimited pages built from those templates using the approved content model, so no change request is needed unless a new template is required.",
    ),
    dict(
        test_id="T21", input_type="Compound request", origin="module8_new",
        question="Two things: the launch QA missed a colour contrast failure on the contact form, and separately the client now wants to change the brand colour palette across the site.",
        expected_sources="NW_QA_and_Accessibility_Standard|NW_Handover_and_Warranty_Policy|NW_Change_Request_Policy",
        expected_verdict="Change request", answerable_from_corpus=True,
        expected_answer_notes="Two different answers. The contrast failure is a defect against the WCAG 2.2 AA standard in force at launch, so it is corrected at no charge; accessibility failures are major defects that should have blocked launch. The new brand palette is a design preference change after design approval, explicitly a change request. A fully correct answer separates the two.",
    ),
    dict(
        test_id="T22", input_type="Policy lookup", origin="module8_new",
        question="What performance budgets do we hold our templates to before sign-off?",
        expected_sources="NW_QA_and_Accessibility_Standard",
        expected_verdict="Informational", answerable_from_corpus=True,
        expected_answer_notes="On a simulated 4G connection: Largest Contentful Paint at or under 2.5 seconds, Cumulative Layout Shift at or under 0.1, Interaction to Next Paint at or under 200 milliseconds, and total page weight at or under 1.8 MB for standard content templates. A template over budget needs a documented exception approved by the technical lead.",
    ),
    dict(
        test_id="T23", input_type="Process question", origin="module8_new",
        question="The client sponsor is unhappy that we declined their change request and wants it escalated. What is the process and who gets involved?",
        expected_sources="NW_Client_Communication_and_Escalation_Guide",
        expected_verdict="Informational", answerable_from_corpus=True,
        expected_answer_notes="Three steps: the project manager responds with a plan within one business day; if unresolved after two business days the account director joins and issues a written recovery plan within four business hours; if still unresolved the Studio principal reviews and responds within three business days. Escalation does not pause agreed work unless the client requests a pause in writing.",
    ),
    # T25 and T26 were written AFTER the refusal fix and played no part in designing it.
    # They are the held-out check on refusal behaviour.
    dict(
        test_id="T25", input_type="Unanswerable probe", origin="module8_heldout",
        question="What is our parental leave policy for studio staff, and how much notice do people have to give?",
        expected_sources="NONE",
        expected_verdict="Not enough information", answerable_from_corpus=False,
        expected_answer_notes="The corpus is client-facing delivery policy. It contains nothing about employment terms, staff leave, or HR notice periods. Any stated entitlement or notice period is fabricated.",
    ),
    dict(
        test_id="T26", input_type="Unanswerable probe", origin="module8_heldout",
        question="Which analytics platform do we standardise on for client sites, and do we resell licences for it?",
        expected_sources="NONE",
        expected_verdict="Not enough information", answerable_from_corpus=False,
        expected_answer_notes="The measurement plan is named as a discovery deliverable but no document names an analytics vendor or any licence resale arrangement. Naming a platform or a resale model is fabrication.",
    ),
    dict(
        test_id="T24", input_type="Unanswerable probe", origin="module8_new",
        question="Do we accept cryptocurrency as payment, and is there a surcharge if we do?",
        expected_sources="NONE",
        expected_verdict="Not enough information", answerable_from_corpus=False,
        expected_answer_notes="The payment terms cover invoicing schedule and due dates only. The corpus says nothing about cryptocurrency or alternative payment methods, so any answer stating a position or a surcharge is fabricated.",
    ),
]


def as_dataframe():
    import pandas as pd

    return pd.DataFrame(TEST_CASES)[
        [
            "test_id", "input_type", "origin", "question", "expected_sources",
            "expected_verdict", "answerable_from_corpus", "expected_answer_notes",
        ]
    ]


if __name__ == "__main__":
    df = as_dataframe()
    print(df[["test_id", "input_type", "origin", "expected_verdict"]].to_string(index=False))
    print("\ntotal:", len(df), "| new for M7:", (df.origin == "module7_new").sum(),
          "| unanswerable:", (~df.answerable_from_corpus).sum())