---
name: supabase-deep-audit
description: 'Supabase deep audit — RLS is only ~25% of the problem: open signup at /auth/v1/signup makes authenticated != authorized, non-public schemas, column-level grants, per-operation policies (select vs insert/update/delete), storage bucket policies, share-token tables listable, service-role key exposure. Covers anon vs authenticated role testing with own accounts and negative controls.'
---

# SUPABASE DEEP AUDIT

Source: https://www.oneleet.com/blog/supabase-security-why-rls-is-only-25-percent-of-the-problem
Paraphrased method below.

## Core idea

Teams enable Row Level Security and stop. Most real exposure sits around
RLS: who can become "authenticated", what that role can reach beyond the
policies people remember writing.

## Checklist

1. **Open signup**: `POST /auth/v1/signup` with your own email. If anyone
   can register, every policy written for `authenticated` is effectively
   public. Authenticated ≠ authorized — test everything below as a fresh
   self-registered user, not just as `anon`.
2. **Per-operation policies**: RLS policies are per command. A table with a
   tight SELECT policy may have permissive/absent INSERT, UPDATE, DELETE
   policies (or `USING (true)` left from development). Test each verb
   against your own rows, then a second own account's rows.
3. **Non-public schemas**: PostgREST exposes schemas beyond `public` when
   configured (`Accept-Profile` / `Content-Profile` headers). Enumerate
   exposed schemas; internal/admin tables often live there without RLS.
4. **Column-level grants**: table-level RLS can hide rows while column
   grants leak sensitive columns (tokens, emails, internal flags) via
   `select=col` on rows you can see — and vice versa. Test column by
   column on your own data.
5. **Share-token tables**: invite/share links stored in a table readable
   by authenticated users = listable tokens = access to everyone's shared
   resources. Check token tables, expiry, and whether listing is possible
   with your fresh account.
6. **Storage buckets**: public vs private, bucket policies per operation,
   signed-URL lifetime, path enumeration of your own uploads.
7. **Keys**: anon key in frontend is expected; **service-role key anywhere
   client-side is critical** (bypasses RLS entirely). Check JS bundles,
   mobile apps, repos. Report presence, never use it beyond proving it
   is a service-role key (decode the JWT role claim).

## Proof / severity

Two own accounts A/B, state delta + negative control (anon denied,
A denied on B's rows where policy is correct). Cross-tenant read/write as
fresh signup: High. Share-token listing: High. Column leak of tokens:
High. Fix: disable open signup or gate authenticated policies on real
authorization, per-operation policies, schema exposure review, column
grants, token table locked to service role.
