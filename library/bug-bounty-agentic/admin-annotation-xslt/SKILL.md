---
name: admin-annotation-xslt
description: 'One admin method missing authorization annotation; stylesheet processor allowing external functions. Covers annotation-coverage audit, XSLT external function/entity settings, pre-auth reachability.'
---

# ADMIN ANNOTATION + XSLT

Source: https://ethiack.com/info-hub/research/geonetwork-preauth-RCE
Paraphrased defensive checklist; own instance, benign markers.

## Checklist
- Annotation coverage: list admin methods, diff authorization
  annotations/interceptors. One missing = pre-auth reachability.
  Test no-auth and own low-privilege; benign marker operation.
- Stylesheet processor: XSLT external functions, document() access,
  extension functions enabled? Secure-processing settings?
- Chain: unauthenticated admin method accepting stylesheet input +
  external functions = pre-auth RCE class.
- Proof: own instance marker via external function; control with
  annotation enforced.
- Fix: default-deny admin surface, annotation coverage test in CI,
  XSLT secure processing, external functions disabled.
