---
name: ide-webview-keybinding-bridge
description: 'IDE webview trust bridge: untrusted content in a sandboxed webview (notebook/markdown preview) can synthesize keydown events the host treats as user shortcuts, accepting notifications and triggering contributed keybindings that install extensions or run commands — workspace trust substitutes for publisher trust, local workspace extensions skip checks. Checklist for VS Code-like IDEs and web IDEs holding repo tokens: webview message handlers, did-keydown forwarding, notification accept actions, .vscode/extensions and recommendations. Own workspace/token proof only.'
---

# IDE WEBVIEW KEYBINDING BRIDGE

Source: https://blog.ammaraskar.com/github-token-stealing/
(1-click GitHub token stealing via VS Code webview; paraphrased).

## Pattern
- Webviews are origin-isolated, but the host forwards keydown events from
  inside the webview so shortcuts work; untrusted webview script can
  dispatch synthetic keydowns the host cannot distinguish from the user.
- Shortcut surface is the exploit primitive: accept-notification action
  installs recommended extensions; contributed keybindings from a local
  workspace extension can invoke install commands with trust checks skipped.
- Web IDEs (github.dev-style) hold a broad OAuth token not scoped to the
  opened repo — extension code execution equals token theft.

## Checklist
1. Map webview message handlers: which events cross into the host, and are
   synthetic events distinguished from trusted input?
2. Inventory shortcut-reachable privileged actions (notification accept,
   command palette entries, extension install) and workspace-supplied
   keybindings/recommendations/local extensions.
3. Check trust substitutions: workspace trust replacing publisher trust,
   local extensions bypassing marketplace checks, token scope vs repo scope.
4. Proof ceiling: your own workspace and token, harmless marker extension.
   Never test against another user's IDE session or repos.

Cross-reference: **embedded-browser-ai-assistant**, **dnr-redirect-privileged**
(privileged-context injection family).
