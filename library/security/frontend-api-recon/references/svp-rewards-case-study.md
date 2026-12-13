# SVP Rewards Case Study

Verified findings from `rewards.svpstars.com` and related faucet/docs recon.

## Auth
- Endpoint: `POST /api/v1/auth/login`
- Body: `{"address":"0x...","signature":"0x...","inviteCode":"LA96ZVM7"}`
- Token key: `data.token` (JWT, length ~140)
- Header: `Authorization: Bearer <token>`

## Verified Real Endpoints
- `GET /api/v1/me` → 200 with auth, 401 without
- `GET /api/v1/tasks` → 200 without auth; 200 with auth
- `GET /api/v1/leaderboard?period=all` → 200
- `POST /api/v1/tasks/:id/start` → 200 with auth
- `POST /api/v1/tasks/:id/claim` → returns `{"code":1004,"message":"invalid transaction hash"}` when txHash is wrong/missing
- `GET /api/v1/points/history` → 200 with auth

## Endpoints That Return 404
- `/quest/*`, `/tasks/*/start` variants other than `:id/start`, `/user/*`, `/points/*` variants other than history, `/claim`, `/rewards/*`, `/daily`, `/weekly`, `/onchain`, `/faucet`, `/verify`

## Task Categories
- `daily`: faucet_claim (id 5), checkin (id 6), quiz (id 12)
- `newbie`: bind_x (1), x_follow (2), tg_join (3), discord_join (4)
- `weekly`: tweet (13), invite_check (14), onchain_tx_count (15)
- `special`: contract_deploy (7)

## Claim Requirement
- `POST /tasks/:id/claim` requires a valid-looking tx hash for onchain tasks like faucet_claim
- Server validates tx hash; invalid/missing returns code 1004

## LocalStorage Key
- `localStorage.setItem('user', t)` for token, not generic 'token'
- 401 clears localStorage user token per JS bundle

## Faucet Chain
- SVPChain Testnet chain ID: 2517
- RPC: `https://svp-dataseed1-testnet.svpchain.org`
- Faucet contract: `0x8b52753dCbad46925821F02B7B7d90BAd8804bfE`
- Faucet web UI: `https://www.svpchain.org/faucet` or `https://faucet.svpchain.org`
- Docs: `https://svpchain.gitbook.io/svpchain-docs/get-started/faucet-testnet.md`

## Deploy Reference
- Docs: `https://svpchain.gitbook.io/svpchain-docs/build/deploy-a-contract.md`
- Remix workflow: add SVP Testnet to MetaMask, then deploy from Remix using Injected Provider
- Gas: min 2 Gwei

## Browser Automation Caveat
- `browser_navigate` timed out repeatedly against faucet/rewards pages
- Playwright worked for login+task enumeration, but browser-side capture only showed public endpoints
- Most reliable path: reproduce auth via Python, then hit endpoints directly
