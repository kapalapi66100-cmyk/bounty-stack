---
name: rich-message-media-url
description: 'Rich-message media URL validation — protobuf/message fields carrying media URLs that the victim device auto-loads; missing validation turns a message into SSRF/tracking/exploit delivery on the recipient. Covers field audit in messaging protocols, auto-load behaviour, URL scheme/host checks, and own-device proof.'
---

# RICH-MESSAGE MEDIA URL VALIDATION

Source: https://numb3rs.re/posts/cve-2026-23866-finding-a-whatsapp-nday/
Paraphrased method below.

## Core idea

Rich messages (link previews, media, stickers, documents) carry URL
fields in the message protobuf. The recipient device auto-loads those
URLs to render the message — before any user interaction. If the server
or client fails to validate scheme/host/content-type of those fields, a
sender controls requests from the victim's device: tracking, internal
network probing, or delivery to a vulnerable media parser.

## Checklist

1. **Field audit**: message schema (protobuf definitions from app
   decompile/protocol research): every URL-bearing field, which are
   sender-controlled, which auto-load on receipt vs on tap.
2. **Validation differential**: send own-device messages with media URLs
   pointing to your listener: http vs https, IP literals, localhost/
   private ranges, redirects to private hosts, non-media content types,
   oversized/slow responses. Record what the receiving device fetches,
   when, with which headers (IP, UA, auth cookies?).
3. **Parser reach**: auto-loaded media reaches image/video/document
   parsers on the victim device — malformed-media crash surface is a
   separate claim needing own-device proof only.
4. **Server-side mirror**: does the server fetch/preview the URL too
   (SSRF from server) or only relay the field (client-side load)?
   Different severity, different fix owner.
5. **Proof**: two own devices/accounts, listener logs with timestamps,
   negative control (valid media URL on allowed host behaves normally;
   blocked scheme/host does not fetch).

## Severity / fix

Zero-click victim-device request to attacker/internal URL: High;
parser exploit delivery: Critical class. Fix: strict scheme/host
allowlist for auto-load fields, no private-range resolution, fetch via
server-side proxy with validation, load on tap not on receipt.
Never test against real recipients.
