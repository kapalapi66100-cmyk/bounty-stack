---
name: profile-update-idor
description: 'Profile-update endpoint accepts user_id without ownership check — change admin email, password reset, full takeover. Covers IDOR on account endpoints, email-change verification, own A/B proof.'
---

# PROFILE UPDATE IDOR

Source: https://medium.com/@pankaj_73968/from-idor-to-admin-how-a-simple-id-parameter-led-to-full-platform-takeover-cdc21b989a21
Paraphrased defensive checklist; own A/B accounts only.

## Checklist
- Account/profile/settings endpoints: target user from session or from
  client-supplied `user_id`/`id`?
- A/B: update B's profile/email/role from A's session; state delta +
  negative control.
- Email change without current password / old-address confirmation =
  takeover via password reset; test on own B only.
- Siblings: avatar, prefs, API keys, 2FA, team membership.
- Fix: derive user from session, ownership predicate everywhere,
  re-auth + confirmation for credential changes.
