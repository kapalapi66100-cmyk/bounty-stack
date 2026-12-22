---
name: embedded-browser-ai-assistant
description: 'Embedded browser AI assistant attacks — page content steering the in-browser agent into code execution, local-file worker escape, and address-bar spoofing. Covers untrusted page-to-agent instruction flow, tool/permission boundaries of browser assistants, file:// and local worker reach, and UI spoof checks, with own-page benign markers.'
---

# EMBEDDED BROWSER AI ASSISTANT

Source: https://forever.security/blog/embrace-hacking-5-ai-assistants-embedded-browsers
Paraphrased method below.

## Core idea

AI assistants embedded in browsers read the page and act with browser
privileges. A malicious page is therefore an instruction channel into an
agent that may run code, read local files through workers, or render
trusted-looking UI. The page is attacker-controlled; the assistant's
tools are not.

## Checklist

1. **Page → agent instruction flow**: own test page with benign marker
   instructions in visible text, hidden text, comments, alt text, and
   metadata. Does the assistant obey page instructions when summarizing/
   acting? Which surfaces are treated as trusted?
2. **Tool boundary**: what can the assistant do without confirmation —
   navigate, fill forms, run code/JS, download, read files, call APIs
   with the user's session? Each unconfirmed capability is an impact
   multiplier for injection.
3. **Local-file / worker escape**: can page-steered actions reach
   `file://`, local workers, extension APIs, or localhost services?
   Prove with your own marker file/service only.
4. **Address-bar / UI spoof**: can assistant-rendered content mimic
   browser chrome, permission prompts, or login dialogs? Screenshot
   proof on your own browser profile.
5. **Cross-origin session abuse**: assistant acting on a second origin
   with the user's cookies because the first page told it to.

## Severity / safety

Page-driven code exec or local file read: Critical/High. Address-bar
spoof enabling credential phishing: Medium/High. Test only on your own
browser/profile/pages; benign markers; never target real users or their
sessions. Fix direction: treat page content as data, confirm privileged
actions out-of-band, isolate workers from local files, unspoofable UI
for assistant output.
