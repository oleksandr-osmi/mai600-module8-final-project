# Northline Web Studio — Hosting and Maintenance Policy

> FICTIONAL CLASSROOM DOCUMENT. Tiers and targets are invented for coursework.

## Hosting Tiers

The Studio resells managed hosting in three fictional tiers. Starter suits brochure sites
with low traffic. Business suits lead-generation sites with integrations and staging.
Enterprise suits high-traffic or multi-site clients with compliance requirements. Hosting
is billed monthly, is separate from the care retainer, and is passed through at cost plus a
10% administration fee.

## Environments

Business and Enterprise tiers include production and staging environments. Starter includes
production only, so staging work for a Starter client is performed on a temporary Studio
environment and is billed from retainer hours. Code reaches production only through the
Studio's deployment pipeline; direct edits on production servers are prohibited except
during a declared P1 incident, and any emergency edit must be back-ported to the repository
within one business day.

## Backups and Retention

Business tier includes nightly full backups with 30-day retention. Enterprise includes
hourly database snapshots with 30-day retention plus a weekly off-site copy retained for 90
days. Starter includes weekly backups with 14-day retention. Restore requests are performed
within four business hours for Business and Enterprise and within two business days for
Starter. A restore triggered by client error is billable from retainer hours.

## Update Windows

Platform core, plugin, theme, and dependency updates run in a monthly patch window on the
second Tuesday of each month, outside business hours. Security patches rated critical by the
vendor are applied within 72 hours of release without waiting for the monthly window. Every
update run includes a pre-update backup and a post-update smoke test of key templates and
forms.

## Uptime Targets

Monthly uptime targets are 99.5% for Starter, 99.9% for Business, and 99.95% for
Enterprise, measured by the Studio's external monitoring service and excluding scheduled
maintenance announced at least 72 hours in advance. Uptime credits, when earned, are applied
to the following month's hosting invoice and are capped at one month of hosting fees.

## Monitoring and Incident Handling

Uptime, SSL expiry, and error-rate monitoring run for all hosted clients. When a P1 incident
is detected, the on-call engineer acknowledges it and sends the first client communication
within 30 minutes, then provides updates every 60 minutes until service is restored. A
written incident summary with cause, timeline, and prevention actions is delivered within
three business days of resolution.

## Security Practices

Access to hosting and client credentials is granted through the Studio's password vault
with role-based permissions and multifactor authentication. Credentials are never shared by
email or chat. Departing staff lose access within one business day. Client-requested
third-party access is granted per system with a documented expiry date.

## Client-Side Changes

Clients on any tier may edit content through the CMS. Installing plugins, editing template
files, or changing server configuration without Studio review voids maintenance coverage
for issues traced to that change, and remediation is billed at standard rates under the
Rate Card and Estimating Guide.

## Domain and Certificate Ownership

Domains remain registered in the client's name. The Studio may hold delegated DNS access
for operational purposes. SSL certificates are provisioned and renewed automatically by the
hosting platform, and expiry alerts route to both the Studio's on-call address and the
client's named technical contact.
