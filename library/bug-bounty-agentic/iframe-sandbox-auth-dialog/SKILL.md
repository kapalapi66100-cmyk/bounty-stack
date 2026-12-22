---
name: iframe-sandbox-auth-dialog
description: 'Iframe sandbox auth-dialog trick: a Basic Auth dialog from a 401 WWW-Authenticate header is browser UI, not a page popup, so sandbox allow-popups does not govern it; allow-scripts plus an iframe pointed at a 401 endpoint raises a modal credential prompt inside embedded third-party content. Use when auditing embeds, widgets, previews, and UGC iframes.'
---

# IFRAME SANDBOX AUTH DIALOG

Source: https://phor3nsic.github.io/2026/01/21/trick-iframe-sandbox.html
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Audit sandbox tokens granted to embedded content; note what operators assume is blocked.
2. Test whether embedded content can trigger browser dialogs (auth, print) despite missing allow-popups.
3. Proof ceiling: your page plus your 401 endpoint; stop at a screenshot of the dialog. Never collect anyone's credentials.

## Fix direction
Serve embeds from a separate origin, strip WWW-Authenticate on embeddable endpoints, and document dialog behavior for embedders.
