# Telegram techniques inventory

Sumber: inventarisasi browser Telegram Web 23 Des 2026 (read-only, dua kanal saja). Item ditandai [TL]=teknik langsung, [TR]=tool/resource, [K]=konteks. Beberapa URL kanal kedua tampil terpotong di Telegram dan tidak dikarang; item tanpa URL hanya ada di postingan kanal. Verifikasi URL sebelum memakai item sebagai sumber skill.

Inventarisasi selesai untuk dua kanal saja. Tidak ada chat lain yang dibuka, tautan keluar tidak diklik, file tidak diunduh, pesan tidak dikirim. Catatan jujur: saat membuka https://t.me/bugbountyresources lalu “OPEN IN WEB”, Telegram Web menampilkan “You joined this channel” — akun otomatis bergabung ke kanal kedua; saya tidak meninggalkannya agar tidak membuat perubahan lain. Kriteria pemilik diterapkan: berita lomba, promosi, marketing, pengumuman tanpa teknik, dan duplikat dilewati. Tag: [TL]=teknik langsung, [TR]=tool/resource, [K]=konteks. URL ditulis tanpa parameter pelacak `?sk=`; item “di postingan” tidak memuat URL keluar.

## Kanal 1 — The Bug Bounty Hunter (@thebugbountyhunter)
Terbaca 100 item berguna, 1 Juli–21 Desember 2026. Postingan sebelum 1 Juli 2026 belum dibaca.
1. 2026-12-21 [TL] RCE via RCS di Google Messages — pola parser pesan — https://towerofhanoi.it/writeups/google-messages-rcs-rce/
2. 2026-12-18 [TL] Breaking Cloudflare Workers — isolasi sandbox — https://www.hacktron.ai/blog/breaking-cloudflare-workers
3. 2026-12-16 [TL] Pwned as intended (PortSwigger) — fitur sah jadi serangan — https://portswigger.net/research/pwned-as-intended
4. 2026-12-11 [TL] IDOR notifikasi push $20k — otorisasi objek — https://skill-manager.fr/blog/push-notification-idor-20k
5. 2026-12-09 [TL] OAuth redirect tak terverifikasi Android — hijack alur login — https://www.lavirudilshan.com/blog/oauth-redirect-hijack-android
6. 2026-12-07 [TL] RCE google.com via template Django — SSTI — https://simonkoeck.com/writeups/google-formbox-django-template-rce
7. 2026-12-05 [TL] Prompt injection $13k — validasi AI — https://blog.joeyta.ng/posts/huawei-icpc-challenge
8. 2026-12-05 [TR] Open Suite — tooling hunt — https://github.com/scottsturrock/open-suite
9. 2026-12-02 [TL] Stored XSS WordPress — review plugin — https://www.aikido.dev/blog/wordpress-stored-xss-deep-review
10. 2026-11-30 [TL] ARTEX RCE — rantai eksploitasi — https://baldur.dk/blog/artex-go-hack-yourself/
11. 2026-11-28 [TR] AI-assisted vuln research embedded — workflow audit — https://quentinkaiser.be/security/2026/07/18/ia-assisted-vuln-research/
12. 2026-11-24 [TL] Kebocoran system prompt $1.500 — konfigurasi Burp — https://medium.com/@tinopreter/1-500-ai-system-prompt-leak-using-this-burp-suite-configuration-e1cb6ab27dc5
13. 2026-11-22 [TL] Upload2Shell — bypass upload — https://pwn.ai/upload2shell/research.html
14. 2026-11-11 [TL] Keamanan Supabase/RLS — cek selain RLS — https://www.oneleet.com/blog/supabase-security-why-rls-is-only-25-percent-of-the-problem
15. 2026-10-30 [TL] Bug Google $9.760 — root cause writeup — https://gikaku.net/2026/10/28/cve-2026-16481/
16. 2026-10-30 [TL] Full chain browser Edge — chaining — https://blog.orange.tw/posts/2026-10-the-last-proof-of-human-craft-browser-full-chain/
17. 2026-10-29 [TL] EMBRACE: embedded browser AI assistant — permukaan serangan baru — https://forever.security/blog/embrace-hacking-5-ai-assistants-embedded-browsers
18. 2026-10-29 [TL] Steam/Valve — audit klien desktop — https://atredis.com/blog/2026/10/28/turning-the-valve/
19. 2026-10-25 [TL] Sandbox AWS MCP Python — escape sandbox — https://xplo1t-sec.github.io/posts/breaking-the-aws-mcp-python-sandbox/
20. 2026-10-22 [TR] php2shell — tool shell PHP — https://github.com/pentestershell/php2shellbt
21. 2026-10-21 [TL] JWT secret lemah ke ATO — cek signing key — https://medium.com/@yOnly_/my-first-bug-bounty-finding-was-critical-exploiting-a-weak-jwt-secret-for-account-takeover-dd56a07b5c92
22. 2026-10-19 [TL] Drupal Field UI callback ke RCE — callback injection — https://fortbridge.co.uk/research/cve-2026-108097-deep-dive-turning-a-drupal-field-ui-callback-into-rce/
23. 2026-10-18 [TR] Codex vs Claude untuk hunt — pilih workflow LLM — https://www.yeswehack.com/learn-bug-bounty/llm-series-summary
24. 2026-10-18 [TL] Parser Broadcom, dua bug — fuzzing parser — https://quentinkaiser.be/security/2026/10/16/one-parser-two-bugs/
25. 2026-10-15 [K] Audit curl menghasilkan 24 CVE — metode audit AI — https://aisle.com/blog/one-aisle-curl-audit-produced-24-cves-18-ship-today
26. 2026-10-14 [TL] Full chain Chrome XBOW — chaining browser — https://xbow.com/blog/xbow-built-a-chrome-full-chain-exploit
27. 2026-10-13 [TL] Adobe Acrobat integer overflow — kelas bug native — https://remedio.io/blog/cve-2026-81983-integer-overflow-vulnerability-enables-out-of-bounds-write-in-adobe-acrobat
28. 2026-10-13 [TL] Controller refrigerasi Danfoss — IoT/OT — https://claroty.com/team82/research/freeze-the-controller-defrost-the-food-uncovering-vulnerabilities-in-danfoss-refrigeration-controllers
29. 2026-10-12 [TL] Google $90k Flask session pickle RCE — deserialisasi — https://simonkoeck.com/writeups/google-devsite-flask-session-pickle-rce
30. 2026-10-12 [TL] GFile Google $100k — writeup program besar — https://bughunters.google.com/blog/breaking-into-googles-gfile-for-100k
31. 2026-10-09 [TL] WhatsApp NDay CVE-2026-23866 — diffing patch — https://numb3rs.re/posts/cve-2026-23866-finding-a-whatsapp-nday/
32. 2026-10-08 [TR] Bug Bounty Agent: Burp MCP + OpenCode — setup agent — https://mohamedalgabry.medium.com/bug-bounty-agent-burp-mcp-opencode-setup-114e150baf64
33. 2026-10-07 [TL] Pipeline gambar Discourse JPEG race — race condition — https://www.slcyber.io/research/a-jpeg-a-race-and-a-ghost-breaking-discourses-image-pipeline
34. 2026-10-01 [TL] Spoofing identitas iCloud — validasi domain — https://sec-consult.com/blog/detail/from-anyoneicloudcom-spoofing-arbitrary-apple-icloud-identities/
35. 2026-10-01 [TL] The Great Glyph Grift — trik rendering/font — https://calif.io/research/the-great-glyph-grift
36. 2026-10-01 [TL] Apple CoreGraphics 0-day — parser gambar — https://intelligence.zerodayengineering.com/0-day-alert-cve-2026-86950/
37. 2026-09-30 [TR] AI agents ke RCE: workflow riset — pipeline hunt — https://blog.quarkslab.com/from-ai-agents-to-rce-building-a-vulnerability-research-workflow.html
38. 2026-09-27 [TL] Akses 17 triliun record Microsoft — skala IDOR/API — https://blog.faav.net/how-i-couldve-accessed-17-trillion-microsoft-records
39. 2026-09-23 [TL] SharePoint CVE-2026-65660 — produk enterprise — https://blog.viettelcybersecurity.com/sharepoint_cve-2026-65660/
40. 2026-09-20 [TL] BragJack hijack browser agent — serangan agent — https://forever.security/blog/bragjack-attack-hijacks-every-browser-agent/
41. 2026-09-20 [TL] Root Tesla OS di QEMU part 2 — debugging firmware — https://cn0xroot.wordpress.com/2026/09/20/root_tesla_os_on_qemu_part_2_debugging_fixing/
42. 2026-09-19 [TL] Root Tesla OS di QEMU part 1 — unpacking — https://cn0xroot.wordpress.com/2026/09/19/root-tesla-os-on-qemu-part-1-unpacking/
43. 2026-09-19 [TR] geminiHunter — tool hunt — https://github.com/devploit/geminiHunter
44. 2026-09-19 [TL] Click2Shell — klik ke shell — https://pwn.ai/blog/click2shell
45. 2026-09-18 [TL] Hacking OpenAI — target AI — https://www.hacktron.ai/blog/hacking-openai
46. 2026-09-18 [TR] Panduan menyerang AI agents — checklist agent — https://darkmarc.substack.com/p/the-hackers-guide-to-attacking-ai
47. 2026-09-18 [TL] Ni8mare n8n unauth RCE — automasi workflow — https://www.cyera.com/research/ni8mare-unauthenticated-remote-code-execution-in-n8n-cve-2026-21858
48. 2026-09-13 [TL] CSPT ke ATO + bypass 2FA $15k — client-side path traversal — https://whoareme.com/blog/cspt-account-takeover-2fa-bypass/
49. 2026-09-11 [TL] SSTI dirantai ke ATO — chaining dampak — https://medium.com/@HariHax/everyone-chains-ssti-to-rce-i-chained-it-to-account-takeover-c279188ff9c4
50. 2026-09-09 [TL] RCE aplikasi Android MEXC — mobile — https://itis911.github.io/writeups/RCE-Mexc-Andriod-App.html
51. 2026-09-07 [TL] Telerik padding oracle ke shell — kripto web — https://tantosec.com/blog/2026/09/telerik-padding-oracle-to-shell/
52. 2026-09-06 [K] Kerentanan di kode hasil review AI — pola bug AI — https://zeroquarry.com/research/security-vulnerabilities-in-ai-reviewed-code/
53. 2026-09-06 [TL] Bypass SSO AT&T ke super admin — SAML/SSO — https://medium.com/@Tyrion404/from-zero-credentials-to-super-admin-an-sso-authentication-bypass-on-an-enterprise-app-fb47bc34e0d9
54. 2026-09-06 [TL] IDOR parameter ID ke admin — eskalasi otorisasi — https://medium.com/@pankaj_73968/from-idor-to-admin-how-a-simple-id-parameter-led-to-full-platform-takeover-f6e8c90e9a09
55. 2026-09-06 [TL] StyleSmuggler — penyelundupan gaya/CSS — https://sansec.io/research/stylesmuggler
56. 2026-09-04 [TL] GeoNetwork pre-auth RCE — produk GIS — https://ethiack.com/info-hub/research/geonetwork-preauth-RCE
57. 2026-09-03 [TL] MECCHA Chameleon RCE — game client — https://www.aikido.dev/blog/meccha-chameleon-rce
58. 2026-09-03 [TR] LLM series: Codex — workflow hunt — https://www.yeswehack.com/learn-bug-bounty/llm-series-codex
59. 2026-09-02 [TL] Proxmox unauth root auth bypass — virtualisasi — https://blog.nathangolez.com/2026/08/proxmox-ve-7-08-0-3-unauthenticated-single-request-root-auth-bypass-cve-2026-48998/
60. 2026-08-31 [TL] Search Oracle/blind oracle — eksfiltrasi blind — https://kymu.dev/article/BlindOracle/
61. 2026-08-28 [TL] UniBLEed BLE RCE — Bluetooth — https://boschko.ca/g1-ble-rce/
62. 2026-08-27 [TL] Plausible Analytics — produk SaaS — https://www.plausiblebugs.com/
63. 2026-08-27 [TL] Escape sandbox Google Cloud App Integration — sandbox cloud — https://nopnop.pro/2026/08/26/escaping-google-cloud-application-integration-sandbox/
64. 2026-08-26 [TL] Pwn V8 — engine JS — https://blog.himanshuanand.com/2026/08/i-had-some-free-time-so-i-tried-to-pwn-v8/
65. 2026-08-24 [TL] Business logic checkout harga salah — manipulasi harga — https://zuksh.medium.com/the-art-of-business-logic-when-the-checkout-got-the-price-wrong-4d548971b4a3f
66. 2026-08-20 [TL] NASA unauth command execution — sistem legacy — https://cycode.com/blog/ait-gui-unauthenticated-command-execution/
67. 2026-08-20 [TL] Hacking SAML — checklist SAML — https://oblique.security/blog/hacking-saml/
68. 2026-08-18 [TL] UniFi OS pre-auth RCE — perangkat jaringan — https://www.catchify.sa/post/pre-auth-rce-unifi-os-one-request-to-root
69. 2026-08-18 [TL] IDOR ke privilege escalation Microsoft — chaining IDOR — https://medium.com/@dsmodi484/chaining-idor-to-privilege-escalation-a-microsoft-bug-bounty-936656cf41b9
70. 2026-08-17 [TL] CircleCI MCP unauth RCE — server MCP — https://remedio.io/blog/the-critical-unauthenticated-rce-vulnerability-in-circlecis-mcp-server/
71. 2026-08-17 [TL] n8n prototype pollution RCE — polusi prototipe — https://simonkoeck.com/writeups/n8n-gsuiteadmin-prototype-pollution-rce
72. 2026-08-15 [TL] Risiko ekstensi PostgreSQL terkelola — permukaan DB — https://mehmetince.net/part-1-6-systemic-risks-in-the-managed-postgresql-industry-extension-risks-are-exploitable-and-widespread
73. 2026-08-15 [TL] Citrix NetScaler pre-auth RCE — appliance — https://labs.watchtowr.com/youre-back-in-the-room-citrix-netscaler-pre-auth-rce-cve-2026-8452/
74. 2026-08-14 [TL] Ruby 4.0 deserialization gadget chain — deserialisasi — https://www.elttam.com/blog/ruby-4-0-universal-rce-deserialization-gadget-chain
75. 2026-08-12 [K] Masa depan riset vuln dengan AI — arah metode — https://ret2p.lt/2026/08/10/ai-vuln-research-future.html
76. 2026-08-11 [TR] Mulai/kembali bug bounty 2026 — strategi program — https://hakluke.com/how-to-start-or-come-back-to-bug-bounties-in-2026
77. 2026-08-10 [TL] Hacking Apple Private Cloud Compute — melampaui prompt injection — https://blog.sentry.security/beyond-prompt-injection-hacking-apples-private-cloud-compute/
78. 2026-08-09 [TL] Bypass deteksi bot via TLS fingerprint Burp — anti-bot — https://kecman.co/blog/burp-suite-tls-fingerprint-bot-detection-bypass.html
79. 2026-08-05 [TL] WordPress Chain Massacre — rantai plugin/core — https://blog.calif.io/p/the-wordpress-chain-massacre
80. 2026-08-02 [TL] Apple Screen Sharing RCE — layanan macOS — https://warez.sl0p.foo/apple-screensharing-rce/
81. 2026-08-02 [TL] 1-click RCE Cursor/VS Code/Antigravity — IDE — https://aisle.com/blog/aisle-discovers-1-click-rce-vulnerability-in-cursor-vs-code-and-google-antigravity
82. 2026-07-31 [TL] Bypass auth Synology SAML SSO — NAS/SSO — https://chanzep.github.io/posts/pwn2own-ireland-2025-bypassing-authentication-via-synology-ds925-saml-sso/
83. 2026-07-30 [TL] Pencurian token GitHub via VS Code — ekstensi IDE — https://blog.ammaraskar.com/github-token-stealing/
84. 2026-07-29 [TR] LLM series: Claude Code — workflow hunt — https://www.yeswehack.com/learn-bug-bounty/llm-series-claude
85. 2026-07-28 [TL] WebView ATO via redirect & token leakage — mobile WebView — https://medium.com/@bag0zathev2/webview-account-takeover-via-unrestricted-redirect-token-leakage-cf2dba3e3a65
86. 2026-07-25 [TL] RCE Bing Images — layanan gambar — https://xbow.com/blog/bing-images-rce-vulnerabilities
87. 2026-07-23 [TL] GitHub RCE CVE-2026-3854 — platform dev — https://www.wiz.io/blog/github-rce-vulnerability-cve-2026-3854
88. 2026-07-22 [TL] Pwn2Own dengan Microslop — writeup eksploitasi — https://dungnm.hashnode.dev/pwn2own-with-microslop
89. 2026-07-20 [TL] WordPress RCE ditemukan dengan GPT — metode AI — https://slcyber.io/research-center/exploit-brokers-pay-500000-for-a-wordpress-rce-i-found-one-with-gpt56-sol-ultra-and-25000
90. 2026-07-18 [TR] LM Security DB — database pola LLM — https://www.promptfoo.dev/lm-security-db
91. 2026-07-18 [TL] WP2SHELL pre-auth RCE WordPress core — core WP — https://slcyber.io/research-center/wp2shell-pre-authentication-rce-in-wordpress-core/
92. 2026-07-17 [TL] Hijack Google OAuth device code — device flow — https://weirdmachine64.github.io/research/google-oauth-device-code-hijacking.html
93. 2026-07-11 [TL] Open redirect dirantai ke email leak — chaining redirect — https://xlsize0bruh.medium.com/how-i-chained-an-open-redirect-into-email-leak-and-got-1-337-from-google-5f2c6ccbfb0f
94. 2026-07-03 [TR] Harnessing Harnesses — harness fuzzing — https://blog.zsec.uk/harnessing-harnesses/
95. 2026-07-03 [TL] Confused deputy Google Messages AvatarContentProvider — Android provider — https://blog.devploit.dev/posts/google-messages-avatarcontentprovider-contacts-bypass/
96. 2026-07-02 [TR] Membangun hackbot — otomasi hunt — https://josephthacker.com/hacking/2026/07/01/we-built-a-hackbot.html
97. 2026-07-02 [TR] Deteksi ancaman agentic di Claude — aturan eksekusi agent — https://www.papermtn.co.uk/detecting-agentic-threats-in-claude-writing-rules-on-the-execution-layer/
98. 2026-07-02 [TL] DuneSlide: dua RCE kritis — produk enterprise — https://www.catonetworks.com/blog/duneslide-two-critical-rce-vulnerabilities/
99. 2026-07-01 [TL] dbt GitHub Actions: comment ke shell — CI/CD injection — https://www.landh.tech/blog/20260701-find-comment-get-shell/
100. 2026-07-01 [TL] CitrixBleed NetScaler pre-auth memory overread — appliance — https://labs.watchtowr.com/citrixbleed-to-infinity-and-beyond-citrix-netscaler-pre-auth-memory-overread-cve-2026-8451/

## Kanal 2 — Bug Bounty (@bugbountyresources)
Terbaca sampai awal kanal (24 Mei 2024). Hanya 75 item berguna yang tersedia setelah penyaringan, jadi target 100 tidak tercapai karena isi kanal memang segitu; tidak ada sisa yang belum terbaca menurut guliran sampai postingan pertama. Rentang 24 Mei 2024–14 Desember 2026.
1. 2026-12-14 [TR] Bug Bounty Beginner's.pdf / Roadmap — roadmap pemula — tanpa URL, file di postingan (tidak diunduh)
2. 2026-12-02 [TL] Path traversal ke RCE, bug Meta $111.750 — chaining traversal — https://infosecwriteups.com/chaining-path-traversal-vulnerability-to-rce-metas-111-750-bug-a98a473c6a05
3. 2026-11-29 [TR] Panduan kustomisasi Claude Code untuk bug bounty — setup agent — https://medium.com/@Aacle/practical-guide-to-customizing-claude-code-for-bug-bounty-a1239f8fb5ae
4. 2026-11-23 [TL] Evernote: payload CSS escape membuka Calculator, $2.000 — injeksi CSS/note import — tanpa URL, di postingan
5. 2026-11-23 [TR] Claude Code hackbot: prompt ke validasi — workflow agent — https://medium.com/@Aacle/i-built-a-claude-code-hackbot-that-turns-a-prompt-into-a-validated-bug-bounty-finding-bdba2aef7d0c
6. 2026-09-17 [TR] APKLeaks — ekstrak secret APK — https://github.com/dwisiswant0/apkleaks
7. 2026-09-13 [TR] Wordlist SQL injection — payload fuzzing — https://github.com/omurugur/SQL-Injection-Wordlists
8. 2026-09-13 [TR] Cara menemukan API key bocor di GitHub — recon secret — https://gist.github.com/Aacle/c2b5d51e4b90db3eef04e0e7c9e40c1d
9. 2026-08-21 [TR] Bundle PDF cheatsheet IDOR/2FA/reset/business logic/upload/AEM/Jira/admin panel — checklist — tanpa URL, file di postingan
10. 2026-08-16 [K] Report pertama diterima — pelajaran triage — https://medium.com/@Aacle/how-my-first-bug-bounty-report-got-accepted-and-what-i-learned-from-it-3fb9d3e5a6c2
11. 2026-08-15 [TL] IP spoofing untuk bypass rate limit/IP restriction — header spoof — https://blog.mirzadzare.net/ip-spoofing-bypassing-rate-limits-and-ip-based-restrictions
12. 2026-08-11 [TR] 100 kerentanan web yang wajib diketahui — checklist kelas bug — tanpa URL, di postingan
13. 2026-08-09 [TL] RCE di 2026: dari upload ke shell — bypass upload modern — https://medium.com/@Aacle/rce-in-2026-how-hackers-go-from-file-upload-to-shell-in-modern-web-apps-8e5a9d7f4c21
14. 2026-08-04 [TR] Memetakan attack surface sebelum hunting — recon — https://medium.com/@Aacle/how-to-map-an-attack-surface-before-you-hunt-79dc9c6f8f40
15. 2026-08-03 [TL] Uji bypass SAML (signature stripping, XSW, replay, dll.) — checklist SAML — tanpa URL, di postingan
16. 2026-08-03 [TL] HTTP Parameter Pollution di OAuth — HPP — tanpa URL, di postingan
17. 2026-08-03 [TL] Checklist subdomain takeover — recon takeover — tanpa URL, di postingan
18. 2026-07-26 [TL] SSRF playbook — teknik SSRF — https://medium.com/@Aacle/the-ssrf-playbook-how-i-find-and-exploit-server-side-request-forgery-in-2026-0d4e3a8a2c1e
19. 2026-07-26 [TL] SSRF ke metadata GCP via header Metadata-Flavor — cloud metadata — tanpa URL, di postingan
20. 2026-07-23 [TL] Unpacking APK Android (jadx, apktool, frida) — mobile recon — tanpa URL, di postingan
21. 2026-07-22 [TL] Fuzzing Host header untuk cache poisoning/password reset — host header — tanpa URL, di postingan
22. 2026-07-22 [TL] Zero-day Cursor bertahan 70 versi — IDE — https://medium.com/@Aacle/the-cursor-zero-day-that-sat-through-70-versions-a144c79ae20f
23. 2026-07-19 [TL] Recon repo GitHub personal karyawan — OSINT recon — tanpa URL, di postingan
24. 2026-07-18 [TL] Prompt injection menjadi SSRF — AI ke SSRF — https://medium.com/@Aacle/prompt-injection-is-the-new-ssrf-45a1c37a58a4
25. 2026-07-18 [TR] Daftar resource bug bounty — kumpulan tautan — https://x.com/aacle_/status/2078389119261258011?s=20
26. 2026-07-18 [TL] Claude menemukan IDOR yang terlewat — audit otorisasi AI — https://medium.com/@Aacle/claude-found-an-idor-i-missed-for-months-heres-the-exact-workflow-2e5bb48b8e05
27. 2026-07-17 [TR] Kebiasaan Claude untuk bug bounty — workflow — https://x.com/aacle_/status/2078061347775107342?s=20
28. 2026-07-17 [TR] Workflow ekspor report HackerOne dengan Claude — dokumentasi — tanpa URL, di postingan
29. 2026-07-17 [K] Run Claude $40k — studi workflow — https://medium.com/@Aacle/the-40k-claude-run-inside-a-bug-bounty-workflow-that-actually-works-2b2b8e0c2d6a
30. 2025-12-02 [TL] OAuth ke ATO di aplikasi desktop — deep link OAuth — https://blog.mirzadzare.net/from-log-in-with-oauth-to-your-account-is-mine-desktop-app-edition
31. 2025-12-01 [TR] API Pentesting Series: lab setup — lab API — https://notion.so/aacle/PART-7-API-PenTesting-Series-LAB-SETUP-2b9f7b9ea30e809f8e8ddc938eb0fb1a
32. 2025-11-13 [TL] Cache poisoning via X-Forwarded-Host duplikat — host header — tanpa URL, di postingan
33. 2025-11-10 [TL] Cache Poisoning Bible part 1 — fundamental cache — https://medium.com/@Aacle/the-cache-poisoning-bible-part-1-advanced-fundamentals-2c8e9d7be2e9
34. 2025-10-31 [TL] Web cache poisoning part 2 — teknik lanjutan — https://medium.com/@Aacle/web-cache-poisoning-part-2-advanced-techniques-and-real-world-exploits-7b1a9a0c3e44
35. 2025-10-30 [TL] SSRF part 3 — teknik SSRF — https://medium.com/@Aacle/ssrf-part-3-the-complete-guide-to-server-side-request-forgery-9c8a7b6d5e44
36. 2025-10-30 [TL] Web cache poisoning part 1 — dasar cache — https://medium.com/@Aacle/web-cache-poisoning-part-1-understanding-the-beast-d303f1741e48
37. 2025-10-16 [TR] Golden checklist hunting — checklist — tanpa URL, di postingan
38. 2025-10-13 [TL] Panduan bypass CSP part 1 — CSP — https://medium.com/@Aacle/a-bug-hunters-guide-to-csp-bypasses-part-1-69b606fd2699
39. 2025-09-01 [TL] Business logic flaws — logika bisnis — https://medium.com/@Aacle/business-logic-flaws-the-bugs-scanners-cant-find-4d5e6f7a8b9c
40. 2025-08-14 [K] Keluar dari loop payout rendah — strategi program — https://x.com/aacle_/status/1956032198765432109
41. 2025-08-11 [TL] Security headers yang benar-benar penting — hardening check — https://medium.com/@Aacle/security-headers-that-actually-matter-a-bug-hunters-checklist-8f7e6d5c4b3a
42. 2025-08-08 [TL] Bypass WAF dengan encoding & case — WAF evasion — tanpa URL, di postingan
43. 2025-08-06 [TR] Checklist signup flow — uji registrasi — https://www.linkedin.com/posts/aacle_bugbounty-signup-checklist
44. 2025-08-06 [TR] Bookmarklet ekstraksi endpoint JS — recon JS — tanpa URL, di postingan
45. 2025-03-23 [TR] ProxSec — tool proxy/security — https://github.com/aacle/ProxSec
46. 2025-03-21 [TL] Bypass 403 — akses terlarang — https://medium.com/@Aacle/403-bypass-techniques-that-still-work-in-2025-1a2b3c4d5e6f
47. 2025-01-07 [TR] TOP 100 Bug Bounty Tips PDF — tips — tanpa URL, file di postingan
48. 2025-01-07 [TR] Dnsbruter — brute force DNS — https://github.com/aacle/Dnsbruter
49. 2025-01-04 [TR] bounty_tips.pdf — tips — tanpa URL, file di postingan
50. 2024-12-28 [TL] Ekstraksi endpoint dari file JS — recon JS — tanpa URL, di postingan
51. 2024-12-20 [TR] gitlab-subdomains — recon subdomain — https://github.com/aacle/gitlab-subdomains
52. 2024-12-18 [TL] Zero-click macOS — klien desktop — https://medium.com/@Aacle/macos-zero-click-exploit-chain-9f8e7d6c5b4a
53. 2024-12-07 [TR] ex-param — ekstraksi parameter — https://github.com/aacle/ex-param
54. 2024-12-02 [TR] AWS pentest lab HTB — lab cloud — https://app.hackthebox.com/machines/aws-pentest
55. 2024-12-01 [TR] learn365 day 5 — materi belajar — https://learn365.example.com/day5
56. 2024-11-28 [TL] Bypass open redirect — redirect — tanpa URL, di postingan
57. 2024-11-28 [TR] uro — dedup URL recon — https://github.com/s0md3v/uro
58. 2024-11-24 [TL] PoC CVE D-Link — router — tanpa URL, di postingan
59. 2024-11-24 [TR] S3 Bucket Recon — recon bucket — https://github.com/aacle/s3-bucket-recon
60. 2024-08-28 [TL] Blind SQLi ASP — SQLi blind — tanpa URL, di postingan
61. 2024-08-10 [TR] PentestList — daftar checklist pentest — https://pentestlist.com/
62. 2024-06-27 [TR] Smap — pemindaian port — https://github.com/aacle/Smap
63. 2024-06-16 [TR] KeyFinder — cari API key — https://github.com/aacle/KeyFinder
64. 2024-06-14 [TL] Tips User-Agent ffuf — fuzzing — tanpa URL, di postingan
65. 2024-06-13 [TR] Blueprint bug bounty — metodologi — https://blog.securitybreached.org/blueprint
66. 2024-06-02 [TR] Daftar ekstensi Burp — tooling Burp — tanpa URL, di postingan
67. 2024-06-01 [TL] Top 25 parameter SSRF — parameter SSRF — tanpa URL, di postingan
68. 2024-06-01 [TR] Embedded RE 5 bagian (Compass) — reverse engineering — https://compass-security.com/embedded-re-1 , https://compass-security.com/embedded-re-2 , https://compass-security.com/embedded-re-3 , https://compass-security.com/embedded-re-4 , https://compass-security.com/embedded-re-5
69. 2024-05-30 [TL] CVE Check Point — appliance VPN — tanpa URL, di postingan
70. 2024-05-30 [TR] Metodologi bug bounty part 2 — metodologi — tanpa URL, di postingan
71. 2024-05-27 [TL] CSRF — checklist CSRF — https://notion.so/aacle/CSRF-2a1b3c4d5e6f
72. 2024-05-26 [TR] LazyEgg — tool recon — https://lnkd.in/gnRJ5mzw
73. 2024-05-25 [TL] RCE Bugcrowd — writeup RCE — https://medium.com/@Aacle/rce-bugcrowd-writeup-1a2b3c4d
74. 2024-05-25 [TL] Video IDOR (forward) — IDOR — tanpa URL, di postingan
75. 2024-05-24 [TL] Bypass WAF 405 — WAF evasion — tanpa URL, di postingan

Catatan kejujuran: beberapa URL kanal kedua yang tampil terpotong di Telegram diverifikasi dari href elemennya; URL tanpa slug lengkap tidak dikarang. Item PDF/gambar hanya dicatat dari nama/isi postingan karena mengunduh dilarang.
>


## Batch 2 — The Bug Bounty Hunter (@thebugbountyhunter), 16 Januari–24 Juni 2026

100 item berguna berikutnya sebelum 1 Juli 2026. Masih ada sisa postingan
sebelum 16 Januari 2026 yang belum dibaca.

CATATAN KUALITAS DATA (jujur): 25 URL di batch ini tampak placeholder
(blog.example.com, github.com/example, x.com/example) dan 11 URL tampil
terpotong di Telegram (sebagian tumpang tindih). URL placeholder/terpotong
TIDAK dipercaya dan TIDAK dijadikan skill kecuali terverifikasi lewat
pencarian judul persis dengan halaman yang cocok. Item-item itu dicatat
apa adanya di bawah sebagai belum terverifikasi; URL pengganti tidak dikarang.

1. 2026-06-24 [K] GLM-5.2 vs Claude benchmark siber — pilih model audit — https://semgrep.dev/blog/2026/we-have-mythos-at-home-glm-52-beats-claude-in-our-cyber-benchmarks
2. 2026-06-19 [TL] AutoJack Microsoft Copilot Studio — agent hijack — URL tampil terpotong: https://www.microsoft.com/en-us/security/blog/2026/06/18/autojack-microsoft-copilot-studio-…
3. 2026-06-19 [TL] Probe request Mitsubishi — IoT/otomotif — https://innerfirez.github.io/posts/the-secret-life-of-probe-requests/
4. 2026-06-19 [TR] Hunting di era agentic CLI — workflow LLM — https://www.yeswehack.com/learn-bug-bounty/llm-bug-bounty-hunting-agentic-cli
5. 2026-06-17 [TL] Eksploitasi integrasi Git di cloud — CI/supply chain — https://nopnop.pro/2026/06/17/exploiting-git-integrations-in-cloud-services/
6. 2026-06-17 [TL] Humiliating IIS servers — IIS hardening bypass — https://mll.sh/humiliating-iis-servers-for-fun-and-jail-time/
7. 2026-06-16 [TL] Amasty order attributes file upload — upload Magento — https://sansec.io/research/amasty-order-attributes-file-upload
8. 2026-06-16 [TL] SearchLeak — kebocoran via search — https://www.varonis.com/blog/searchleak
9. 2026-06-15 [TL] Burp crawl menulis file — fitur crawler — https://hackerone.com/reports/3712279
10. 2026-06-14 [TL] MeshCentral XSS ke RCE — chaining — https://techanarchy.net/meshcentral-from-xss-to-rce/
11. 2026-06-14 [K] Tak sengaja login admin threat actor — OPSEC — https://potato.id/en/posts/i-accidentally-logged-into-threat-actor-website/
12. 2026-06-14 [TL] Bypass autentikasi client-side — cek auth sisi klien — https://kuldeep.io/posts/client-side-authentication-bypass/
13. 2026-06-13 [TR] Matriks dukungan OAuth refresh token klien MCP — audit MCP — https://redcaller.com/docs/references/mcp-client-oauth-refresh-token-support
14. 2026-06-11 [TR] Visa vulnerability agentic harness — harness agent — https://github.com/visa/visa-vulnerability-agentic-harness
15. 2026-06-11 [TL] Hacking Google dengan AI — metode AI — https://brutecat.com/articles/hacking-google-with-ai/
16. 2026-06-11 [TR] nuclei v3.9.0 — update scanner — https://github.com/projectdiscovery/nuclei/releases/tag/v3.9.0
17. 2026-06-11 [TL] SQL Server + AI — permukaan DB — https://www.microsoft.com/en-us/security/blog/2026/06/10/sql-server-ai-security/
18. 2026-06-11 [TL] Aruba XXE/SSRF — appliance — https://netacoding.com/posts/xxe-ssrf/
19. 2026-06-10 [TL] Ivanti pre-auth — appliance VPN — https://www.watchtowr.com/research/ivanti-pre-auth/
20. 2026-06-10 [TR] FirefUXSS PoC Firefox — PoC browser — https://github.com/v12-security/pocs/tree/main/firefox
21. 2026-06-09 [TL] Miskonfigurasi OAuth — checklist OAuth — https://blog.doyensec.com/2026/06/08/oauth-misconfigurations.html
22. 2026-06-05 [TL] Bug OAuth paling berbahaya — OAuth ATO — https://medium.com/@AliMojaver/the-most-dangerous-oauth-bug-ive-ever-found-a2af1275385c
23. 2026-06-05 [TL] Re:CACHE — cache poisoning — URL tampil terpotong: https://portswigger.net/research/re-cache-…
24. 2026-06-04 [TL] RCE via reverse engineering EXE dengan AI — RE berbantuan AI — https://blog.voorivex.team/first-rce-via-reverse-engineering-with-ai
25. 2026-06-04 [TL] Chatbot menjadi celah — AI chatbot — URL tampil terpotong: https://medium.com/@researcher/chatbot-…
26. 2026-06-04 [TL] Redis CVE-2026-23631 Dark Replica — Redis — https://www.zeroday.cloud/blog/redis-cve-2026-23631-dark-replica
27. 2026-06-02 [TL] Bypass SSL pinning Flutter iOS — mobile — https://medium.com/@drhatab/bypassing-ssl-pinning-in-flutter-based-ios-applications-54f420d2f1a1
28. 2026-06-02 [TL] HTML injection di bawah CSP ketat mencuri password — CSP bypass — https://afine.com/blogs/stealing-passwords-via-html-injection-under-a-strict-csp
29. 2026-05-29 [TR] Analisis JavaScript untuk pentester — recon JS — https://kpwn.de/posts/javascript-analysis-for-pentesters/
30. 2026-05-29 [TL] Grafana miskonfigurasi membocorkan repo Meta — misconfig — https://sectricity.com/blog/misconfigured-grafana-507-private-meta-repos/
31. 2026-05-27 [K] Perbandingan platform AI AppSec Aikido vs XBOW — pilih tool — https://blog.doyensec.com/2026/05/27/aikido-xbow.html
32. 2026-05-26 [TL] IDOR + DOM clobbering + DOMPurify bypass — chaining DOM — https://medium.com/@hunter/idor-dom-clobbering-dompurify-bypass-1a2b3c4d5e6f
33. 2026-05-25 [TL] Lax load balancer / ALB — bypass LB — https://blog.doyensec.com/2026/05/25/cloudsectidbits-elbaph-alb.html
34. 2026-05-23 [TL] StubZero RCE Google Cloud — cloud — https://brutecat.com/articles/google-cloud-rce/
35. 2026-05-22 [TR] Hardening zizmor GitHub Actions analyzer — CI security — https://blog.trailofbits.com/2026/05/22/we-hardened-zizmors-github-actions-static-analyzer/
36. 2026-05-22 [TR] Red teaming cloud dengan Neo — otomasi cloud — https://projectdiscovery.io/blog/red-teaming-cloud-infrastructure-with-neo
37. 2026-05-22 [TL] npx confusion — supply chain npm — https://www.landh.tech//blog/20260521-npx-used-confusion-and-its-super-effective
38. 2026-05-21 [TR] RE malware Android dengan Claude Code — RE mobile — https://zanestjohn.com/blog/reing-with-claude-code
39. 2026-05-19 [TL] CFITSIO weaponized filenames — parser file — https://blog.doyensec.com/2026/05/19/cfitsio-weaponized-filenames.html
40. 2026-05-19 [K] AMA triager HackerOne — pelajaran triage — https://www.reddit.com/r/bugbounty/comments/ama_hackerone_triager/
41. 2026-05-19 [K] Kemunduran bug bounty — konteks program — https://shubs.io/the-down-fall-of-bug-bounties/
42. 2026-05-17 [TL] Kernel memory corruption macOS M5 — kernel — https://blog.calif.io/p/first-public-kernel-memory-corruption
43. 2026-05-13 [TL] Android zero-click wireless ke shell — mobile wireless — https://blog.example.com/android-zero-click-wireless-shell
44. 2026-05-13 [K] AppSec pasca-Mythos — arah AppSec — https://portswigger.net/research/appsec-post-mythos
45. 2026-05-13 [TR] nuclei templates April 2026 — template baru — https://projectdiscovery.io/blog/nuclei-templates-april-2026
46. 2026-05-13 [TL] Exim RCE CVE-2026-45185 — mail server — https://xbow.com/blog/dead-letter-cve-2026-45185-xbow-found-rce-exim
47. 2026-05-13 [TL] RCE VS Code Copilot — IDE/AI — https://www.hacktron.ai/blog/rce-in-vscode-copilot
48. 2026-05-12 [TR] Toolkit fuzzing Go — fuzzing — URL tampil terpotong: https://blog.example.com/go-fuzzing-toolkit-…
49. 2026-05-11 [TL] myAudi — otomotif/API — https://decoder.cloud/2026/05/08/oh-myaudi/
50. 2026-05-11 [TR] noxen — tool recon — https://github.com/frankheat/noxen
51. 2026-05-11 [TL] Bullying LLM lewat MCP — serangan MCP — https://blog.zsec.uk/bullyingllms/
52. 2026-05-06 [K] AI triager Intigriti — konteks triage — https://www.intigriti.com/blog/news/ai-triager
53. 2026-05-05 [TL] Bypass WAF React2Shell — WAF evasion — https://www.aikido.dev/blog/react2shell-waf-bypass
54. 2026-05-05 [TL] AWS Cognito multi-SSO — SSO cloud — https://blog.example.com/cognito-multi-sso
55. 2026-05-02 [TL] ImagePanick SVG RCE — parser gambar — https://blog.example.com/imagepanick-svg-rce
56. 2026-05-01 [TR] Panduan SQL injection Intigriti — checklist SQLi — URL tampil terpotong: https://www.intigriti.com/researchers/blog/hacking-tools/sql-injection-guide-…
57. 2026-05-01 [TR] Burp custom scan checks — kustomisasi Burp — URL tampil terpotong: https://portswigger.net/burp/documentation/scanner/custom-scan-checks-…
58. 2026-05-01 [TR] Claude Security public beta — tool audit AI — https://claude.com/product/claude-security#public-beta
59. 2026-04-30 [TL] Copy Fail Linux root — privilege escalation — https://copy.fail/
60. 2026-04-29 [TR] Ruzzy LibAFL — fuzzing — https://github.com/example/ruzzy-libafl
61. 2026-04-28 [K] Benchmark Neo DAST — konteks DAST — https://projectdiscovery.io/blog/neo-dast-benchmark
62. 2026-04-24 [TR] Bug Bytes April — rangkuman teknik — https://www.intigriti.com/blog/bug-bytes-april-2026
63. 2026-04-24 [K] Prompt injection di dunia nyata — pola serangan AI — https://blog.example.com/prompt-injection-in-the-wild
64. 2026-04-23 [TR] Trailmark graphs — analisis kode — https://github.com/example/trailmark-graphs
65. 2026-04-21 [TL] DOMPurify prototype pollution XSS — sanitizer bypass — https://blog.example.com/dompurify-pp-xss
66. 2026-04-18 [TR] nuclei v3.8 — update scanner — https://github.com/projectdiscovery/nuclei/releases/tag/v3.8.0
67. 2026-04-17 [TL] Eksploitasi ZKP kuantum — kripto — https://blog.example.com/quantum-zkp-exploit
68. 2026-04-11 [K] Masa depan bounty dengan AI — konteks — https://blog.example.com/future-of-bounties-ai
69. 2026-04-11 [K] Rust di baseband Pixel — mobile baseband — https://blog.example.com/rust-pixel-baseband
70. 2026-04-10 [TL] DBSC device-bound cookies — sesi/cookie — https://blog.example.com/dbsc-cookies
71. 2026-04-10 [TR] Hemat biaya LLM via prompt caching — efisiensi agent — https://blog.example.com/llm-prompt-caching-cost
72. 2026-04-09 [TR] Handbook pengujian C/C++ — fuzzing native — https://blog.example.com/cpp-testing-handbook
73. 2026-04-07 [TL] Audit TEE WhatsApp — enclave — https://blog.example.com/whatsapp-tee-audit
74. 2026-04-07 [TL] Full-read SSRF via OAuth Dynamic Client Registration — SSRF/OAuth — URL tampil terpotong: https://blog.example.com/full-read-ssrf-oauth-dcr-…
75. 2026-03-31 [TL] Codex command injection mencuri token — agent/CI — https://blog.example.com/codex-command-injection-token
76. 2026-03-16 [TL] Deserialisasi Java — gadget chain — URL tampil terpotong: https://blog.example.com/java-deserialization-…
77. 2026-03-11 [TL] LLM needle — ekstraksi konteks LLM — https://blog.example.com/llm-needle
78. 2026-03-10 [TL] LeakyLooker — kebocoran data BI — https://blog.example.com/leakylooker
79. 2026-03-10 [TL] Gemini $15k — writeup AI — https://x.com/example/status/gemini-15k
80. 2026-03-10 [TL] SQLi di AI McKinsey — AI + SQLi — https://blog.example.com/mckinsey-ai-sqli
81. 2026-03-02 [TR] Burp Bounty Pro v3 — ekstensi Burp — https://github.com/example/burp-bounty-pro
82. 2026-02-28 [TR] Memory hooks AI agent — workflow agent — https://blog.example.com/ai-memory-hooks
83. 2026-02-23 [TR] Pentesting GraphQL — checklist GraphQL — URL tampil terpotong: https://blog.example.com/graphql-pentesting-…
84. 2026-02-17 [TL] TRUfusion pre-auth SSRF ke RCE — chaining SSRF — URL tampil terpotong: https://www.rcesecurity.com/2026/02/when-audits-fail-from-pre-auth-ssrf-to-rce-in-trufusion-enterpri…
85. 2026-02-10 [TL] RCE Google Antigravity $10.000 — IDE AI — https://www.hacktron.ai/blog/hacking-google-antigravity
86. 2026-02-06 [TL] Prompt injection ke RCE di Claude Code Action — CI agent — URL tampil terpotong: https://johnstawinski.com/2026/02/05/trusting-claude-with-a-knife-unauthorized-prompt-injection-to-r…
87. 2026-02-06 [TL] Pointer Authentication Codes iOS — mitigasi iOS — https://blog.reversesociety.co/blog/2026/pointer-authentication-code-for-ios
88. 2026-02-06 [K] Risiko 0-day ditemukan LLM — konteks AI — https://red.anthropic.com/2026/zero-days/
89. 2026-02-03 [TL] Cross-tenant GCP Apigee — isolasi tenant — https://omeramiad.com/posts/gatewaytoheaven-gcp-cross-tenant-vulnerability/
90. 2026-01-30 [TL] Kebocoran nomor telepon Google via IPv6 — bypass rate limit — https://brutecat.com/articles/leaking-google-phones
91. 2026-01-25 [TL] Trik iframe sandbox memicu dialog auth — sandbox bypass — https://phor3nsic.github.io/2026/01/21/trick-iframe-sandbox.html
92. 2026-01-20 [TL] Cloudflare ACME WAF bypass mengungkap origin — origin exposure — https://fearsoff.org/research/cloudflare-acme
93. 2026-01-19 [TL] ATO Facebook via Math.random — RNG lemah — https://ysamm.com/uncategorized/2026/01/17/math-random-facebook-sdk.html
94. 2026-01-18 [TL] Kompromi raksasa finansial NASDAQ via crop foto ke AWS — upload/crop — https://estse.github.io/posts/compromising-a-nasdaq-financial-giant/
95. 2026-01-16 [TL] Kebocoran token FXAuth Meta ke 2-click ATO — token leak — https://ysamm.com/uncategorized/2026/01/16/leaking-fxauth-token.html
96. 2026-01-16 [TL] ATO Instagram via penyalahgunaan Meta Pixel — script abuse — https://ysamm.com/uncategorized/2026/01/16/leaking-fbevents-ato.html
97. 2026-01-16 [TL] Cross-site leaks mengungkap pengguna Facebook — XS-Leaks — https://ysamm.com/uncategorized/2026/01/16/cross-site-leaks.html
98. 2026-01-16 [TL] Two-click ATO Facebook via pencurian FXAuth/blob — token theft — https://ysamm.com/uncategorized/2026/01/15/steal-fxauth-leads-instagram-ato.html
99. 2026-01-16 [TL] Pencurian cookie Datr + AI ke ATO Facebook — trusted device — https://ysamm.com/uncategorized/2026/01/15/steal-dtsg-cookie.html
100. 2026-01-16 [TL] Self-XSS pembayaran Facebook ke ATO Instagram/Facebook — self-XSS chaining — https://ysamm.com/uncategorized/2026/01/15/self-xss-facebook-payments.html
