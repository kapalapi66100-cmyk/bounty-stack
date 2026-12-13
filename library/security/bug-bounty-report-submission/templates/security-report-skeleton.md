# <Target> — Security Assessment Report

- **Target:** `<app url>`, `<api url>`
- **Program:** <program name / reward pool>
- **Reported by:** <name (@handle)> — <email>
- **Date:** <YYYY-MM-DD>
- **Testing window:** <start> → <end> (UTC)
- **Scope:** <bundle, public API, auth flow with own accounts, specific services>

---

## 1. Executive summary

| ID | Title | Severity | CVSS 3.1 |
|----|-------|----------|----------|
| <TGT-01> | <one-line, specific: what is exposed and where> | **High** | <score> |
| <TGT-02> | <…> | **Medium** | <score> |
| <TGT-03> | <…> | **Low** | <score> |

<2–3 sentences naming the material finding and the single number that proves it. One sentence on what was tested and found safe.>

---

## 2. Methodology

- Static analysis: <bundle names, chunks, total size, no source map>.
- API surface: <how many routes, from what>.
- Auth: <provider flow used on accounts owned by the reporter>.
- Rendering / XSS: headless Chromium against live pages.
- Measurement bound: bounded bursts (≤N requests), stopped at first 429; no funds moved; no third-party accounts touched.

---

## 3. <TGT-01> — <title>

**Severity:** High — CVSS 3.1 `<score>` (`<vector>`)
**Location:** `<exact file / endpoint>`

### 3.1 What is exposed

```<language>
<minimal snippet, secrets masked first8…last4>
```

<One paragraph proving this is runtime configuration, not a dead default.>

### 3.2 Measured evidence

| Probe | Result | Significance |
|---|---|---|
| `<command or method>` | `<status + size + latency>` | <why it matters> |

```
<raw measurement block: burst counts, 429 body, payload sizes>
```

### 3.3 Impact

1. <primary consequence, with the arithmetic shown>
2. <secondary>
3. <blast radius across the product surface>

### 3.4 Reproduction

```bash
<one command that works with no account>
```

### 3.5 Remediation

1. <rotate / revoke first>
2. <architectural fix>
3. <defence in depth>

---

## 4. <TGT-02> — <title>

**Severity:** <band> — CVSS 3.1 `<score>`

### 4.1 Observation

```
<header dump / response body excerpt>
```

### 4.2 Proof of exploitability

```
<rendered DOM assertions, frame list, console errors — not source-code guesses>
```

### 4.3 Impact

<who is harmed and how, in product terms.>

### 4.4 Remediation

<config-level fix.>

---

## 5. Lower-severity findings

<One short subsection per LOW/INFO: observation, impact sentence, fix.>

---

## 6. Tested and found not vulnerable

| Area | Result |
|---|---|
| <surface> | <what was tried, why it held> |

<Closing line: <n> candidates were tested and closed with a positive control.>

**Retracted during testing:** <candidate + the control that disproved it + why it is expected behaviour>.

---

## 7. Timeline and artifacts

- <date> — <phase>.
- Artifacts available on request: <screenshots, logs, payload samples>.

## 8. Contact

<name> — <email> — Telegram <handle> — GitHub <handle>.
<Offer: raw logs, live walkthrough, re-test after fix.>
