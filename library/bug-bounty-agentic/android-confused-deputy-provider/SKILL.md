---
name: android-confused-deputy-provider
description: 'Android confused deputy via exported ContentProvider: exported provider dereferences caller-controlled content:// URIs with the host app ambient permissions and returns derived bytes (rendered/transcoded), bypassing permission gates like READ_CONTACTS; stable fallback responses make IDs enumerable. Checklist: manifest exported providers without permission, URI parameters, grantUriPermissions, direct-vs-wrapped negative control, own-device synthetic data only.'
---

# ANDROID CONFUSED DEPUTY — EXPORTED PROVIDER URI DEREFERENCE

Source: https://blog.devploit.dev/posts/google-messages-avatarcontentprovider-contacts-bypass/
(Google Messages AvatarContentProvider; paraphrased).

## Pattern
- Exported provider, no caller permission, accepts a source URI parameter.
- Host app reads the protected URI as its own UID (it holds the
  permission), renders/transcodes, streams bytes back to the unprivileged
  caller. Rendering is disclosure.
- Nonexistent IDs return a stable fallback (same size/hash), so real
  records are enumerable by differential.

## Checklist
1. Manifest audit: `exported=true` providers, missing
   `android:permission`, `grantUriPermissions=true`.
2. Trace URI parameters into loaders; does the app dereference arbitrary
   `content://` URIs or only its own opaque resources?
3. Own device, synthetic contacts/data: direct read fails with
   SecurityException (control), wrapped read returns bytes (finding).
   Fallback-vs-real differential documented, IDs not scanned beyond proof.
4. Fix direction: non-exported or signature permission, require URI grant
   or verify caller access, never proxy permissions.

Cross-reference: **mobile-pentest**, **push-notification-idor**
(app-backend blind spots).
