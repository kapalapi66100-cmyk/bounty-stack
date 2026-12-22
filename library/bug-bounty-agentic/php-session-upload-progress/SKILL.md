---
name: php-session-upload-progress
description: 'PHP session upload_progress injection + LFI chain — session.upload_progress lets an upload request write attacker data into the session file; if the session handler/serializer mismatches or an LFI/include sink exists, injected session data becomes code execution. Covers handler/serializer fingerprinting, session file location, include sink pairing, and safe own-instance proof.'
---

# PHP SESSION UPLOAD_PROGRESS + LFI CHAIN

Source: https://github.com/pentestershell/php2shellbt — paraphrased
method below.

## Core idea

With `session.upload_progress.enabled`, PHP writes upload progress into
the session, and the `PHP_SESSION_UPLOAD_PROGRESS` field value is
attacker-controlled text stored in the session file. Alone that's inert.
Paired with (a) a session **handler/serializer mismatch** (data written
in one format, read in another, letting you inject session variables), or
(b) an **LFI/include sink** that includes the session file, it becomes
code execution — the classic session-file LFI, no upload storage needed.

## Checklist

1. **Fingerprint**: PHP version, `session.save_handler` (files/redis/
   memcached), `session.serialize_handler` (php/php_serialize/igbinary/
   wddx), upload_progress enabled, session file path pattern
   (`sess_<id>` in save_path or /tmp).
2. **Injection test (own session)**: multipart POST with
   `PHP_SESSION_UPLOAD_PROGRESS` set to a benign marker + your session
   cookie; confirm marker lands in session data (via a page that echoes
   session content, or timing/file behaviour on your own instance).
3. **Handler mismatch**: if writer and reader use different serializers,
   crafted progress data can forge session variables (auth flags, user
   id). Prove with your own account variables only.
4. **LFI pairing**: any include/require with user-controlled path
   (language param, template param, page param) that can reach
   `../sess_<your-id>` — marker code in progress field executes on
   include. Benign marker (unique string echo) is the proof ceiling on
   production; full chain on own replica.
5. **Race note**: session file may be cleaned after upload completes;
   keep the upload slow/incomplete while triggering the include.

## Severity / fix

Unauthenticated upload_progress + LFI = Critical RCE chain. Handler
mismatch alone = auth bypass class. Fix: disable upload_progress if
unused, single serializer everywhere, session files outside web/include
reach, allowlist include paths, `open_basedir`/disable dangerous
functions as defence in depth.
