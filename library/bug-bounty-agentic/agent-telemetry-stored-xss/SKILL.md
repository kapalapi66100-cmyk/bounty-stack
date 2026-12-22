---
name: agent-telemetry-stored-xss
description: 'Agent-telemetry stored XSS to fleet RCE: RMM/MDM/EDR consoles render endpoint-supplied fields (hostname, OS description, software inventory, username) in the operator UI without sanitization, and agent identity files readable by non-admins allow impersonation; XSS in an admin console with run-command equals SYSTEM/root on every managed node. Use on RMM/MDM/EDR and device-management consoles.'
---

# AGENT TELEMETRY STORED XSS

Source: https://techanarchy.net/meshcentral-from-xss-to-rce/
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Trace every agent-supplied field to operator-UI rendering; reviewers think about web users, not agent data.
2. Check who can read agent identity material (cert/key files) on an enrolled host.
3. Proof ceiling: your lab server plus 1-2 of your own agent VMs, benign marker in an agent field, execution in your own admin browser, benign command to your own node.

## Fix direction
Sanitize agent-supplied fields like any untrusted input, protect agent identity files, and treat console XSS as fleet compromise in severity.
