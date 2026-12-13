# Submitting a bounty report by email

Use when a program publishes a direct security mailbox and no report portal. The mailbox is a
transport channel; the program page still defines scope, payout rail, and KYC.

## Before composing

- Confirm the address and scope from the program's own security page. A `security@` address in
  WHOIS, DNS, or a certificate is not a bounty channel.
- Finish the technical report first: title, severity, asset address/chain, exact deployed-vs-repo
  version, impact, local PoC output, and fix.
- Remove secrets from the report and attachments. Never attach a private key, seed phrase, API
  key, session cookie, or IMAP credential.
- If the finding is latent, state the missing precondition and current TVL instead of claiming a
  live exploit.

## Build the message

Use a real MIME message so attachments survive and the Sent copy is faithful:

```python
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path

msg = EmailMessage()
msg['From'] = '<authorized sender>'
msg['To'] = '<program security mailbox>'
msg['Subject'] = '[Critical] <asset>: <impact>'
msg['Date'] = formatdate(localtime=True)
msg['Message-ID'] = make_msgid()
msg.set_content(body)
msg.add_attachment(report_md_bytes, maintype='text', subtype='markdown',
                   filename='REPORT-<asset>.md')
msg.add_attachment(poc_py_bytes, maintype='text', subtype='plain',
                   filename='poc_<asset>.py')
Path('EMAIL.eml').write_bytes(msg.as_bytes())
```

Body shape: one-paragraph summary, asset and deployed address, impact, PoC/local-vs-live caveat,
fix, and a request to confirm receipt. Keep it short enough to read on a phone; the attachment
carries the detail.

## Send and verify

```bash
himalaya account list
himalaya message send -a <account> < EMAIL.eml
himalaya envelope list -a <account> -f '[Gmail]/Sent Mail' | head
```

- `Message successfully sent!` is not the end state — read the Sent folder and confirm the
  subject/recipient are present. Gmail's folder is usually `[Gmail]/Sent Mail`.
- Record the Sent ID, date, and Message-ID in the local report directory.
- Check the inbox for a bounce (`Mail Delivery Subsystem`, `postmaster`) after a short delay. A
  bounce means the address is wrong or the message was rejected.
- If the program publishes a response SLA, follow up once after it; otherwise wait three business
  days. Reply in the same thread with the same subject prefix; do not resend the whole report to
  a second address.

## Program-specific caveats

- Email submission does not bypass a required testing approval or an allowlist for source IPs.
- Payout KYC and the payout rail still apply. An email-only intake can still pay only through a
  bank/PayPal rail that requires identity documents.
- Some programs want PGP; if they publish a key, encrypt the body and attachments before sending
  and keep the plaintext report local.
- Do not send a report to a guessed address to "see if it works"; that is unsolicited contact, not
  a submission.
