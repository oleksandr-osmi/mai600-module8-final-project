# Northline Web Studio — QA, Accessibility, and Launch Standard

> FICTIONAL CLASSROOM DOCUMENT. Targets are invented for coursework but follow common industry practice.

## Accessibility Conformance Target

Every site the Studio builds targets WCAG 2.2 Level AA as the default contractual standard.
Level AAA conformance, manual audits by an external auditor, and accessibility remediation
of client-authored content published after launch are not included in the default scope and
are quoted separately as a change request.

## Accessibility Checks Performed

QA runs automated checks on every template plus manual checks for keyboard-only navigation,
visible focus order, form label and error association, heading hierarchy, color contrast of
4.5:1 for body text and 3:1 for large text and interface components, alternative text on
meaningful images, and reduced-motion behavior for animated components. Findings are logged
as defects and must be cleared before launch approval.

## Browser and Device Matrix

The supported matrix is the two most recent stable versions of Chrome, Firefox, Edge, and
Safari on desktop, plus Safari on iOS and Chrome on Android on the two most recent major OS
versions. Requests to support older browsers, including any Internet Explorer version, are
out of scope and require a change request with a separate testing allowance.

## Responsive Breakpoints

Templates are designed and tested at four breakpoints: 360 px, 768 px, 1024 px, and 1440 px.
Layouts must remain usable between breakpoints without horizontal scrolling at 320 px
minimum width.

## Performance Budgets

Template-level performance budgets on a simulated 4G connection are: Largest Contentful
Paint at or under 2.5 seconds, Cumulative Layout Shift at or under 0.1, Interaction to Next
Paint at or under 200 milliseconds, and total page weight at or under 1.8 MB for standard
content templates. Templates exceeding a budget cannot be signed off without a documented
exception approved by the technical lead.

## Defect Severity Definitions

Defects are classified as blocker, major, minor, or cosmetic. A blocker prevents a primary
user task or breaks a purchase or lead path. A major defect breaks a secondary feature or
an accessibility requirement. A minor defect affects appearance or convenience without
blocking a task. Cosmetic defects are visual inconsistencies scheduled for the post-launch
backlog. Launch requires zero open blockers and zero open major defects.

## Test Data and Privacy in QA

QA uses synthetic test records only. Production customer data is never copied into staging
environments. Form submissions in staging are routed to an internal test inbox, and payment
testing uses vendor sandbox credentials rather than live keys.

## Launch Checklist

Before launch, QA confirms: redirects mapped from the legacy URL list, analytics and
consent banner firing correctly, sitemap and robots directives correct for production,
staging environments blocked from indexing, SSL valid, backup taken immediately before
cutover, form destinations verified, 404 and error pages present, and a rollback plan
documented with a named owner.

## Post-Launch Verification

Within 24 hours of launch, the team re-runs the accessibility automated pass, verifies
analytics data flow, checks uptime monitoring is active, and confirms search engine
indexing directives. Findings from this pass are treated as warranty items rather than
change requests when they trace back to the approved specification.
