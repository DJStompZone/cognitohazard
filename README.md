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

- Pseudonymous browser-install player bootstrap
- Persistent resources: Attention, Belief, Hosts, Reach, Gems, Virality, Resistance
- Idle generator bars with upgrade costs
- Normal gameplay Gem milestones
- Referral codes and referral links
- Referral edge tracking and milestone rewards
- Cosmetic-only Gem shop
- Mutation purchases with Belief
- Leaderboard
- Dockerized Postgres + Redis + backend + frontend

## Referral mechanics

The frontend generates a random `install_id` and stores it in localStorage. The backend hashes that value before storing it as a `DeviceInstall`. This is enough for local MVP behavior and duplicate-install sanity checks.

It is not production fraud prevention. Real launch-grade referral validation needs account auth, abuse scoring, device/platform attestation where appropriate, rate limits, event delays, and human-friendly appeal flows. Otherwise the fraud goblins will eat your lunch and ask for dessert.

## API shape

All write endpoints accept JSON.

- `POST /api/bootstrap/`
  - `{ "install_id": "...", "referral_code": "OPTIONAL", "handle": "OPTIONAL" }`
- `POST /api/state/`
  - `{ "player_id": "uuid" }`
- `POST /api/upgrade/`
  - `{ "player_id": "uuid", "code": "whisper" }`
- `POST /api/mutate/`
  - `{ "player_id": "uuid", "mutation": "irony_shield" }`
- `POST /api/buy/`
  - `{ "player_id": "uuid", "sku": "glitter-brain-worm" }`
- `POST /api/rename/`
  - `{ "player_id": "uuid", "handle": "DJ", "strain_name": "The Idea That Eats" }`
- `GET /api/leaderboard/`

## Production TODOs

- Real auth
- CSRF/session strategy or token auth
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
