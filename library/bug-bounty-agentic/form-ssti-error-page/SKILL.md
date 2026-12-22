---
name: form-ssti-error-page
description: 'SSTI in form error pages — user input compiled as a template when a form re-renders with your answers after validation failure. Covers finding form services via CSP/route differentials, Django {{6|add:7}} and cross-engine probes, HTML-escaping bypass via second render (custom tag rendering another parameter), template-context object traversal (Path iterdir/read_text, model records, generator gi_frame/f_globals to sys.modules), credential reach, and stopping rules. Use on any form/newsletter/contact service that echoes submitted input on error, especially shared multi-tenant form hosts.'
---

# FORM SSTI — ERROR PAGE COMPILES YOUR INPUT

Source writeup: https://simonkoeck.com/writeups/google-formbox-django-template-rce
— a shared Google form service compiled form answers as Django templates on
the validation-error page; object traversal reached files, other forms,
`sys.modules`, a cloud credential, and finally RCE ($75,000). Paraphrased
method below; adapt to your target and stop far earlier than the writeup did.

## 1. Find the form service

- CSP headers on marketing pages often whitelist the form-submission host —
  a separate app behind a boring path (`/fb/`, `/forms/`, `/submit/`).
- Differential probing: nonexistent path vs missing form name vs live form.
  Different errors = route map. Forms are often unauthenticated by design.
- The bench: submit with a token field of the right **shape** but invalid
  value → validation fails → form re-renders **with your input in it**.
  That error page is where input handling is weakest.

## 2. Probe: data or template?

HTML first (`<`, `>`, quotes) — expect escaping, that proves nothing.
Then engine syntax, one field at a time:

```
{{ 6|add:7 }}            -> 13        Django/Jinja filter syntax
{% if 1 %}YES{% endif %} -> YES       Django/Jinja tags
${7*7} / #{7*7} / {{7*7}}             Freemarker / Thymeleaf / Twig-Jinja
```

Arithmetic evaluation = your input is **compiled as a template**, not placed
into one. Escaping cannot save the target from here. Confirm with a second,
different expression and a negative control (plain text returns unchanged).

## 3. Second render — escaping bypass

If escaping mangles quotes inside your template, look for a **second render**:
custom template tags/filters that render a value as a template again. Point
the tag at a *different* request parameter (not a form field) so the payload
arrives unescaped with full context, e.g. in Django:

```
field A: {% load <taglib> %}{% <render_tag> form.data.payload %}
payload=<full template, quotes intact>
```

Generalize: error messages, email templates, PDF/print views, and admin
previews are all second-render candidates.

## 4. Context traversal — what can the template see?

Django-style lookup calls zero-arg methods automatically and chains
(`a.b.c`). Protections are narrow (names starting with `_` blocked,
`alters_data` methods not called); everything else reachable is fair game
for *assessment*, with hard stops below.

High-value context objects, in order:

1. **Filesystem objects** (e.g. a `pathlib.Path` to the template dir):
   `parents` walks up, `iterdir` lists, `read_text` reads. Prove with a
   harmless file (`/etc/hostname`), **never** read credentials/source to
   keep — if you see secrets, stop and report presence, not contents.
2. **Model/ORM records** for the current form/object: schema, then sibling
   records via query-all methods = cross-tenant data reach. Prove with
   titles/metadata of your own second form, not other tenants' secrets.
3. **Generator frames**: a method returning a generator (e.g. `iterdir`)
   exposes `gi_frame.f_globals` → module globals → `sys.modules` → every
   loaded module. This is the bridge from read-only SSTI to credential/RCE
   territory. Demonstrating reachability of `sys.modules` names is enough
   for severity; do not extract live tokens or execute code on production
   without explicit program permission.

## 5. Severity framing

- **Critical** when: unauthenticated, shared/multi-tenant form host,
  traversal reaches files/other tenants/credentials, or a stored-definition
  `eval`-style sink turns write access into RCE.
- **High** when: authenticated or single-tenant, file read or cross-record
  read proven, no credential/code path shown.
- **Medium/Low** when: evaluation proven but context is sandboxed to plain
  values with no object reach — still report; sandbox escapes are one
  object away.
- Chain honestly: input-compiled-as-template + powerful context + eval on
  stored data + broad service credentials are four separate defects; name
  which ones you actually proved.

## 6. Safety / stopping rules

- Own forms/accounts only for cross-record proof; metadata over contents.
- Never keep, print, or use credentials you encounter — report that they
  were reachable, rotate advice included.
- No code execution, token extraction, or data mutation on production
  unless the program explicitly allows it; a self-deleting proof marker
  on your own form is the ceiling, and only with permission.
- Low volume: one field at a time, no fuzzing sweeps against form hosts.

## Fix to recommend

Treat answers as plain text everywhere (never compile user input; remove
render-value-as-template tags), strip powerful objects from template
context, parse stored definitions instead of `eval`, scope service
credentials down and rotate anything exposed.
