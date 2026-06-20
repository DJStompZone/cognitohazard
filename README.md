# Cognitohazard 😈

A playable MVP for a cosmetic-only, referral-fueled idle incremental web game.

Premise: you are a sentient idea trying to spread through humanity. Fill bars, earn Attention, convert Hosts, mutate your strain, earn cosmetic Gems through normal gameplay and verified-ish referrals, and buy useless-but-delicious drip for the brain worm.

## Stack

- Django 5.2 + Django REST Framework API
- PostgreSQL for persistence
- Redis for cache/rate-limit-ready plumbing
- Vue 3 + Vite frontend
- Docker Compose for local development

## First run

Generate local runtime config and development secrets:

```bash
python scripts/init_local_env.py
```

Or, if `make` is available:

```bash
make init
```

Then start the stack:

```bash
docker compose up --build
```

Open:

- Frontend: http://localhost:5173
- Backend API health: http://localhost:8000/api/health/
- Django admin: http://localhost:8000/admin/

Create an admin user:

```bash
docker compose exec backend python manage.py createsuperuser
```

Run tests:

```bash
docker compose exec backend python manage.py test
```

Reset local data:

```bash
docker compose down -v
```

## Local config and secrets

`local.env` contains non-secret local runtime config. It is intentionally ignored by Git.

Secret values live in text files under `secrets/` and are mounted into the containers as Docker Compose secrets:

- `secrets/django_secret_key.txt`
- `secrets/postgres_password.txt`

The committed `.example` files are placeholders only. Run `python scripts/init_local_env.py` to create real local files.

Docker Compose secrets are good local hygiene, not magic encryption pixie dust. For production, use your host/platform secret manager and rotate values like an adult.

## Frontend dependency notes

The frontend Dockerfile uses Node 22 LTS and `npm ci` against the committed lockfile. This avoids the flaky `npm install` path and avoids letting `latest` silently move the floor out from under Docker builds.

If Docker still gets weird after changing frontend dependencies, rebuild without cache:

```bash
docker compose build --no-cache frontend
```

If npm itself faceplants with `Exit handler never called!`, it is almost certainly npm/runtime weirdness rather than app code. This project pins frontend package versions and uses `npm ci` to keep that particular clown car parked.

## MVP features

- Django User account registration/login/logout with DRF token auth
- Authenticated, user-owned player game state
- Persistent resources: Attention, Belief, Hosts, Reach, Gems, Virality, Resistance
- Economy loop: Attention unlocks/grows Belief generation, Belief buys Virality, and Attention + Belief convert into Hosts
- Hosts increase server-side simulated production speed without increasing frontend polling frequency
- Idle generator bars with Attention or Belief outputs and upgrade costs
- One-time gameplay/referral/daily Gem milestones
- Referral codes and referral links
- Referral edge tracking and milestone rewards
- Cosmetic-only Gem shop
- Mutation purchases with Belief
- Leaderboard
- Dockerized Postgres + Redis + backend + frontend

## Economy loop

- **Attention**: “Humans have noticed the thought.” Early spread vectors generate it. It buys generator upgrades, including Belief-producing vectors.
- **Belief**: “Humans are now repeating the thought unprompted.” Belief-producing vectors generate it after being unlocked/upgraded with Attention. Belief buys Virality mutations that multiply Attention generation.
- **Hosts**: “Humans carrying the infection.” Hosts are created by spending Attention + Belief through host conversion. Hosts increase a server-side simulated speed multiplier; the frontend polling cadence does not increase with Hosts.
- **Gems**: “Condensed friendship residue. Cosmetic only. Legally useless.” Gems come only from one-time milestones, referrals, daily/event rewards, and are spent only on cosmetics.

Host conversion starts at 100 Attention + 10 Belief for 1 Host. Host speed uses `1 + log10(hosts + 1) * host_efficiency`, with `host_efficiency` starting at `0.25`.

## Authentication and referral mechanics

Users register and log in with Django's built-in `User` model. The API returns a DRF token, and the Vue MVP stores it in `localStorage` as `cognitohazard.authToken`; every player-specific request sends `Authorization: Token <token>`. This is pragmatic for local MVP development, but it is **not production-hardened**. A production sprint should revisit XSS hardening, token rotation, rate limiting, MFA/password reset, and session/CSRF tradeoffs.

Registration can include a referral code manually or through `?ref=CODE` in the frontend URL. Valid referral registration creates a capped direct referral edge and grants cosmetic-only Gems to both accounts. Invalid referral codes reject registration so users get clear feedback. Self-referral is prevented by account ownership and duplicate username validation.

Legacy anonymous `DeviceInstall` rows/models are retained only as a safe migration/deprecation path; active gameplay no longer accepts browser install IDs or frontend-supplied player IDs.

## API shape

All write endpoints accept JSON. Player-specific endpoints require `Authorization: Token <token>` and derive the Player from `request.user`; the frontend must not send or trust `player_id`.

- `POST /api/auth/register/`
  - `{ "username": "alice", "email": "optional@example.test", "password": "min-8-chars", "referral_code": "OPTIONAL", "handle": "OPTIONAL" }`
- `POST /api/auth/login/`
  - `{ "username": "alice", "password": "min-8-chars" }`
- `POST /api/auth/logout/`
- `GET /api/auth/me/`
- `GET /api/game/state/`
- `POST /api/game/tick/`
- `POST /api/game/convert-hosts/`
- `POST /api/game/host-conversion/upgrade/`
- `POST /api/game/host-efficiency/upgrade/`
- `POST /api/upgrade/`
  - `{ "code": "whisper" }`
- `POST /api/mutate/`
  - `{ "mutation": "irony_shield" }`
- `POST /api/buy/`
  - `{ "sku": "glitter-brain-worm" }`
- `POST /api/rename/`
  - `{ "handle": "DJ", "strain_name": "The Idea That Eats" }`
- `GET /api/leaderboard/` is public

## Production TODOs

- Production-grade auth hardening and password reset flows
- CSRF/session strategy review or stronger token lifecycle
- Deployment-grade static serving or reverse proxy
- API throttling
- Referral abuse scoring
- Contact import avoidance / manual share only
- Real analytics events
- Async jobs for season resets and event payouts
- Better economy balancing
- E2E tests
- Accessibility pass

## Notes

Gems are cosmetic-only and cannot be bought. The joke is evil. The implementation should not be.
