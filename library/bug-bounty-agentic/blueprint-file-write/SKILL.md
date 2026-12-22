---
name: blueprint-file-write
description: 'Exposed Blueprint/visual-scripting functions writing files; filename interpretation differences between systems. Covers exposed function surface in game/mod tooling, path normalization differentials, own-instance proof.'
---

# BLUEPRINT FILE WRITE

Source: https://www.aikido.dev/blog/meccha-chameleon-rce
Paraphrased defensive checklist; own instance only.

## Checklist
- Visual scripting/Blueprint/plugin functions reachable by lower-privileged
  or remote users that write files, load assets, run console commands.
- Filename differentials: separators, drive letters, `..`, trailing
  dots/spaces, case, unicode — checked on one system, interpreted by
  another (Windows vs Linux, engine vs OS).
- Write scope: config/scripts/mods/startup locations? Benign marker file.
- Chain: write + auto-load location = RCE class; prove write+load of
  marker, not a shell, on production.
- Fix: allowlist exposed functions, canonicalize paths once, dedicated
  data directory only, script locations never writable.
