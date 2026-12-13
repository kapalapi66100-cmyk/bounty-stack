# Deployed-surface probes (MCP + API)

Use before source audit when the program scopes a live service: verify what is actually answering, then test the guards end-to-end. All probes here are read-only and unauthenticated.

## MCP over HTTP: fingerprint

Streamable-HTTP MCP servers answer JSON-RPC on one path (commonly `/mcp`):

```python
POST /mcp  Content-Type: application/json  Accept: application/json, text/event-stream
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"probe","version":"0.1"}}}
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
```

Record `result.serverInfo` (`name`, `version`, `instructions`) and every tool's `name` + `inputSchema.properties`. Compare with the repo's `registerTool` names and `package.json` version. A hosted server can be a different codebase from the same-named repo (e.g. a zero-RPC codec implemented in the API worker) — when tool sets or versions differ, find the deployed handler in the API repo and audit that. Tool results come back as `result.structuredContent` or `result.content[0].text` (JSON string); parse both.

## API error-hygiene battery (non-destructive)

One request per case, sequential, small: base endpoint; unknown subpath (clean 404, not a framework stack); duplicate params; numeric edges (`0`, negative, `1e30`, `2^256`); `..%2f` and encoded slashes; CRLF in a query value; a 4 KB query; `<script>` in a string field (JSON-encoded, not reflected as HTML); POST to a GET-only route; `OPTIONS` with a foreign `Origin` (note `access-control-allow-origin` — `*` on public unauthenticated data is not a bug); prototype keys against any enum/name lookup (`__proto__`, `constructor`, `toString`) — an allowlist must reject them, an object index that inherits would return a function or 500. Flag only 5xx, reflected executable HTML, header injection, or a traversal that changes the response.

## Live guard test for a pure decoder

A `prepare → you run eth_call → decode` flow is only safe if the decoder refuses calldata without a caller-pinned minimum. Prove it on the real service:

1. `tools/call prepare_quote` with tokenIn/tokenOut/amountIn and a recipient, **without** the minimum field; keep `request` and `call` verbatim.
2. Run `call` on a public node: `{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":call.to,"data":call.data},"latest"]}` with a browser `User-Agent`. Keep the hex result.
3. `tools/call decode_quote {request, result}` → expect success fields but **no tx** and a `min_required`-style code.
4. Tamper: add the minimum field to the request object *after* the result was produced → expect a `result_mismatch`-style refusal (the result must encode the same minimum). If either step emits or verifies calldata, stop and treat it as a real finding.

Same pattern for USD/decimal decoders: the decoded value must be tied to the request's token/amount, and a result produced for a different request must be refused, not reinterpreted.

## Reading a decoder's own threat notes

These decoders frequently carry comments naming a prior bounty and the exact guard it forced (`"pure: it cannot tell your node's answer from a forged one ... emitted only under a floor the caller pinned"`). Treat such a note as a dupe signal for that class: check the guard is live, then move to another class instead of re-reporting the same root cause.
