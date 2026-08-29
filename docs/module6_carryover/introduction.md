# Introduction

*Draft final-article section — MAI 600 Module 6.*

Web agencies sell fixed-scope work against a signed statement of work and then support it
under a monthly retainer. That commercial model rests on one boundary: what is included, and
what is extra. The boundary is written down — in a master services agreement, a change
request policy, a retainer SLA, a rate card, a QA standard, a warranty policy — but it is
needed at the worst possible moment, when a client asks a project manager mid-call whether a
new language version, a third round of feedback, or a "quick" pre-launch tweak is covered.

The cost of getting this wrong is quiet and continuous. Say yes too easily and the agency
absorbs unbilled production hours; say no when the contract actually covers the request and
the relationship takes damage. Two project managers at the same agency routinely give
different answers to the same question, which clients notice. The knowledge that resolves
these questions consistently tends to live in the heads of two or three senior people rather
than in a process, so it does not scale as the agency grows and it walks out of the door when
those people leave.

This project proposes a **locally served small language model with retrieval-augmented
generation** over an agency's own policy library. A project manager asks a question in plain
language; the system retrieves the governing sections and returns a **Scope Review Card**: a
verdict (in scope, goodwill adjustment, change request, or not enough information), the
supporting policy evidence with citations, the handling path, and what information is still
missing. The project manager reviews the card and owns the answer that reaches the client.

Two design decisions define the system. The first is that every claim must carry a citation
to a retrieved policy section — the evidence is the product, because a scope decision has to
be defensible to a client. The second is that inference runs entirely on local hardware. The
production version of this system would read contracts, rates, and margins; sending that
material to a hosted API is a difficult conversation with a principal and, under some client
contracts, not permitted at all.

Both decisions are supported by measurement rather than assertion. A working prototype was
built on a fictional nine-document agency corpus and evaluated against a baseline that
changes exactly one variable: the same local model, the same output contract, without
retrieval. Prompted without retrieval, the model invented a policy number and fabricated
policy URLs, and answered confidently on two questions the corpus cannot answer. With
retrieval, it cited real sections on every answer and refused both. Retrieval hit rate was
91.7% at k=3 and 100% at k=5, and answers were produced in 2.8 seconds on average on a
laptop.

The system does not decide scope. It produces a fast, cited, consistent first opinion that a
human approves — which is the realistic and testable version of the problem worth solving.
