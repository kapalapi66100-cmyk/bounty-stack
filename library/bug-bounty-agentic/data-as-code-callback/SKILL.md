---
name: data-as-code-callback
description: 'Data-as-code callback sinks — user-controlled arrays/fields reaching call_user_func, render arrays, or callback registries (Drupal Field UI style) turn configuration data into code execution. Covers sink hunting, gadget enumeration of callable functions/methods, argument control analysis, and safe own-instance proof with benign markers.'
---

# DATA-AS-CODE CALLBACK SINKS

Source: https://fortbridge.co.uk/research/cve-2026-108097-deep-dive-turning-a-drupal-field-ui-callback-into-rce/
Paraphrased method below.

## Core idea

Frameworks store configuration as data — render arrays, field definitions,
form schemas — with callback entries naming functions to invoke later.
If a lower-privileged user can write that data, and any code path passes
the stored callback to `call_user_func` (or equivalent) without an
allowlist, data becomes code.

## Checklist

1. **Sink hunt**: grep for `call_user_func`, `call_user_func_array`,
   dynamic invocation `$fn(...)`, `create_function`, callback keys in
   render/form arrays (`#pre_render`, `#post_render`, `#submit`,
   `#validate`, `#access_callback`), and their equivalents in other
   stacks (Python `getattr` dispatch, JS `obj[method]()`, Ruby `send`).
2. **Writer audit**: who can write the structure containing the callback?
   Field UI, form builders, importers, API mass-assignment, config sync.
   Role required is the severity dial.
3. **Gadget enumeration**: list callable functions/methods reachable with
   attacker-controlled arguments — file write, `eval`-adjacent helpers,
   mail/command wrappers, class static methods via `Class::method`
   strings or `[class, method]` arrays. Argument count/control decides
   which gadgets are usable.
4. **Proof (own instance)**: benign marker callback first (a function
   that visibly alters output with your marker string), then the
   strongest safe gadget on your own install. Negative control: same
   write with a non-callable string = inert.
5. **Chain check**: stored config executed in admin context, cron, or
   another user's request upgrades severity; note trigger conditions.

## Severity / fix

Authenticated low-role → RCE: High/Critical by role and trigger.
Fix: allowlist callbacks at write and invocation time, never invoke
strings from stored data, validate config imports, separate config
write permission from code-adjacent permissions.
