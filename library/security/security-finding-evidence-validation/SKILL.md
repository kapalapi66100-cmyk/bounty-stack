---
name: security-finding-evidence-validation
description: "Validate security findings by state delta before reporting."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [security, bug-bounty, validation, idor, cors, oauth, false-positive]
    related_skills: [triage-validation, hunt-auth-bypass, hunt-idor]
---

# Security Finding Evidence Validation

## When to Use

Use before reporting any candidate IDOR/BOLA, CORS misconfiguration, or cross-account consent finding — especially when a probe returned a 2xx/201 success body, a reflected Origin header, or a cross-account approval that looks like ATO. Also use when a registration gate forces you to work with two existing user sessions.

A candidate finding is not a finding until the victim-visible state or the attacker's capability actually changed. Most false positives come from trusting a response code instead of the underlying state.

## Always-on gates

**1. A 2xx write response is not proof the mutation landed.**
Ownership-scoped update handlers commonly return `201 {"success":true}` even when the target row belongs to another user and the `UPDATE` matched zero rows — the handler reports command success, not affected-row count. Before claiming IDOR/BOLA on a cross-account write:
- re-read canonical state with the victim's own token (unread count, balance, profile field, order list);
- require a before/after delta;
- run the same call as the owner as a positive control.

If the owner's call changes state and the attacker's does not, there is no IDOR regardless of the status code. Reporting on the response body alone produces N/A closures.

**2. CORS reflection is not ATO when auth is header/storage-based.**
When the app sends its bearer in `Authorization` from `localStorage`, a reflected `Access-Control-Allow-Origin` with `credentials:true` is not exploitable cross-origin: script on the attacker origin cannot read the victim's localStorage, and cookies carry no auth. Identify the actual credential carrier before rating a CORS finding. A Socket.IO `io=` cookie is an engine.io session id, not an auth token — a polling handshake from an evil Origin returning a `sid` is engine negotiation, not an authenticated session.

**3. OAuth device-flow approval grants to the approver, not the requester.**
When account B approves a `user_code` minted by a session tied to account A, the issued grant belongs to B. That is correct device-flow semantics, not ATO. Call an identity endpoint with the resulting grant and check whose principal and party come back before reporting cross-account consent abuse.

**4. Public-by-design surfaces are not access control failures.**
Orderbooks, public feeds, and shared catalogs return other users' records by design. Verify the mutating sibling endpoints (`cancel`, `accept`, `delete`) enforce ownership before calling the read an IDOR.

**5. A broken feature is not a vulnerability until a public control shows only you are broken.**
`503 WALLET_NOT_READY`, "provisioning", "account in setup" and similar states are usually the *probe's* fault: a REST-only auth flow (OTP through the identity provider's raw API) never runs the client-side step the real app runs (SDK wallet creation, signer registration). Before filing an availability/onboarding finding, look for public evidence that the platform works right now for other people — users who joined *today* posting comments, leaderboard rows with recent `joinedAt`, markets resolved in the last hour. If others onboarded today, your error is a flow artifact: retract it, do not ship it.

**6. Render and framing claims need a rendered DOM, not bundle source.**
Grepping for `dangerouslySetInnerHTML` proves nothing in either direction: a server can store raw HTML and escape it at render, and the sink may live in a lazy chunk you never downloaded. Post the payload, render the page in local headless Chromium, then assert on effects — `document.title` mutated by an `onerror`/`onload` payload, presence of `img[src="x"]`, and whether the payload text appears literally (escaped text = safe). Do the same for framing: load an attacker page with an `<iframe src=target>`, confirm the child frame's own title/innerText rendered, and confirm there are no `X-Frame-Options` / `frame-ancestors` console errors. Check framing headers on the **app** origin separately from the API origin — APIs behind helmet are commonly hardened while the static SPA host ships with no CSP, no HSTS and no `X-Frame-Options`, which is clickjacking on a wallet UI.

**Server acceptance is not a client render.** Platform normalization can strip or ignore a payload after the API returns 200: a Telegram Bot API `url` entity whose text is `javascript:` is accepted, but Web K renders plain text with no anchor, and MTProto drops the entity entirely. Assert the final DOM (`a[href]`, injected node, title change), not the send response.

**7. Blind SSRF: compare against a baseline, do not wait for a callback.**
If a feature fetches user-supplied URLs (image/OG renderers, importers, webhooks), send a byte-identical baseline plus a variant that puts a non-routable address (`http://10.255.255.1:8080/x.png`) into every plausible key (`imageHint`, `imageUrl`, `image_url`, `market.imageUrl`, `avatarUrl`, `logoUrl`, `callbackUrl`) and compare `size_download` + `time_total`. Byte-identical output with no added latency means the field is ignored — a proven negative, which is reportable as "tested, not exploitable". Also confirm your own sink is reachable from the internet before concluding "no callback, no SSRF": non-standard inbound ports are routinely firewalled, so silence proves nothing about the target.

**URL fetchers that gate on file type need a closed-port control.** For media/document fetch endpoints, send a public positive control (a real image/PDF) and the same target with a private host on a **closed port** (`127.0.0.1:1`, `10.255.255.1:1`). If the closed-port and live-private responses are the same generic `wrong type`/`bad content` error while the public control succeeds, the URL was rejected before any connection; record `TESTED-NEGATIVE`, not SSRF. Require a service-specific response, a callback, or an internal file actually rendered.

**8. Client-declared values need the server's own verdict.**
For score/prize/volume findings, submit a fabricated value and read what the server echoes back: a recomputed `rawScore` with a `failReason` (e.g. `duplicate_input_log`) is a hardened replay, not a win. Prove atomicity by firing N parallel claims and counting distinct successful bodies (expect exactly one credit, N-1 4xx). Prove ledger separation by replaying the same GET with each client-supplied mode header and diffing balances. Never rate a money-path bug from a 200 alone.

**9. A leaked credential is reportable only after you measured its blast radius.**
A hardcoded RPC/API key in a client bundle is self-evident exposure, but triage pays for demonstrated impact — grade the credential before writing it up: liveness (`eth_blockNumber`; `401 Unauthorized` means already rotated → report as dead, not as a finding), capability (`eth_getBalance` at block `0x1` = archive, `debug_traceBlockByNumber` with `callTracer`/`prestateTracer+diffMode`, `trace_block`, `txpool_status`, and `eth_sendRawTransaction` where a dummy `0x00` returning `typed transaction too short` proves the method is open), the vendor ceiling read off the **exact 429 body** (rps figure identifies the plan tier), and amplification (`size_download` of the heaviest call vs the ~180-byte request).
Prove the key is runtime configuration rather than a dead default by locating its module-load assignment (`const cfg = buildConfig()`), and state clearly that a headless page load issuing zero provider requests means the calls live in wallet/order flows — that part is *inferred*, not observed. Beware the false alarm next to every such config: a 32-byte `0x…` constant is frequently a builder code, salt or hash — check whether it is consumed as a fee/discount code before calling it a private key. Full recipe: `references/exposed-client-credentials.md`.

**10. Smart-contract claims need the deployed callee and the live config, not the repo.**
A repo reading is a hypothesis. Before rating anything on-chain: (a) diff the repo against the deployed source (`/v2/contracts/source/<addr>/<name>`); (b) resolve every "funds move twice / no check on transfer" claim against the **external contract's** deployed body — interface stubs keep the signature and drop the deciding guard; (c) read the on-chain map/var that gates the branch, because a path that looks exploitable is often unreachable when a sentinel never matches; (d) find a real transaction that exercises the path — a `success` tx on a supposedly blocked branch disproves your reading, an all-revert history proves a DoS. Two standing disqualifiers: a path only a whitelisted or protocol principal can reach is not an attacker path (programs put privileged-address impacts out of scope), and a permissionless `confirm-*` behind a timelock is the standard governance executor, not a finding. When the deployment address cannot be located after two honest routes, report the blocker — an unlocatable contract means unproven impact, and "needs PoC" programs will reject it. Full recipes: `references/onchain-deployed-state-proofs.md`.

**11. A ledger/verifier rule gap needs the project's own expected value and a forged entry that verifies, not a code reading.**
When auditing a public ledger verifier or a reward/tax rule, "the rule forgot check X" is a finding only if (a) you build a forged entry with a valid hash chain that verifies `ok`, and (b) the project's own helper says the correct value differs. Compute and print the expected value with the same helper the correct rule uses (`taxOf`, `priceOk`, `rangeOf`) and run three controls before writing anything:
- **Legitimate baseline**: the entry with the correct value must also verify `ok`; that proves your harness is wired correctly, it does not prove the check is missing.
- **Units and rounding**: the helper may take whole tokens while the entry stores milli-tokens (or vice versa), and integer rounding can legitimately return 0 for small amounts. A "wrong" value that equals the legitimately rounded result is not a bug — this is the fastest false positive in this class.
- **Both sides**: transfer/market rules often have a buyer rule that checks a field and a seller rule that does not. Grep the release note's claimed fix per side; the claimed check may cover only one of them.
Classify honestly: if the field is server-computed, you have a verifier coverage gap (a server error goes unnoticed), not a player-controlled exploit. Check the program's out-of-scope clause on server dishonesty, and put that caveat in the report. Generic harness: `references/ledger-verifier-forged-entry-proofs.md`.

**12. A sandbox or agent-runtime bypass must cross the boundary under the shipped configuration.**
A source checkout is not the product. Before filing:
- reproduce with the shipped install/build; a source tree missing vendor seccomp/helper binaries disables a control by packaging, not by exploit;
- read the runtime's README/known-limitations and its own TODO/security notes — documented gaps (32-bit x86 seccomp, weaker modes, staging-only) are not findings;
- prove the boundary with content or state: for a read-deny rule, read the denied file from inside the sandbox and show its bytes; for a network rule, show a completed request to the denied destination. A zero-match debug line is not proof;
- test filesystem patterns from the directory they are evaluated in. Relative globs resolve against cwd, not against `allowRead` roots, so a glob that matches nothing from the wrong cwd is a harness error, not fail-open.
Harness: `references/agent-sandbox-runtime-bypass-proofs.md`.

**13. OAuth `redirect_uri` acceptance at the authorization endpoint is not code-delivery proof.**
When `/authorize` or `/auth/authorization/new` accepts an external `redirect_uri` and propagates it into the login/consent page, record only `CANDIDATE` until you complete the flow with a controlled test identity and observe the final callback carrying a code or token to the external origin. A consent page that echoes the URI but rejects it at code issuance is a hardened control. If registration/KYC blocks the final step, state the exact blocker and do not upgrade; a reflected URI in a hidden form is not a finding by itself. The same rule applies to OAuth `return_to`: an accepted parameter is not an open redirect until the final navigation leaves the target origin; if it stays on target, record `TESTED-NEGATIVE`.

**14. CSRF needs cookie scope and method, not a missing token.**
Check `Set-Cookie`: `HttpOnly; Secure; SameSite=Lax` (or `Strict`) plus a POST-only mutating route means a cross-site `<form>`/image cannot carry the auth cookie. Test the actual mutation method: a GET that returns `{"error":"Bad request"}` is a negative, not evidence of CSRF. A tokenless form is a finding only when the cookie is sent cross-site or the state-changing action succeeds without it.

## Procedure for cross-account tests

1. Obtain two authenticated sessions on the same role tier. When registration is CAPTCHA-gated, extract the bearer from the browser's own storage rather than bypassing the gate — an in-page bookmarklet that copies `localStorage` auth keys to the clipboard works on mobile browsers where DevTools is unavailable.
2. Record baseline state for both principals with each one's own token.
3. Replay the candidate cross-account request with principal A's token against principal B's object IDs.
4. Re-read state with B's token and compare to baseline.
5. Positive control: perform the same operation as B and confirm the state actually moves.
6. Only then classify. If no delta, record it as a hardened control, not a finding.

## Reporting rule

State the control that was verified, not just the request that was sent. A report that says "returned 201 success" without a state delta is a false positive. Honest negative results are worth more than an inflated finding count.

Split the write-up into **PROVEN**, **TESTED-NEGATIVE** and **LEAD** sections. Tested-negative items belong in the report: they stop the triager redoing the work and they stop you re-reporting the same dead end next session. When a later control disproves something you already wrote, mark the section `RETRACTED` with the control that killed it instead of quietly deleting it — calibrated confidence is the deliverable, and a visible retraction costs less trust than a false critical.

## References

- `references/cross-account-probe-recipe.md` — two-session bookmarklet bearer extraction, baseline/cross-replay/positive-control sequence, OpenAPI path filtering, classification shortcuts.
- `references/render-and-side-effect-proofs.md` — clickjacking and stored-XSS proof recipes, HTML/JS-string escaping checks, blackhole SSRF baseline comparison, parallel-claim atomicity and mode-header ledger isolation.
- `scripts/dom_proof.py` — headless-Chromium proof runner: `clickjack <url>` asserts the target rendered inside a foreign iframe; `xss <url> <payload>` asserts title mutation / injected nodes after posting.
- `references/exposed-client-credentials.md` — escalation recipe for bundle-leaked RPC/API keys: extraction regexes, liveness/capability matrix, rate-ceiling and amplification measurement, plan fingerprint from the 429 body, quota math, wiring evidence, false-alarm checks, remediation block.
- `references/onchain-deployed-state-proofs.md` — Clarity/Stacks proofs: deployed-vs-repo diff, reading callee bodies, `call-read` scripts, the buff hex-string trap, deployer/contract enumeration, empirical success/revert history.
- `references/ledger-verifier-forged-entry-proofs.md` — hash-chained ledger verifiers: single-entry forged-entry harness, rule-table vs balance-table checks, expected-value helper printing, unit/rounding pitfalls, both-sides market rules, honest scope framing.
- `references/agent-sandbox-runtime-bypass-proofs.md` — build/run an SRT-style sandbox, bubblewrap user-namespace setup, read-deny/glob/control-fd test matrix, shipped-vs-source caveats.
