---
name: canonicalization-selector-injection
description: 'One value, two interpretations: a server/API canonicalizes an identifier (slug) to a genuine record while the browser reuses the raw value inside a jQuery/CSS selector, so injected quote/combinators walk the selector to a privileged control the page clicks itself (trusted UI auto-click, nonce/capability supplied by victim page). Plus pre-activation reachability: installed-but-inactive code (theme/plugin) loaded by preview paths registers handlers before activation. Own-instance proof with plain-value negative control.'
---

# CANONICALIZATION DIFFERENTIAL — SELECTOR INJECTION + PRE-ACTIVATION CODE

Source: https://pwn.ai/blog/click2shell (Click2Shell, WordPress core;
paraphrased).

## Pattern
- Route value goes to a catalog/API that canonicalizes it (slug rules strip
  punctuation) and returns the genuine record.
- Browser keeps the original string and interpolates it into a selector
  (`$('div[data-slug="' + slug + '"]')`), then triggers click on the match.
- Injected quote closes the attribute selector; child combinators walk to
  action controls (Install); a CSS comment neutralizes the appended tail.
  The trusted admin page supplies nonce + capability — attacker needs none.
- Second half: installed != dormant. Preview/customizer paths load inactive
  package code, which registers AJAX handlers; audit those handlers for
  missing nonce/capability checks (pre-activation reachability).

## Checklist
1. Find values consumed twice: server lookup + client selector/DOM query.
   Compare canonical form vs raw form character by character.
2. Own instance: crafted value vs plain value control (preview only, no
   install) — the delta is the finding.
3. Inventory code reachable before activation/enablement: preview loaders,
   draft renderers, staged imports. Check each registered handler's auth.
4. Proof ceiling: your own instance, harmless catalog package, marker
   handler. Never force-install on a site you do not own.

Cross-reference: **check-then-reparse**, **header-smuggling-differential**
(same differential family), **hunt-wordpress**.
