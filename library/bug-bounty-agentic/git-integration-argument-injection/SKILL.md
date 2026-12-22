---
name: git-integration-argument-injection
description: 'Git integration argument injection: cloud services run git CLI/library over user-controlled repos; folder/branch/ref/dependency names reach shell commands, filesystem paths, or generated .git/config unsanitized, so dash-prefixed names, ref traversal, hooksPath/fsmonitor config, and symlink tricks escalate weak file primitives to RCE or cross-tenant access. Use on any clone/edit/commit/branch/remote-dependency feature.'
---

# GIT INTEGRATION ARGUMENT INJECTION

Source: https://nopnop.pro/2026/06/17/exploiting-git-integrations-in-cloud-services/
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Map every git operation in UI/API: clone, edit, commit, branch, remote dependency, package install.
2. Test folder/file names starting with `--` (argument injection, e.g. pathspec-from-file) in your own repo.
3. Test traversal in names/refs that could overwrite generated `.git/config`; check execution directives (hooksPath, fsmonitor) and hidden bare repos.
4. Check indirect `.git/` access via package-manager symlinks bypassing blacklists; test core.symlinks flips.
5. Proof ceiling: own repo/project, canary marker output or reading your own canary file outside the repo. Never touch another tenant's repo.

## Fix direction
Sanitize names before shell/path/config use, pass `--` separators, allowlist ref characters, generate config server-side without user interpolation.
