<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { api, getStoredToken, setStoredToken } from './api.js'

const state = ref(null)
const authUser = ref(null)
const leaderboard = ref([])
const loading = ref(true)
const authMode = ref('login')
const busy = ref(false)
const error = ref('')
const notice = ref('')
const handleInput = ref('')
const strainInput = ref('')
const authForm = ref({ username: '', email: '', password: '', handle: '' })
let refreshTimer = null

const resources = computed(() => state.value?.player?.resources || {})
const economy = computed(() => state.value?.economy || {})
const player = computed(() => state.value?.player || {})
const isAuthenticated = computed(() => Boolean(authUser.value && getStoredToken()))
const referralCodeFromUrl = computed(() => new URLSearchParams(window.location.search).get('ref') || '')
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

function formatNumber(value) {
  const number = Number(value || 0)
  if (number < 1000) return number.toString()
  return new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 2 }).format(number)
}
function setError(message) { error.value = message; if (message) notice.value = '' }
function setNotice(message) { notice.value = message; if (message) error.value = '' }
function applyAuthPayload(payload) {
  if (payload.token) setStoredToken(payload.token)
  authUser.value = payload.user
  handleInput.value = payload.player?.handle || authUser.value?.username || ''
  strainInput.value = payload.player?.strain_name || 'Unlicensed Thought'
}
async function withBusy(action) {
  busy.value = true; setError('')
  try { await action() } catch (err) {
    if (err.status === 401) { setStoredToken(''); authUser.value = null; state.value = null; setError('Session expired or token rejected. Please log in again.') }
    else setError(err.message || 'Something exploded in the brain mines.')
  } finally { busy.value = false }
}
async function restoreAuth() {
  loading.value = true
  try {
    if (getStoredToken()) {
      const payload = await api.me()
      applyAuthPayload(payload)
      await refresh()
    }
    await loadLeaderboard()
  } catch (err) {
    setStoredToken('')
    setError(err.status === 401 ? 'Session expired or token rejected. Please log in again.' : err.message)
  } finally { loading.value = false }
}
async function submitAuth() {
  await withBusy(async () => {
    const payload = authMode.value === 'login'
      ? await api.login({ username: authForm.value.username, password: authForm.value.password })
      : await api.register({ ...authForm.value, referral_code: referralCodeFromUrl.value })
    applyAuthPayload(payload)
    await refresh()
    setNotice(authMode.value === 'login' ? 'Welcome back, unacceptable idea.' : 'Account registered. Your thought is now legally traceable.')
  })
}
async function logout() {
  await withBusy(async () => { try { await api.logout() } finally { setStoredToken(''); authUser.value = null; state.value = null } })
}
async function refresh() {
  if (!isAuthenticated.value || busy.value) return
  try { state.value = await api.state(); await loadLeaderboard() }
  catch (err) { if (err.status === 401) { setStoredToken(''); authUser.value = null; state.value = null; setError('Session expired or token rejected. Please log in again.') } else setError(err.message || 'Refresh failed. Humanity is resisting again.') }
}
async function loadLeaderboard() { leaderboard.value = await api.leaderboard().catch(() => []) }
async function upgrade(code) { await withBusy(async () => { state.value = await api.upgrade(code); setNotice('Infection vector upgraded. Humanity remains disappointing.') }) }
async function convertHosts() { await withBusy(async () => { state.value = await api.convertHosts(); setNotice(`Stabilized ${state.value.converted_hosts || economy.value.host_conversion_cost?.hosts || 1} new host(s).`) }) }
async function upgradeHostConversion() { await withBusy(async () => { state.value = await api.upgradeHostConversion(); setNotice('Host conversion improved. Very normal use of persuasion.') }) }
async function upgradeHostEfficiency() { await withBusy(async () => { state.value = await api.upgradeHostEfficiency(); setNotice('Hosts now accelerate simulated production harder. Polling remains sane.') }) }
async function mutate(code) { await withBusy(async () => { state.value = await api.mutate(code); setNotice('Mutation acquired. The thought has grown teeth.') }) }
async function buy(sku) { await withBusy(async () => { state.value = await api.buy(sku); setNotice('Cosmetic purchased. This has no strategic value, which makes it art.') }) }
async function rename() { await withBusy(async () => { state.value = await api.rename(handleInput.value, strainInput.value); setNotice('Identity updated. The paperwork screams quietly.') }) }
async function copyReferral() { await navigator.clipboard.writeText(referralUrl.value); setNotice('Referral payload copied. Transmit responsibly, or at least entertainingly.') }

onMounted(async () => { await restoreAuth(); refreshTimer = window.setInterval(refresh, 5000) })
onUnmounted(() => { if (refreshTimer) window.clearInterval(refreshTimer) })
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

    <section v-else-if="!isAuthenticated" class="panel auth-panel">
      <p class="eyebrow">Account Required</p>
      <h2>{{ authMode === 'login' ? 'Log in to your strain' : 'Register a fresh host' }}</h2>
      <p class="subtitle">Game state now belongs to Django user accounts. Tokens are stored in localStorage for this MVP.</p>
      <p v-if="referralCodeFromUrl && authMode === 'register'" class="message notice">Referral payload detected: {{ referralCodeFromUrl }}</p>
      <p v-if="error" class="message error">{{ error }}</p>
      <form class="auth-form" @submit.prevent="submitAuth">
        <label>Username <input v-model="authForm.username" autocomplete="username" required /></label>
        <label v-if="authMode === 'register'">Email <input v-model="authForm.email" autocomplete="email" type="email" /></label>
        <label v-if="authMode === 'register'">Handle <input v-model="authForm.handle" maxlength="48" placeholder="Fresh Host" /></label>
        <label>Password <input v-model="authForm.password" autocomplete="current-password" type="password" minlength="8" required /></label>
        <button :disabled="busy">{{ authMode === 'login' ? 'Login' : 'Register' }}</button>
      </form>
      <button class="ghost" @click="authMode = authMode === 'login' ? 'register' : 'login'; setError('')">
        {{ authMode === 'login' ? 'Need an account? Register' : 'Already infected? Login' }}
      </button>
    </section>

    <template v-else-if="state">
      <section class="grid stats-grid">
        <article class="stat panel">
          <span>Attention</span>
          <strong>{{ formatNumber(resources.attention) }}</strong>
          <small>{{ economy.copy?.attention }}</small>
        </article>
        <article class="stat panel">
          <span>Belief</span>
          <strong>{{ formatNumber(resources.belief) }}</strong>
          <small>{{ economy.copy?.belief }}</small>
        </article>
        <article class="stat panel">
          <span>Hosts</span>
          <strong>{{ formatNumber(resources.hosts) }}</strong>
          <small>{{ economy.copy?.hosts }}</small>
        </article>
        <article class="stat panel gems">
          <span>Gems</span>
          <strong>{{ formatNumber(resources.gems) }}</strong>
          <small>{{ economy.copy?.gems }}</small>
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
                  Output: {{ formatNumber(generator.output) }} {{ generator.output_resource }} / bar · Fill: {{ generator.base_seconds }}s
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

          <section class="panel">
            <div class="section-heading">
              <div>
                <p class="eyebrow">Host Economy</p>
                <h2>Convert Attention + Belief</h2>
              </div>
            </div>
            <p class="economy-copy">Spend Attention and Belief together to create Hosts. Hosts increase the server-side simulated speed multiplier, not browser polling.</p>
            <div class="cards two">
              <article class="card">
                <h3>Stabilize Hosts</h3>
                <p>Cost: {{ formatNumber(economy.host_conversion_cost?.attention) }} Attention + {{ formatNumber(economy.host_conversion_cost?.belief) }} Belief</p>
                <p>Gain: {{ formatNumber(economy.host_conversion_cost?.hosts) }} Hosts · Speed: {{ Number(economy.host_speed_multiplier || 1).toFixed(2) }}x</p>
                <button :disabled="busy || resources.attention < economy.host_conversion_cost?.attention || resources.belief < economy.host_conversion_cost?.belief" @click="convertHosts">
                  Stabilize Host
                </button>
              </article>
              <article class="card">
                <h3>Conversion Lab</h3>
                <p>Improve Hosts per conversion or host speed efficiency. Both cost power resources, never Gems.</p>
                <button :disabled="busy" @click="upgradeHostConversion">Improve Conversion</button>
                <button :disabled="busy" @click="upgradeHostEfficiency">Improve Host Efficiency</button>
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
            <button class="ghost danger" :disabled="busy" @click="logout">Logout</button>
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
