---
name: login-stage2-bypass
description: 'Second-stage login parameter skips password verification when second-factor config is empty. Covers multi-stage auth state machines, empty-config edge cases, parameter confusion between stages.'
---

# LOGIN STAGE-2 BYPASS

Source: https://blog.nathangolez.com/2026/08/proxmox-ve-7-08-0-3-unauthenticated-single-request-root-auth-bypass
Paraphrased defensive checklist; own accounts only.

## Core idea
Multi-stage login as separate requests with stage parameters; empty
second-factor config branch may skip password verification and mint a
session in one request.

## Checklist
- Map login state machine: stages, tickets, what each verifies,
  empty/null config branches.
- Call stage 2/3 directly; omit/replay tickets; mix tickets between
  own accounts; empty 2FA config on own test account.
- Parameter pollution/type confusion on stage/user parameters.
- Proof: own session minted without password; control with 2FA
  configured rejects.
- Fix: server-side stage state bound to attempt, password verified
  before session minting, empty config denies.
