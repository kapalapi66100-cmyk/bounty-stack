# Agent sandbox runtime bypass proofs (bubblewrap / seatbelt style)

Use when auditing a local sandbox runtime — Claude Code `sandbox-runtime`, Codex/MCP sandboxes, any CLI that wraps `bubblewrap` or macOS `sandbox-exec` — for filesystem or network policy bypass.

## Build and run the shipped harness

- `npm ci --ignore-scripts && npm run build`; the CLI is often `dist/cli.js` (`srt --help`).
- The settings schema may require every top-level block even when empty: `filesystem.allowWrite`, `filesystem.denyWrite`, `network.allowedDomains`, `network.deniedDomains`. A config missing one is refused, not defaulted.
- Linux: bubblewrap needs unprivileged user namespaces. If `bwrap` returns `setting up uid map: Permission denied` on Ubuntu 24.04, the test host has the AppArmor userns restriction. For the test only: `sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0`, then restore the previous value. Root `bwrap` also starts but changes uid/capability behavior — test as the normal user.
- If `apply-seccomp` or vendor helper binaries are absent in a git checkout, unix-socket blocking may be disabled ("apply-seccomp binary not available"). That is a source-install artifact. Use the packaged release or build `vendor/seccomp-src` before treating it as a bypass.

## Read-deny / write-allow test matrix

1. Baseline: allowed path readable; denied path readable before the config is applied.
2. Literal deny: `denyRead: ["/abs/secret"]`; reading the file must fail.
3. Glob deny from the glob's own root: `denyRead: ["**/.env"]` with cwd at the project root; create both a root `.env` and a nested `sub/.env`; both must fail.
4. Absolute glob: `denyRead: ["/home/user/**/.ssh"]`; must match regardless of cwd.
5. Allow-over-deny: `allowRead: ["/home/user"]` plus `denyRead: ["/home/user/.ssh"]`; the specific deny must win. Read-deny is deny-after-allow, unlike write which lets allow override deny — verify the actual order before claiming a bypass.
6. Symlink and proc aliases: read the denied path through a symlink in an allowed directory and through `/proc/self/root/<denied>`; both must fail.
7. Control fd: from inside the sandbox, inspect `/proc/self/fd`; an inherited control descriptor should point at `/dev/null`, not at the host-side pipe.

## Report gate

Only report after the denied bytes are absent, or the denied request fails, under the shipped configuration, and the behavior is not in the README or the source's own known-limitations notes. A source-build artifact, a wrong cwd, or a documented platform gap is a harness result, not a finding.
