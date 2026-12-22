---
name: parameter-to-prompt-streaming
description: 'Parameter-to-prompt injection plus streaming sanitizer race: AI search/chat auto-executes a prompt from a URL parameter, markup renders during streaming before the final sanitizer wraps output, and a CSP-allowlisted domain with a server-side fetch feature becomes the exfiltration channel. Use on AI search, chat deep links, and markdown-rendering assistants.'
---

# PARAMETER TO PROMPT STREAMING

Source: https://www.varonis.com/blog/searchleak
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Find AI features that auto-run a prompt from URL/query parameters (deep links, enterprise search).
2. Check whether markup/markdown images render during streaming before final-output sanitization; compare streamed vs final DOM.
3. Inventory CSP allowlisted domains; look for fetch-by-URL features on them (image search, link preview) usable as exfil channel.
4. Proof ceiling: plant a unique canary document in your own tenant, click your own link, capture only the canary on your server; negative control = final output is sanitized.

## Fix direction
Never auto-execute prompts from URLs without confirmation, sanitize streamed chunks with the same policy as final output, keep CSP allowlists free of URL-fetching endpoints.
