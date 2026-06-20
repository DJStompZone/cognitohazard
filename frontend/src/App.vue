<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { api } from './api.js'

const LOCAL_INSTALL_KEY = 'cognitohazard.installId'
const LOCAL_PLAYER_KEY = 'cognitohazard.playerId'

const state = ref(null)
const leaderboard = ref([])
const loading = ref(true)
const busy = ref(false)
const error = ref('')
const notice = ref('')
const handleInput = ref('')
const strainInput = ref('')
let refreshTimer = null

const resources = computed(() => state.value?.player?.resources || {})
const player = computed(() => state.value?.player || {})
const referralUrl = computed(() => {
  if (!player.value.referral_code) return ''
  const url = new URL(window.location.href)
  url.searchParams.set('ref', player.value.referral_code)
  return url.toString()
})
const mutationOptions = [
  { code: 'irony_shield', name: 'Irony Shield', cost: 25, text: 'Survive mockery by pretending this was always a joke.' },
  { code: 'cute_mascot', name: 'Cute Mascot', cost: 60, text: 'Lower resistance by making the brain worm plushie-shaped.' },
  { code: 'plausible_deniability', name: 'Plausible Deniability', cost: 140, text: 'Harder to fact-check something that keeps winking.' },
  { code: 'corporate_adoption', name: 'Corporate Adoption', cost: 300, text: 'Mandatory training converts employees with merciless efficiency.' }
]

function ensureInstallId() {
  const existing = localStorage.getItem(LOCAL_INSTALL_KEY)
  if (existing) return existing
  const generated = crypto.randomUUID()
  localStorage.setItem(LOCAL_INSTALL_KEY, generated)
  return generated
}

function formatNumber(value) {
  const number = Number(value || 0)
  if (number < 1000) return number.toString()
  return new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 2 }).format(number)
}

function setError(message) {
  error.value = message
  if (message) notice.value = ''
}

function setNotice(message) {
  notice.value = message
  if (message) error.value = ''
}

async function withBusy(action) {
  busy.value = true
  setError('')
  try {
    await action()
  } catch (err) {
    setError(err.message || 'Something exploded in the brain mines.')
  } finally {
    busy.value = false
  }
}

async function bootstrap() {
  loading.value = true
  const installId = ensureInstallId()
  const referralCode = new URLSearchParams(window.location.search).get('ref') || ''
  const savedPlayer = localStorage.getItem(LOCAL_PLAYER_KEY)
  try {
    const payload = await api.bootstrap({
      install_id: installId,
      referral_code: referralCode,
      handle: savedPlayer ? '' : 'Fresh Host'
    })
    state.value = payload
    localStorage.setItem(LOCAL_PLAYER_KEY, payload.player.id)
    handleInput.value = payload.player.handle
    strainInput.value = payload.player.strain_name
    await loadLeaderboard()
  } catch (err) {
    setError(err.message || 'Failed to bootstrap the mind virus.')
  } finally {
    loading.value = false
  }
}

async function refresh() {
  if (!state.value?.player?.id || busy.value) return
  try {
    state.value = await api.state(state.value.player.id)
    await loadLeaderboard()
  } catch (err) {
    setError(err.message || 'Refresh failed. Humanity is resisting again.')
  }
}

async function loadLeaderboard() {
  leaderboard.value = await api.leaderboard().catch(() => [])
}

async function upgrade(code) {
  await withBusy(async () => {
    state.value = await api.upgrade(player.value.id, code)
    setNotice('Infection vector upgraded. Humanity remains disappointing.')
  })
}

async function mutate(code) {
  await withBusy(async () => {
    state.value = await api.mutate(player.value.id, code)
    setNotice('Mutation acquired. The thought has grown teeth.')
  })
}

async function buy(sku) {
  await withBusy(async () => {
    state.value = await api.buy(player.value.id, sku)
    setNotice('Cosmetic purchased. This has no strategic value, which makes it art.')
  })
}

async function rename() {
  await withBusy(async () => {
    state.value = await api.rename(player.value.id, handleInput.value, strainInput.value)
    setNotice('Identity updated. The paperwork screams quietly.')
  })
}

async function copyReferral() {
  await navigator.clipboard.writeText(referralUrl.value)
  setNotice('Referral payload copied. Transmit responsibly, or at least entertainingly.')
}

function resetLocalPlayer() {
  localStorage.removeItem(LOCAL_INSTALL_KEY)
  localStorage.removeItem(LOCAL_PLAYER_KEY)
  window.location.href = window.location.origin + window.location.pathname
}

onMounted(async () => {
  await bootstrap()
  refreshTimer = window.setInterval(refresh, 5000)
})

onUnmounted(() => {
  if (refreshTimer) window.clearInterval(refreshTimer)
})
</script>

<template>
  <main class="shell">
    <section class="hero panel">
      <div>
        <p class="eyebrow">Cognitohazard 😈</p>
        <h1>{{ player.strain_name || 'Unlicensed Thought' }}</h1>
        <p class="subtitle">
          You are a sentient idea, a premium-grade brain worm, and legally not a cult.
          Fill bars. Infect hosts. Earn cosmetic Gems by playing and transmitting the payload to friends.
        </p>
      </div>
      <div class="hero-card">
        <span class="hero-label">Virality</span>
        <strong>{{ resources.virality?.toFixed ? resources.virality.toFixed(3) : resources.virality || '1.000' }}x</strong>
        <span>Resistance: {{ resources.resistance || 0 }}%</span>
      </div>
    </section>

    <section v-if="loading" class="panel loading-card">
      Bootstrapping cognitive payload...
    </section>

    <template v-else-if="state">
      <section class="grid stats-grid">
        <article class="stat panel">
          <span>Attention</span>
          <strong>{{ formatNumber(resources.attention) }}</strong>
        </article>
        <article class="stat panel">
          <span>Belief</span>
          <strong>{{ formatNumber(resources.belief) }}</strong>
        </article>
        <article class="stat panel">
          <span>Hosts</span>
          <strong>{{ formatNumber(resources.hosts) }}</strong>
        </article>
        <article class="stat panel gems">
          <span>Gems</span>
          <strong>{{ formatNumber(resources.gems) }}</strong>
        </article>
      </section>

      <p v-if="error" class="message error">{{ error }}</p>
      <p v-if="notice" class="message notice">{{ notice }}</p>
      <p v-if="state.tick?.attention_gained" class="message tick">
        Last pulse: +{{ formatNumber(state.tick.attention_gained) }} Attention,
        +{{ formatNumber(state.tick.hosts_gained) }} Hosts,
        +{{ formatNumber(state.tick.gems_granted) }} Gems.
      </p>

      <section class="layout">
        <div class="main-column">
          <section class="panel">
            <div class="section-heading">
              <div>
                <p class="eyebrow">Bar Filler Hell</p>
                <h2>Infection Vectors</h2>
              </div>
              <button class="ghost" :disabled="busy" @click="refresh">Collect</button>
            </div>

            <article v-for="generator in state.generators" :key="generator.code" class="generator" :class="{ locked: !generator.unlocked }">
              <div class="generator-info">
                <h3>{{ generator.name }} <small>Lv. {{ generator.level }}</small></h3>
                <p>{{ generator.description }}</p>
                <div class="bar" :style="{ '--seconds': `${generator.base_seconds}s` }">
                  <span v-if="generator.level > 0"></span>
                </div>
                <small>
                  Output: {{ formatNumber(generator.output) }} Attention / bar · Fill: {{ generator.base_seconds }}s
                </small>
              </div>
              <button :disabled="busy || !generator.unlocked || resources.attention < generator.next_cost" @click="upgrade(generator.code)">
                <template v-if="generator.unlocked">Upgrade · {{ formatNumber(generator.next_cost) }}</template>
                <template v-else>Unlock at {{ formatNumber(generator.unlock_hosts) }} hosts</template>
              </button>
            </article>
          </section>

          <section class="panel">
            <div class="section-heading">
              <div>
                <p class="eyebrow">Mutations</p>
                <h2>Make The Thought Worse</h2>
              </div>
            </div>
            <div class="cards two">
              <article v-for="mutation in mutationOptions" :key="mutation.code" class="card">
                <h3>{{ mutation.name }}</h3>
                <p>{{ mutation.text }}</p>
                <button :disabled="busy || resources.belief < mutation.cost" @click="mutate(mutation.code)">
                  Mutate · {{ mutation.cost }} Belief
                </button>
              </article>
            </div>
          </section>
        </div>

        <aside class="side-column">
          <section class="panel profile-panel">
            <p class="eyebrow">Host Identity</p>
            <label>
              Handle
              <input v-model="handleInput" maxlength="48" />
            </label>
            <label>
              Strain Name
              <input v-model="strainInput" maxlength="48" />
            </label>
            <button :disabled="busy" @click="rename">Save Identity</button>
          </section>

          <section class="panel referral-panel">
            <p class="eyebrow">Transmission</p>
            <h2>Infect A Friend</h2>
            <p>Referrals and gameplay both award Gems. Gems buy cosmetics only, because selling power is tacky and apparently frowned upon by civilization.</p>
            <code>{{ player.referral_code }}</code>
            <button :disabled="busy" @click="copyReferral">Copy Payload Link</button>
            <button class="ghost danger" @click="resetLocalPlayer">New Local Install</button>
          </section>

          <section class="panel network-panel">
            <p class="eyebrow">Neural Outbreak</p>
            <h2>Direct Hosts</h2>
            <div v-if="!state.referrals.length" class="empty">No direct hosts yet. The plague remains tragically personal.</div>
            <ul v-else class="network-list">
              <li v-for="referral in state.referrals" :key="referral.created_at">
                <span>{{ referral.handle }}</span>
                <small>{{ referral.status }} · {{ formatNumber(referral.hosts) }} hosts</small>
              </li>
            </ul>
          </section>

          <section class="panel feed-panel">
            <p class="eyebrow">Gem Ledger</p>
            <ul class="feed-list">
              <li v-for="grant in state.feed" :key="grant.created_at">
                <strong>+{{ grant.amount }}</strong>
                <span>{{ grant.description }}</span>
              </li>
            </ul>
          </section>
        </aside>
      </section>

      <section class="panel">
        <div class="section-heading">
          <div>
            <p class="eyebrow">Cosmetic Shop</p>
            <h2>Drip For The Brain Worm</h2>
          </div>
        </div>
        <div class="cards cosmetic-grid">
          <article v-for="cosmetic in state.cosmetics" :key="cosmetic.sku" class="card cosmetic-card" :class="{ owned: cosmetic.owned }">
            <span class="pill">{{ cosmetic.category }}</span>
            <h3>{{ cosmetic.name }}</h3>
            <p>{{ cosmetic.description }}</p>
            <button :disabled="busy || cosmetic.owned || resources.gems < cosmetic.cost" @click="buy(cosmetic.sku)">
              {{ cosmetic.owned ? 'Owned' : `Buy · ${cosmetic.cost} Gems` }}
            </button>
          </article>
        </div>
      </section>

      <section class="panel leaderboard-panel">
        <div class="section-heading">
          <div>
            <p class="eyebrow">Totally Healthy Competition</p>
            <h2>Leaderboard</h2>
          </div>
        </div>
        <ol>
          <li v-for="entry in leaderboard" :key="`${entry.handle}-${entry.strain_name}`">
            <span>{{ entry.strain_name }}</span>
            <small>{{ entry.handle }} · {{ formatNumber(entry.hosts) }} hosts · {{ entry.virality.toFixed(3) }}x</small>
          </li>
        </ol>
      </section>
    </template>
  </main>
</template>
