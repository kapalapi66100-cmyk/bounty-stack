---
name: mcp-tool-ssrf
description: 'MCP tool SSRF + OAuth token leak — a tool that fetches a URL from its arguments, combined with an OAuth transport that attaches the bearer token to any host and follows redirects, leaks credentials to attacker servers. Covers tool argument audit, redirect chain tests with own listener, token scoping per origin, and SSRF to internal metadata endpoints via MCP tools.'
---

# MCP TOOL SSRF + TOKEN LEAK

Source: https://gikaku.net/2026/10/28/cve-2026-16481/ (CVE-2026-16481 class:
MCP tool SSRF leaking OAuth tokens). Paraphrased method below.

## Core idea

Two individually-plausible designs compose into credential theft:
(1) an MCP tool fetches a URL taken from its arguments, and
(2) the client transport attaches the OAuth bearer token to **any** host
and follows redirects. Point the tool at your listener (or a redirector)
and the token arrives in your logs.

## Checklist

1. **Tool inventory**: list tools with URL/host/endpoint arguments
   (fetch, scrape, import, webhook-test, image-from-url). Note which are
   reachable by prompt injection or low-privilege users.
2. **Own-listener proof**: call the tool with your own HTTPS listener URL.
   Record exactly which headers arrive: Authorization bearer? API keys?
   Cookies? That header set is the finding.
3. **Redirect chain**: tool fetches a trusted URL that 302s to your
   listener — does the transport re-attach credentials on cross-origin
   redirect? Many HTTP stacks strip Authorization cross-host; MCP
   transports often don't.
4. **SSRF reach**: internal/metadata endpoints (`169.254.169.254`,
   localhost admin, private ranges) via the same argument — prove with
   benign markers, never read real cloud credentials.
5. **Token scope**: is the leaked token audience-bound to the MCP server,
   or accepted by the wider API? Test against your own account only.

## Severity / fix

Bearer token delivered to attacker host: High/Critical by token scope.
SSRF to metadata: High. Fix: allowlist tool URL hosts or block private
ranges, never attach credentials cross-origin or after redirect, scope
tokens to the MCP audience, strip auth headers in fetch tools entirely.
Never use a leaked token beyond your own account proof; redact in report.
