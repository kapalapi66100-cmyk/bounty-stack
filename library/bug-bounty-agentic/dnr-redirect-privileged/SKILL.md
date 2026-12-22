---
name: dnr-redirect-privileged
description: 'DeclarativeNetRequest weaken+redirect — browser extension/agent rules that strip security headers or redirect scripts into privileged contexts, plus overly broad externally_connectable letting any site message the extension. Covers extension manifest audit, DNR rule scope, message sender validation, own-profile proof.'
---

# DNR WEAKEN + REDIRECT TO PRIVILEGED CONTEXT

Source: https://forever.security/blog/bragjack-attack-hijacks-every-browser-agent/
Paraphrased method below.

## Core idea

Browser agents/extensions ship declarativeNetRequest rules to make pages
work (strip CSP/X-Frame-Options, redirect requests) and
`externally_connectable` so web pages can message them. If DNR rules are
broad and any site can message the extension, a malicious page can get
its script redirected into, or executed alongside, a privileged context
the agent controls — hijacking the agent's session/tools.

## Checklist

1. **Manifest audit**: `externally_connectable.matches` scope (any site?
   `<all_urls>`?), `host_permissions`, DNR rulesets shipped, content
   script matches and world (isolated vs MAIN).
2. **DNR rule scope**: which URLs get header stripping/redirects? Rules
   applying to all sites or to script resources are weaken-everywhere.
   Can a page trigger a redirect of a trusted script URL to attacker
   content that then runs in a privileged page/agent context?
3. **Message sender validation**: does the extension check
   `sender.origin`/tab before acting on external messages? Own test page
   sending benign marker messages; observe actions taken.
4. **Privileged context reach**: agent side panel, extension pages,
   authenticated dashboards the agent can act on. Marker-only proof on
   own profile/accounts.
5. **Sibling check**: same pattern in other extensions/agents installed;
   web-accessible resources list leaking extension internals.

## Severity / fix

Any-site → privileged agent action: High/Critical. Fix: narrow
externally_connectable to own domains, validate sender origin per
message, scope DNR rules to exact hosts/resources, never redirect
script loads to untrusted content, confirm privileged actions in
extension UI that pages cannot spoof.
