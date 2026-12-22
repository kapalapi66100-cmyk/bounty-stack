---
name: upload-interpreter-delegate
description: 'Upload interpreter/delegate chain audit — an "image" upload is forwarded to Ghostscript, ImageMagick delegates, Pillow EPS, ffmpeg, LibreOffice, or similar interpreters that parse far more than images. Covers mapping the processing pipeline, format confusion (EPS/PS/PDF/SVG/MVG), delegate/policy.xml checks, known interpreter CVE classes, and safe own-file proof without shell payloads on production.'
---

# UPLOAD INTERPRETER / DELEGATE CHAIN

Source: https://pwn.ai/upload2shell/research.html (image uploads reaching
shell via interpreter delegates). Paraphrased method below.

## Core idea

The upload form says "image", but the server pipeline hands the file to an
interpreter: ImageMagick (with delegates to Ghostscript for EPS/PS/PDF,
ffmpeg for video, LibreOffice for documents), Pillow (EPS via Ghostscript),
GraphicsMagick, libvips, thumbnailers. Each delegate is a full parser — and
historically a shell — hiding behind a benign file field.

## Checklist

1. **Map the pipeline**: upload a valid image, observe processing (resize,
   thumbnail, format conversion, metadata strip, error messages naming
   tools/versions). Response headers, error text, and timing reveal the
   stack. Check which formats are accepted vs merely extension-checked.
2. **Format confusion probes** (own files, benign markers):
   - EPS/PS/PDF content with `.jpg`/`.png` name; SVG with script/external
     refs; MVG/MSL (ImageMagick's own script formats); polyglots.
   - Does content-type sniffing or magic-byte validation exist, or only
     extension allowlist?
3. **Delegate audit**: if ImageMagick, is `policy.xml` restricting coders
   (EPS/PS/PDF/MSL/URL/HTTP delegates)? Unrestricted delegates + user files
   = classic ImageTragick-class surface. Pillow EPS, Ghostscript
   `-dSAFER` absence, ffmpeg protocol handlers (concat, http) similarly.
4. **Version/CVE check**: fingerprint interpreter versions from errors or
   behavior; match known RCE/file-read classes. Report the reachable
   chain, not just an old version number.
5. **Proof ceiling**: benign marker only — e.g. EPS that renders a unique
   text string into the thumbnail, or an SVG external-entity-free marker
   proving the delegate parsed it. No shell payloads, no file reads of
   real data, on production without explicit permission. Local replica
   of the pipeline for anything stronger.

## Severity / fix

Unauthenticated upload reaching an unrestricted interpreter: High/Critical
if code-exec class is proven in replica; Medium for proven delegate parse
of script formats without exec. Fix: decode-and-re-encode with a safe
library, disable dangerous coders/delegates in policy, sandbox the
processor (no network, read-only FS, dropped privileges), validate magic
bytes, never pass user filenames to shell commands.
