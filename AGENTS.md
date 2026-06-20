You are working on an existing project called `Cognitohazard 😈`.

It is currently a Dockerized Django + DRF backend and Vue 3 + Vite frontend web app. The current app renders a good-looking shell/header but is not yet a fully playable game. Your job is to turn it into a working MVP idle/bar-filler incremental game with auth, player accounts, persistent game state, Gems, generators, upgrades, referrals, cosmetics, and a usable UI.

Do not rewrite the whole project from scratch unless the existing structure is genuinely broken. Inspect the current code first, preserve what works, and apply focused edits in place.

## Product concept

`Cognitohazard 😈` is an idle incremental web game where the player is a sentient mind virus spreading through humanity.

The player fills bars, generates resources, infects hosts, mutates spread vectors, earns cosmetic-only Gems, and can transmit referral links to bring in new players. The tone should be darkly funny, satirical, and self-aware, but the actual UX should be clean and playable.

Core fantasy:

> You are an unlicensed thought spreading through the human species. Generate Attention. Convert Belief. Infect Hosts. Mutate your strain. Earn cosmetic Gems through play and transmissions. Legally not a cult.

## Hard requirements

### 1. Keep the stack sane

Use the existing stack unless impossible:

* Backend: Django + Django REST Framework
* Frontend: Vue 3 + Vite
* Database: Postgres
* Cache: Redis
* Runtime: Docker Compose
* Local config: `local.env`, `local.env.example`, and Docker secrets if already present
* Do not hardcode secrets in `docker-compose.yml`
* Do not use any private/internal package registry
* NPM must use `https://registry.npmjs.org/`
* Docker builds must be reproducible locally

Before making changes, inspect:

* `docker-compose.yml`
* backend settings
* backend models/views/serializers/urls
* frontend package files
* frontend components
* README
* existing tests

### 2. Authentication and player accounts

Implement basic but usable auth.

Minimum:

* Register account
* Login
* Logout
* Current authenticated user endpoint
* Player profile automatically created for each account
* Player game state belongs to the authenticated user
* No shared global anonymous state except public leaderboard data
* Frontend should show auth screens when logged out
* Frontend should show the game when logged in
* Auth state should survive page refresh

Preferred implementation:

* Use Django’s built-in User model
* Use DRF token auth or session auth, whichever best fits the existing project
* If using token auth, store token pragmatically for this MVP and document production caveats
* If using session auth, handle CSRF correctly from the Vue app

Endpoints should be predictable, for example:

* `POST /api/auth/register/`
* `POST /api/auth/login/`
* `POST /api/auth/logout/`
* `GET /api/auth/me/`

### 3. Persistent player game state

Implement a real player state model.

Track at minimum:

* attention
* belief
* hosts
* gems
* virality multiplier
* resistance percentage
* total lifetime attention
* total lifetime belief
* total lifetime hosts
* total lifetime gems earned
* created_at
* updated_at
* last_tick_at

Idle progression must persist across page refreshes and container restarts.

The backend should be authoritative. The frontend may animate bars locally, but actual resource claims and purchases must be validated server-side.

### 4. Bar-filler generator gameplay

Implement several spread vectors/generators. Each generator should have:

* id/key
* name
* description
* level
* base duration
* current duration
* base output
* output resource type
* upgrade cost
* owned/unlocked state
* progress display on frontend

Initial generator examples:

* Whisper
* Group Chat
* Meme Page
* Discord Server
* Podcast Mention
* Corporate Training Module
* Children’s Cartoon
* Moon Whisper

Each generator should fill a progress bar. When it completes, it awards resources and restarts.

The frontend should show:

* generator name
* flavor text
* level
* progress bar
* time remaining
* output per completion
* upgrade button
* unlock button if not yet unlocked

The backend should expose enough data for the frontend to render bars smoothly.

Acceptable MVP approach:

* Store generator ownership/levels in database
* Calculate offline gains based on `last_tick_at`
* Have a `POST /api/game/tick/` or `POST /api/game/claim/` endpoint that resolves completed generator cycles
* Use server time to prevent easy clock manipulation
* Cap offline gains to a reasonable amount, such as 8 or 12 hours, and document it

### 5. Resource economy

Use these resources:

* Attention: primary early currency
* Belief: mid-game currency
* Hosts: population infected
* Gems: premium cosmetic-only currency
* Virality: multiplier
* Resistance: friction/scaling penalty

Game balance does not need to be perfect, but it must be playable for at least 10–20 minutes without hitting a dead end.

Implement basic scaling:

* Upgrade costs increase per level
* Outputs increase per level
* Resistance rises as total hosts increase
* Virality offsets resistance
* Later generators require milestones to unlock

Resource progression should feel like an idle game, not a static dashboard.

### 6. Gems

Gems must be implemented as a real persistent resource.

Rules:

* Gems are cosmetic-only
* Gems cannot be purchased
* Gems can be earned through gameplay milestones
* Gems can be earned through referral milestones
* Gems can be spent in a cosmetic shop
* Spending Gems must not increase gameplay power

Add gameplay Gem awards, such as:

* first 1,000 Attention
* first 10 Hosts
* first 100 Hosts
* first 10,000 Belief
* first 5 generator upgrades
* daily return bonus, if straightforward

Prevent repeat claiming of the same milestone.

### 7. Cosmetic shop

Implement a basic cosmetic system.

Cosmetics should include things like:

* strain aura
* infection particle style
* title
* header theme
* referral badge
* profile flair

Each cosmetic should have:

* key
* name
* description
* gem cost
* type/category
* owned state
* equipped state where applicable

Frontend:

* Show cosmetic shop
* Show owned/unowned cosmetics
* Allow purchase with Gems
* Allow equip/unequip where applicable
* Reflect equipped cosmetics visibly somewhere in the UI

Backend:

* Validate Gem balance
* Prevent duplicate purchases
* Persist ownership and equipped cosmetic choices

### 8. Referral system

Implement a usable MVP referral system.

Each player should have:

* a unique referral code
* a shareable referral URL
* referral stats

New users should be able to register with a referral code from the URL/query string.

Referral rewards:

* Referrer gets Gems when invitee registers
* Invitee gets Gems when registering with a valid code
* Referrer gets additional Gems when invitee hits activation milestones
* Optional direct-friend mentor bonus if simple, but keep it capped

Referral milestone examples:

* referred user registers
* referred user completes first tick/claim
* referred user earns 1,000 Attention
* referred user returns after 1 day

Do not implement infinite uncapped downline rewards for this MVP.

Frontend:

* Show player referral code
* Show copyable referral URL
* Show referral stats
* Show referred players or anonymized referred player list
* Show pending/claimed referral rewards

Backend:

* Validate referral codes
* Prevent self-referral
* Prevent duplicate reward claims
* Persist referral relationships
* Write tests for referral behavior

### 9. Game dashboard UI

The current UI shell looks good. Expand it into a complete playable dashboard.

The main game screen should include:

* Hero/header area
* Resource summary cards
* Virality/resistance card
* Generator/bar-filler section
* Upgrade actions
* Gem milestone/reward panel
* Cosmetic shop
* Referral/transmission panel
* Leaderboard
* Activity log / event feed

The UI should be responsive enough for desktop and tolerable on mobile.

Maintain the current dark purple/red/yellow visual identity. Keep the tone sharp and funny.

Use flavor copy like:

* “Transmit cognitive payload”
* “Harvest attention”
* “Stabilize host”
* “Legally not a cult”
* “Organic acquisition event”
* “Friendship residue condensed into Gems”
* “Humanity has developed partial resistance to your bullshit”

But do not let copy get in the way of clear gameplay.

### 10. API design

Create clean DRF endpoints.

Suggested endpoints:

* `GET /api/game/state/`
* `POST /api/game/tick/`
* `POST /api/game/generators/<key>/upgrade/`
* `POST /api/game/generators/<key>/unlock/`
* `GET /api/game/milestones/`
* `POST /api/game/milestones/<key>/claim/`
* `GET /api/cosmetics/`
* `POST /api/cosmetics/<key>/purchase/`
* `POST /api/cosmetics/<key>/equip/`
* `GET /api/referrals/`
* `GET /api/leaderboard/`
* auth endpoints as needed

Use serializers. Do not jam business logic into views if it belongs in services/helpers.

### 11. Backend quality

Add or update tests for:

* user registration
* login/current user
* player profile creation
* game state creation
* generator tick/claim
* generator upgrade
* milestone Gem claim
* cosmetic purchase
* cosmetic equip
* referral registration
* referral reward claim/prevention of duplicates
* leaderboard visibility

Use Django tests or pytest depending on what is already configured. Do not introduce a huge testing framework migration unless necessary.

Run tests before finalizing.

### 12. Frontend quality

Use sane Vue structure.

Expected structure may include:

* API client module
* auth store/composable
* game store/composable
* components for resources, generators, referrals, cosmetics, leaderboard, activity feed
* clear loading/error states

The frontend must not hardcode fake gameplay if backend endpoints exist. It should call the backend.

Add user-facing error messages for:

* failed login
* failed registration
* insufficient resources
* insufficient Gems
* invalid referral code
* backend unavailable

### 13. Docker and local dev

Make sure the project runs with:

```bash
python scripts/init_local_env.py
docker compose up --build
```

Or document the correct flow if it differs.

Ensure:

* backend waits for Postgres
* migrations run or are documented
* frontend talks to backend correctly inside Docker and from browser
* CORS/CSRF/auth config works
* npm registry is public npm only
* generated secrets/env files are not committed
* Docker cache does not hide broken builds

Add or update Makefile commands if present:

* `make init`
* `make up`
* `make down`
* `make test`
* `make frontend-build`
* `make backend-test`

### 14. README update

Update README with:

* project description
* local setup
* auth/gameplay explanation
* API overview
* referral system explanation
* environment/secrets notes
* test commands
* troubleshooting section

Include a warning that this is an MVP, not production-hardened.

### 15. Acceptance criteria

The task is complete only when all of these are true:

1. A new user can register.
2. A user can log in.
3. The game dashboard loads for the logged-in user.
4. The player can fill/claim generator bars.
5. Resources increase and persist after refresh.
6. The player can upgrade at least one generator.
7. The player can earn Gems through gameplay milestones.
8. The player can buy at least one cosmetic with Gems.
9. The player can equip a cosmetic and see it reflected in UI.
10. The player has a referral code and URL.
11. A second user can register with that referral code.
12. Referral Gem rewards are granted correctly.
13. The leaderboard shows real player data.
14. Backend tests pass.
15. Frontend production build passes.
16. Docker Compose build succeeds from a clean checkout.
17. No OpenAI/internal/private registry URLs appear anywhere in the project.

### 16. Verification commands

Run these or the closest project-appropriate equivalent:

```bash
grep -R "applied-caas\|internal.api.openai\|openai.org" -n . || true
docker compose build --no-cache --progress=plain
docker compose up -d
docker compose exec backend python manage.py test
docker compose exec frontend npm run build
```

If any command cannot be run in your environment, state exactly why and provide the command the user should run locally.

### 17. Final response format

When finished, summarize:

* what was implemented
* files changed
* how to run
* how to test
* known limitations
* next recommended improvements

Do not claim something is tested unless you actually ran the relevant command.
