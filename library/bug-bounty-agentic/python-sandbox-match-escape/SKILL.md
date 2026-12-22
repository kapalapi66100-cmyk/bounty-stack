---
name: python-sandbox-match-escape
description: 'Python sandbox escape via match/case — __match_args__ makes pattern matching read attributes implicitly, bypassing AST sandboxes that block explicit attribute access. Covers sandbox model audit (AST allowlists, blocked dunders), implicit attribute reads via match, class-pattern traversal to dangerous objects, and benign own-sandbox proof.'
---

# PYTHON SANDBOX ESCAPE VIA MATCH/CASE

Source: https://xplo1t-sec.github.io/posts/breaking-the-aws-mcp-python-sandbox/
Paraphrased method below.

## Core idea

AST-based Python sandboxes typically block explicit attribute access,
dunder names, and imports. But `match`/`case` class patterns read
attributes **implicitly**: matching `case SomeClass(x=...)` or positional
patterns consult `__match_args__` and fetch attributes without any
`obj.attr` syntax in the source. The sandbox sees a match statement;
the interpreter performs attribute traversal.

## Checklist

1. **Model the sandbox**: what is blocked — attribute access, subscripts,
   dunders, imports, calls? AST allowlist or denylist? Which builtins
   and objects are provided in scope (the reachable object graph is the
   real boundary)?
2. **Implicit-read inventory**: constructs that read attributes without
   dot syntax: match class patterns (`__match_args__`), f-string format
   specs (`{obj.attr}` if format allowed), `getattr` equivalents,
   unpacking/`__iter__`, context managers (`__enter__`), operators
   (`__add__` etc.), exception handling attributes.
3. **Traversal proof (own sandbox/own tenant)**: benign marker first —
   read a harmless attribute of a provided object via match pattern that
   explicit access denies. Then map how far the graph reaches:
   `__class__` equivalents via pattern matching on type objects,
   subclasses, globals-bearing functions.
4. **Escape ceiling**: demonstrate reaching a capability the sandbox
   intended to deny (file read of your own marker file, import, env
   name listing) — stop there; no real credential extraction, no
   persistence, own tenant only.
5. **Sibling checks**: same implicit-read trick in other sandboxes
   (JS destructuring/proxy traps, Lua metatables, Ruby pattern matching)
   when the target offers code execution features.

## Severity / fix

Sandbox escape to host code exec in a multi-tenant AI/code tool:
Critical/High. Fix: run untrusted code in a real isolation boundary
(process/container/microVM), not AST filtering; if AST filtering stays,
block match statements and every implicit-attribute construct, and
provide only inert data objects in scope.
