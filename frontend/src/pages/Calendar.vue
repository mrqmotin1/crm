<!--
  CRM calendar (crm fork, Mondaysys, Dec 2026), laid out like Google Calendar: a sidebar (new demo, mini month, sales
  reps with their colours, "Needs a time", what to show) and the calendar (day / week / month / list). Items come from
  crm.api.calendar (an app supplies demos, demo requests, call-backs…). Click a meeting: card (Reschedule asks the new
  time, the reason and whether to tell the customer). Drag: move (asks whether to tell the customer). Click an empty
  slot: a new demo there. "Needs a time": leads that want a demo but have no time booked, each with Schedule.
  Keys: T today, D / W / M / L views, ← → previous / next.
-->
<template>
  <div class="crm-cal flex h-full flex-col overflow-hidden">
    <LayoutHeader>
      <template #left-header>
        <Breadcrumbs :items="[{ label: __('Calendar'), route: { name: 'Calendar' } }]" />
      </template>
    </LayoutHeader>
    <div class="flex flex-1 overflow-hidden">
      <!-- sidebar -->
      <aside class="hidden w-60 shrink-0 flex-col gap-5 overflow-y-auto border-r border-outline-gray-2 p-4 md:flex">
        <Button variant="solid" class="self-start !rounded-full !px-4" @click="newDemo()">
          <template #prefix><LucidePlus class="size-4" /></template>
          {{ __('New demo') }}
        </Button>
        <MiniMonth :date="cursor" :range-start="range.start" :range-end="range.end" @pick="goTo" />

        <section v-if="needs.length">
          <h4 class="cal-side-title flex items-center gap-1">
            <span>{{ __('Needs a time') }}</span>
            <span class="cal-need-count tabular-nums">{{ needs.length }}</span>
          </h4>
          <div class="flex flex-col gap-1">
            <div v-for="r in needsShown" :key="r.lead" class="cal-need">
              <div class="flex items-center gap-2">
                <button class="cal-focus min-w-0 flex-1 truncate text-left text-sm font-medium text-ink-gray-8 hover:underline" @click="openLead(r.lead)">
                  {{ r.label }}
                </button>
                <button class="cal-focus cal-need-btn" @click="scheduleFor(r)">{{ __('Schedule') }}</button>
              </div>
              <div class="truncate text-xs text-ink-gray-5" :title="`${r.why} · ${r.owner_name}`">{{ r.why }} · {{ r.owner_name }}</div>
            </div>
          </div>
          <button
            v-if="needs.length > NEEDS_MAX"
            class="cal-focus mt-1 text-xs text-ink-gray-6 underline-offset-2 hover:underline"
            @click="needsAll = !needsAll"
          >
            {{ needsAll ? __('Show fewer') : __('Show all {0}', [needs.length]) }}
          </button>
        </section>

        <section>
          <h4 class="cal-side-title">{{ __('Sales reps') }}</h4>
          <label v-for="p in peopleList" :key="p.user" class="cal-side-row" :class="`cal-${p.color}`">
            <input
              type="checkbox"
              class="cal-check"
              :checked="!hidden.includes(p.user)"
              @change="togglePerson(p.user)"
            />
            <span class="truncate">{{ p.name }}</span>
            <span class="ml-auto text-xs tabular-nums text-ink-gray-5">{{ repCount[p.user] || '' }}</span>
          </label>
          <p v-if="!peopleList.length" class="text-sm text-ink-gray-5">{{ __('No meetings in view') }}</p>
        </section>

        <section>
          <h4 class="cal-side-title">{{ __('Show') }}</h4>
          <label v-for="k in KINDS" :key="k.key" class="cal-side-row" :class="meetingsOnly && k.key !== 'demo' ? 'pointer-events-none opacity-40' : ''">
            <input
              type="checkbox"
              class="cal-check cal-check-neutral"
              :checked="meetingsOnly ? k.key === 'demo' : kinds[k.key]"
              :disabled="meetingsOnly"
              @change="toggleKind(k.key)"
            />
            <component :is="ICONS[k.icon]" class="size-4 shrink-0 text-ink-gray-5" />
            <span>{{ k.label }}</span>
            <span class="ml-auto text-xs tabular-nums text-ink-gray-5">{{ kindCount[k.key] || '' }}</span>
          </label>
        </section>

        <section>
          <h4 class="cal-side-title">{{ __('Demo type') }}</h4>
          <div class="flex flex-wrap gap-1">
            <button
              v-for="t in DEMO_TYPES"
              :key="t.value"
              class="cal-pill cal-focus"
              :class="filters.demo_type === t.value ? 'cal-pill-on' : ''"
              @click="setFilter('demo_type', t.value)"
            >
              {{ t.label }}
            </button>
          </div>
        </section>

        <section>
          <h4 class="cal-side-title">{{ __('Status') }}</h4>
          <div class="flex flex-wrap gap-1">
            <button
              v-for="t in STATUSES"
              :key="t.value"
              class="cal-pill cal-focus"
              :class="filters.status === t.value ? 'cal-pill-on' : ''"
              @click="setFilter('status', t.value)"
            >
              {{ t.label }}
            </button>
          </div>
        </section>
        <button v-if="filtered" class="cal-focus self-start text-sm text-ink-gray-6 underline-offset-2 hover:underline" @click="clearFilters">
          {{ __('Reset filters') }}
        </button>
      </aside>

      <!-- calendar -->
      <main class="flex min-w-0 flex-1 flex-col overflow-hidden">
        <div class="flex flex-wrap items-center gap-2 border-b border-outline-gray-2 px-4 py-2">
          <Button :label="__('Today')" @click="goTo(new Date())" />
          <button class="cal-icon-btn" :aria-label="__('Previous')" @click="step(-1)"><LucideChevronLeft class="size-5" /></button>
          <button class="cal-icon-btn" :aria-label="__('Next')" @click="step(1)"><LucideChevronRight class="size-5" /></button>
          <h2 class="ml-1 text-xl font-semibold text-ink-gray-9">{{ title }}</h2>
          <LoadingIndicator v-if="events.loading" class="ml-2 size-4 text-ink-gray-5" />
          <div class="ml-auto flex items-center gap-3">
            <label class="flex cursor-pointer items-center gap-2 text-sm text-ink-gray-7" :title="__('Only confirmed demos: no requests, no call-backs')">
              <Switch :modelValue="meetingsOnly" @update:modelValue="setMeetingsOnly" />
              {{ __('Scheduled meetings only') }}
            </label>
            <span class="hidden text-sm text-ink-gray-5 lg:inline">{{ __('{0} meetings', [shown.length]) }}</span>
            <button class="cal-icon-btn" :aria-label="__('Refresh')" @click="reload"><LucideRefreshCw class="size-4" /></button>
            <div class="flex rounded-lg bg-surface-gray-2 p-0.5" role="tablist">
              <button
                v-for="v in VIEWS"
                :key="v.key"
                role="tab"
                :aria-selected="view === v.key"
                class="cal-focus rounded-md px-3 py-1 text-sm transition-colors duration-150"
                :class="view === v.key ? 'bg-surface-white font-medium text-ink-gray-9 shadow-sm' : 'text-ink-gray-6 hover:text-ink-gray-9'"
                @click="setView(v.key)"
              >
                {{ v.label }}
              </button>
            </div>
          </div>
        </div>
        <div class="min-h-0 flex-1">
          <TimeGrid
            v-if="view === 'Day' || view === 'Week'"
            :days="gridDays"
            :items="shown"
            :active-id="card?.item.id"
            @open="openCard"
            @move="askMove"
            @create="(d, minutes) => newDemo(d, minutes)"
            @day="(d) => { goTo(d); setView('Day') }"
          />
          <MonthGrid
            v-else-if="view === 'Month'"
            :date="cursor"
            :items="shown"
            @open="openCard"
            @create="(d, minutes) => newDemo(d, minutes)"
            @day="(d) => { goTo(d); setView('Day') }"
          />
          <AgendaList v-else :items="shown" @open="openCard" />
        </div>
      </main>
    </div>

    <EventCard
      v-if="card"
      :item="card.item"
      :anchor="card.rect"
      :busy="acting"
      @close="card = null"
      @record="openRecord"
      @action="runAction"
    />

    <!-- drag: tell the customer? -->
    <Dialog v-model="moveDialog.show" :options="{ title: __('Move this meeting?'), size: 'md' }" @close="cancelMove">
      <template #body-content>
        <div class="flex flex-col gap-2 text-base">
          <div class="font-medium text-ink-gray-9">{{ moveDialog.item?.title }}</div>
          <div class="text-ink-gray-7">
            {{ moveDialog.from }} <span class="mx-1 text-ink-gray-5">→</span> <b>{{ moveDialog.to }}</b>
          </div>
          <p v-if="moveDialog.item?.kind === 'demo'" class="text-sm text-ink-gray-5">
            {{ __('Telling the customer sends the updated calendar invitation and a WhatsApp confirmation of the new time. The reminders follow the new time either way.') }}
          </p>
        </div>
      </template>
      <template #actions>
        <div class="flex flex-wrap justify-end gap-2">
          <Button :label="__('Cancel')" @click="cancelMove" />
          <Button
            :label="moveDialog.item?.kind === 'demo' ? __('Move only') : __('Move')"
            :loading="moveDialog.busy === 0"
            @click="confirmMove(0)"
          />
          <Button
            v-if="moveDialog.item?.kind === 'demo'"
            variant="solid"
            :label="__('Move and tell the customer')"
            :loading="moveDialog.busy === 1"
            @click="confirmMove(1)"
          />
        </div>
      </template>
    </Dialog>

    <!-- reschedule (card button) -->
    <Dialog v-model="resDialog.show" :options="{ title: __('Reschedule the demo'), size: 'md' }">
      <template #body-content>
        <div class="flex flex-col gap-4">
          <div class="text-base">
            <div class="font-medium text-ink-gray-9">{{ resDialog.item?.title }}</div>
            <div class="text-sm text-ink-gray-5">{{ __('Now: {0}', [resDialog.from]) }}</div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <FormControl v-model="resDialog.day" type="date" :label="__('New date')" />
            <FormControl v-model="resDialog.time" type="select" :label="__('New time')" :options="TIMES" />
          </div>
          <div>
            <div class="mb-1.5 text-xs text-ink-gray-5">{{ __('Why') }}</div>
            <div class="flex flex-wrap gap-1">
              <button
                v-for="r in REASONS"
                :key="r.value"
                class="cal-pill cal-focus"
                :class="resDialog.reason === r.value ? 'cal-pill-on' : ''"
                @click="resDialog.reason = r.value"
              >
                {{ r.label }}
              </button>
            </div>
          </div>
          <Link v-model="resDialog.person" doctype="User" :label="__('Presenter')" :filters="{ user_type: 'System User', enabled: 1 }" />
          <label class="flex cursor-pointer items-start gap-2 text-sm text-ink-gray-7">
            <input v-model="resDialog.notify" type="checkbox" class="cal-check cal-check-neutral mt-0.5" />
            <span>{{ __('Tell the customer (WhatsApp confirmation of the new time and an updated invitation)') }}</span>
          </label>
        </div>
      </template>
      <template #actions>
        <div class="flex justify-end gap-2">
          <Button :label="__('Cancel')" @click="resDialog.show = false" />
          <Button
            variant="solid"
            :label="__('Reschedule')"
            :disabled="!resDialog.day || !resDialog.time || !resDialog.reason"
            :loading="resDialog.busy"
            @click="confirmReschedule"
          />
        </div>
      </template>
    </Dialog>

    <!-- new demo -->
    <Dialog v-model="newDialog.show" :options="{ title: __('New demo'), size: 'md' }">
      <template #body-content>
        <div class="flex flex-col gap-4">
          <div class="grid grid-cols-2 gap-3">
            <FormControl v-model="newDialog.day" type="date" :label="__('Date')" />
            <FormControl v-model="newDialog.time" type="select" :label="__('Time')" :options="TIMES" />
          </div>
          <Link v-model="newDialog.lead" doctype="CRM Lead" :label="__('Lead')" :placeholder="__('Search a lead')" />
          <div>
            <div class="mb-1.5 text-xs text-ink-gray-5">{{ __('Demo type') }}</div>
            <div class="flex gap-1">
              <button
                v-for="t in DEMO_TYPES.slice(1)"
                :key="t.value"
                class="cal-pill cal-focus flex items-center gap-1.5"
                :class="newDialog.demo_type === t.value ? 'cal-pill-on' : ''"
                @click="newDialog.demo_type = t.value"
              >
                <component :is="ICONS[t.icon]" class="size-3.5" />{{ t.label }}
              </button>
            </div>
          </div>
          <Link
            v-model="newDialog.person"
            doctype="User"
            :label="__('Presenter')"
            :placeholder="__('A free presenter (automatic)')"
            :filters="{ user_type: 'System User', enabled: 1 }"
          />
          <p v-if="newDialog.why" class="text-sm text-ink-gray-5">{{ newDialog.why }}</p>
          <label class="flex cursor-pointer items-start gap-2 text-sm text-ink-gray-7">
            <input v-model="newDialog.notify" type="checkbox" class="cal-check cal-check-neutral mt-0.5" />
            <span>{{ __('Tell the customer (WhatsApp confirmation and the invitation)') }}</span>
          </label>
        </div>
      </template>
      <template #actions>
        <div class="flex justify-end gap-2">
          <Button :label="__('Cancel')" @click="newDialog.show = false" />
          <Button variant="solid" :label="__('Create demo')" :disabled="!newDialog.lead || !newDialog.day" :loading="newDialog.busy" @click="createNew" />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import LayoutHeader from '@/components/LayoutHeader.vue'
import Link from '@/components/Controls/Link.vue'
import AgendaList from '@/components/Calendar/AgendaList.vue'
import EventCard from '@/components/Calendar/EventCard.vue'
import MiniMonth from '@/components/Calendar/MiniMonth.vue'
import MonthGrid from '@/components/Calendar/MonthGrid.vue'
import TimeGrid from '@/components/Calendar/TimeGrid.vue'
import { ICONS, addDays, dayTitle, monthGridStart, pad, parse, startOfDay, startOfWeek, timeLabel, ymd } from '@/components/Calendar/calendarUtils'
import { sessionStore } from '@/stores/session'
import { Breadcrumbs, Dialog, FormControl, LoadingIndicator, Switch, call, createResource, toast, usePageMeta } from 'frappe-ui'
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import LucideChevronLeft from '~icons/lucide/chevron-left'
import LucideChevronRight from '~icons/lucide/chevron-right'
import LucidePlus from '~icons/lucide/plus'
import LucideRefreshCw from '~icons/lucide/refresh-cw'

const router = useRouter()
const { user } = sessionStore()
const API = 'crm.api.calendar'
const STORE = 'crm-calendar2'
usePageMeta(() => ({ title: __('Calendar') }))

function stored(key, fallback) {
  try {
    return JSON.parse(localStorage.getItem(`${STORE}:${key}`)) ?? fallback
  } catch (e) {
    return fallback
  }
}
function remember(key, value) {
  try {
    localStorage.setItem(`${STORE}:${key}`, JSON.stringify(value))
  } catch (e) {
    // private window: nothing kept
  }
}

const VIEWS = [
  { key: 'Day', label: __('Day') },
  { key: 'Week', label: __('Week') },
  { key: 'Month', label: __('Month') },
  { key: 'List', label: __('List') },
]
const KINDS = [
  { key: 'demo', label: __('Demos'), icon: 'video' },
  { key: 'request', label: __('Demo requests'), icon: 'request' },
  { key: 'task', label: __('Call-backs'), icon: 'phone' },
]
const DEMO_TYPES = [
  { value: '', label: __('All') },
  { value: 'Online', label: __('Online'), icon: 'video' },
  { value: 'Office', label: __('Office'), icon: 'office' },
  { value: 'Shop', label: __('Shop'), icon: 'shop' },
]
const STATUSES = [
  { value: '', label: __('All') },
  { value: 'open', label: __('Open') },
  { value: 'done', label: __('Done') },
  { value: 'no_show', label: __("Didn't join") },
]
const REASONS = [
  { value: 'Customer asked', label: __('Customer asked') },
  { value: "Customer didn't join", label: __("Customer didn't join") },
  { value: 'Our side', label: __('Our side') },
]
const NEEDS_MAX = 6
const TIMES = Array.from({ length: 30 }, (_, i) => {
  const m = 8 * 60 + i * 30
  const d = new Date(2000, 0, 1, Math.floor(m / 60), m % 60)
  return { label: timeLabel(d), value: `${pad(d.getHours())}:${pad(d.getMinutes())}` }
})

// ---- view and dates
const view = ref(stored('view', 'Week'))
const cursor = ref(startOfDay(new Date()))
function setView(v) {
  view.value = v
  remember('view', v)
}
function goTo(d) {
  cursor.value = startOfDay(d)
}
function step(n) {
  const d = cursor.value
  if (view.value === 'Day') cursor.value = addDays(d, n)
  else if (view.value === 'Week') cursor.value = addDays(d, 7 * n)
  else if (view.value === 'Month') cursor.value = new Date(d.getFullYear(), d.getMonth() + n, 1)
  else cursor.value = addDays(d, 14 * n)
}

const range = computed(() => {
  const d = cursor.value
  if (view.value === 'Day') return { start: d, end: d }
  if (view.value === 'Week') return { start: startOfWeek(d), end: addDays(startOfWeek(d), 6) }
  if (view.value === 'Month') return { start: monthGridStart(d), end: addDays(monthGridStart(d), 41) }
  return { start: d, end: addDays(d, 13) }
})
const gridDays = computed(() =>
  view.value === 'Day' ? [cursor.value] : Array.from({ length: 7 }, (_, i) => addDays(range.value.start, i)),
)
const title = computed(() => {
  const { start, end } = range.value
  if (view.value === 'Day') return dayTitle(start)
  if (view.value === 'Month') return cursor.value.toLocaleDateString(undefined, { month: 'long', year: 'numeric' })
  const sameMonth = start.getMonth() === end.getMonth()
  const a = start.toLocaleDateString(undefined, sameMonth ? { day: 'numeric' } : { day: 'numeric', month: 'short' })
  const b = end.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })
  return `${a} – ${b}`
})

// ---- data
const events = createResource({
  url: `${API}.get_events`,
  makeParams: () => ({ start: `${ymd(range.value.start)} 00:00:00`, end: `${ymd(range.value.end)} 23:59:59` }),
})
const people = createResource({ url: `${API}.get_people`, auto: true })
const unscheduled = createResource({ url: `${API}.get_unscheduled`, auto: true })
watch(() => `${ymd(range.value.start)}|${ymd(range.value.end)}`, () => events.fetch(), { immediate: true })
function reload() {
  events.reload()
  people.reload()
  unscheduled.reload()
}

// ---- needs a time: mine first
const needsAll = ref(false)
const needs = computed(() => {
  const rows = unscheduled.data || []
  return [...rows.filter((r) => r.owner === user.value), ...rows.filter((r) => r.owner !== user.value)]
})
const needsShown = computed(() => (needsAll.value ? needs.value : needs.value.slice(0, NEEDS_MAX)))
function openLead(lead) {
  router.push({ name: 'Lead', params: { leadId: lead } })
}
function scheduleFor(r) {
  const asked = r.requested_at ? parse(r.requested_at) : null
  const ahead = asked && asked > new Date()
  let day = ahead ? asked : cursor.value < startOfDay(new Date()) ? new Date() : cursor.value
  // the default 11:00 must still be ahead: otherwise the next day
  if (!ahead && new Date(day.getFullYear(), day.getMonth(), day.getDate(), 11) <= new Date()) day = addDays(startOfDay(new Date()), 1)
  newDemo(day, ahead ? asked.getHours() * 60 + asked.getMinutes() : null, {
    lead: r.lead,
    demo_type: r.demo_type || 'Online',
    person: '',
    why: ahead ? __('The customer asked for this time.') : r.why,
  })
}

// ---- filters (kept per browser)
const kinds = reactive({ demo: true, request: true, task: false, ...stored('kinds', {}) })
const hidden = ref(stored('hidden', []))
// one switch: only confirmed demos (the type checkboxes keep their own choice for when it is off)
const meetingsOnly = ref(stored('meetingsOnly', false))
function setMeetingsOnly(v) {
  meetingsOnly.value = !!v
  remember('meetingsOnly', meetingsOnly.value)
}
const kindOn = (k) => (meetingsOnly.value ? k === 'demo' : kinds[k])
const filters = reactive({ demo_type: '', status: '', ...stored('filters', {}) })
const filtered = computed(() => !!(filters.demo_type || filters.status || hidden.value.length || meetingsOnly.value || !kinds.demo || !kinds.request || kinds.task))

function toggleKind(k) {
  kinds[k] = !kinds[k]
  remember('kinds', { ...kinds })
}
function togglePerson(u) {
  hidden.value = hidden.value.includes(u) ? hidden.value.filter((x) => x !== u) : [...hidden.value, u]
  remember('hidden', hidden.value)
}
function setFilter(key, value) {
  filters[key] = value
  remember('filters', { ...filters })
}
function clearFilters() {
  Object.assign(kinds, { demo: true, request: true, task: false })
  hidden.value = []
  Object.assign(filters, { demo_type: '', status: '' })
  setMeetingsOnly(false)
  remember('kinds', { ...kinds })
  remember('hidden', [])
  remember('filters', { ...filters })
}

const matchesOthers = (e) =>
  (!filters.demo_type || (e.kind !== 'task' && (e.demo_type || 'Online') === filters.demo_type)) &&
  (!filters.status || e.status === filters.status)

const all = computed(() => events.data || [])
const shown = computed(() => all.value.filter((e) => kindOn(e.kind) && !hidden.value.includes(e.person) && matchesOthers(e)))
const repCount = computed(() => {
  const c = {}
  for (const e of all.value) if (kindOn(e.kind) && matchesOthers(e)) c[e.person] = (c[e.person] || 0) + 1
  return c
})
const kindCount = computed(() => {
  const c = {}
  for (const e of all.value) if (!hidden.value.includes(e.person) && matchesOthers(e)) c[e.kind] = (c[e.kind] || 0) + 1
  return c
})
const peopleList = computed(() => {
  const inView = new Set(all.value.map((e) => e.person))
  return (people.data || []).filter((p) => inView.has(p.user))
})

// ---- card
const card = ref(null)
function openCard(item, rect) {
  card.value = { item, rect }
}
function openRecord(item) {
  card.value = null
  if (item.reference_doctype === 'CRM Deal') router.push({ name: 'Deal', params: { dealId: item.reference_name } })
  else router.push({ name: 'Lead', params: { leadId: item.reference_name } })
}
const acting = ref(null)
async function runAction(item, a) {
  if (a.key === 'reschedule') {
    card.value = null
    openReschedule(item)
    return
  }
  acting.value = a.key
  try {
    await call(`${API}.event_action`, { id: item.id, action: a.key })
    toast.success(__('Saved'))
    card.value = null
    events.reload()
    unscheduled.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || __('Could not save'))
  } finally {
    acting.value = null
  }
}

// ---- move (from a drag)
const fmt = (s) => parse(s).toLocaleString(undefined, { weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })
const moveDialog = reactive({ show: false, item: null, start: null, from: '', to: '', busy: null })
function askMove(item, start) {
  Object.assign(moveDialog, { show: true, item, start, from: fmt(item.start), to: fmt(start), busy: null })
}
function cancelMove() {
  moveDialog.show = false
}
async function confirmMove(notify) {
  moveDialog.busy = notify
  try {
    await call(`${API}.move_event`, { id: moveDialog.item.id, start: moveDialog.start, notify })
    toast.success(notify ? __('Moved; the customer is told') : __('Moved'))
  } catch (e) {
    toast.error(e.messages?.[0] || __('Could not move it'))
  } finally {
    moveDialog.show = false
    moveDialog.busy = null
    events.reload()
  }
}

// ---- reschedule (card button): new time, reason, presenter, tell the customer
const resDialog = reactive({ show: false, item: null, from: '', day: '', time: '', reason: '', person: '', notify: true, busy: false })
function openReschedule(item) {
  const at = parse(item.start)
  const ahead = at > new Date()
  Object.assign(resDialog, {
    show: true,
    item,
    from: fmt(item.start),
    day: ymd(ahead ? at : addDays(startOfDay(new Date()), 1)),
    time: `${pad(at.getHours())}:${pad(at.getMinutes() < 30 ? 0 : 30)}`,
    reason: ahead ? '' : "Customer didn't join",
    person: item.person || '',
    notify: true,
    busy: false,
  })
}
async function confirmReschedule() {
  resDialog.busy = true
  try {
    await call(`${API}.reschedule_event`, {
      id: resDialog.item.id,
      start: `${resDialog.day} ${resDialog.time}:00`,
      reason: resDialog.reason,
      person: resDialog.person || null,
      notify: resDialog.notify ? 1 : 0,
    })
    toast.success(resDialog.notify ? __('Rescheduled; the customer is told') : __('Rescheduled'))
    resDialog.show = false
    goTo(parse(`${resDialog.day} 00:00:00`))
    events.reload()
    unscheduled.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || __('Could not reschedule it'))
  } finally {
    resDialog.busy = false
  }
}

// ---- new demo (button, an empty slot, or Schedule in "Needs a time")
const newDialog = reactive({ show: false, day: '', time: '11:00', lead: '', demo_type: 'Online', person: '', notify: true, why: '', busy: false })
function newDemo(d = null, minutes = null, preset = {}) {
  const day = d || cursor.value
  const m = minutes ?? 11 * 60
  Object.assign(newDialog, {
    show: true,
    day: ymd(day),
    time: `${pad(Math.floor(m / 60))}:${pad(m % 60)}`,
    lead: '',
    demo_type: 'Online',
    person: user.value,
    notify: true,
    why: '',
    busy: false,
    ...preset,
  })
}
async function createNew() {
  newDialog.busy = true
  try {
    await call(`${API}.new_event`, {
      start: `${newDialog.day} ${newDialog.time}:00`,
      reference_doctype: 'CRM Lead',
      reference_name: newDialog.lead,
      person: newDialog.person || null,
      demo_type: newDialog.demo_type,
      notify: newDialog.notify ? 1 : 0,
    })
    toast.success(newDialog.notify ? __('Demo booked; the customer is told') : __('Demo booked'))
    newDialog.show = false
    goTo(parse(`${newDialog.day} 00:00:00`))
    events.reload()
    unscheduled.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || __('Could not create it'))
  } finally {
    newDialog.busy = false
  }
}

// ---- keyboard: T, D / W / M / L, ← →
function onKey(e) {
  if (e.metaKey || e.ctrlKey || e.altKey || card.value || moveDialog.show || newDialog.show || resDialog.show) return
  if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target?.tagName) || e.target?.isContentEditable) return
  const k = e.key.toLowerCase()
  if (k === 't') goTo(new Date())
  else if (k === 'd') setView('Day')
  else if (k === 'w') setView('Week')
  else if (k === 'm') setView('Month')
  else if (k === 'l') setView('List')
  else if (e.key === 'ArrowLeft') step(-1)
  else if (e.key === 'ArrowRight') step(1)
}
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<style>
/* CRM calendar: rep colours as a left bar and a light tint; one set for light and one for dark. */
.crm-cal,
.crm-cal-card {
  --cal-accent: #2563eb;
  --cal-red: #e5484d;
  --cal-line: #edeef0;
  --cal-half: #f5f6f7;
  --cal-chip-bg: #ffffff;
}
[data-theme='dark'] .crm-cal,
[data-theme='dark'] .crm-cal-card {
  --cal-accent: #60a5fa;
  --cal-red: #ff6369;
  --cal-line: #2b2b2b;
  --cal-half: #242424;
  --cal-chip-bg: #1b1b1b;
}
.cal-blue { --rep: #2563eb; }
.cal-green { --rep: #16a34a; }
.cal-violet { --rep: #7c3aed; }
.cal-orange { --rep: #ea580c; }
.cal-cyan { --rep: #0891b2; }
.cal-pink { --rep: #db2777; }
.cal-amber { --rep: #ca8a04; }
.cal-gray { --rep: #6b7280; }
[data-theme='dark'] .cal-blue { --rep: #60a5fa; }
[data-theme='dark'] .cal-green { --rep: #4ade80; }
[data-theme='dark'] .cal-violet { --rep: #a78bfa; }
[data-theme='dark'] .cal-orange { --rep: #fb923c; }
[data-theme='dark'] .cal-cyan { --rep: #22d3ee; }
[data-theme='dark'] .cal-pink { --rep: #f472b6; }
[data-theme='dark'] .cal-amber { --rep: #facc15; }
[data-theme='dark'] .cal-gray { --rep: #9ca3af; }

.crm-cal .cal-col {
  background-image: repeating-linear-gradient(
    to bottom,
    var(--cal-line) 0 1px,
    transparent 1px calc(var(--h) / 2),
    var(--cal-half) calc(var(--h) / 2) calc(var(--h) / 2 + 1px),
    transparent calc(var(--h) / 2 + 1px) var(--h)
  );
  cursor: cell;
}
.cal-now { border-top: 2px solid var(--cal-red); }
.cal-now-dot { background: var(--cal-red); }
.cal-today { background: var(--cal-accent); color: #fff; }
.cal-accent-text { color: var(--cal-accent); }

.cal-chip {
  height: 100%;
  overflow: hidden;
  border-radius: 6px;
  border-left: 3px solid var(--rep);
  padding: 2px 6px;
  font-size: 12px;
  line-height: 1.3;
  cursor: pointer;
  color: color-mix(in srgb, var(--rep) 55%, black);
  background-color: var(--cal-chip-bg);
  background-image: linear-gradient(color-mix(in srgb, var(--rep) 16%, transparent), color-mix(in srgb, var(--rep) 16%, transparent));
  transition: box-shadow 150ms ease;
}
[data-theme='dark'] .cal-chip { color: color-mix(in srgb, var(--rep) 70%, white); }
.cal-chip:hover { box-shadow: 0 1px 4px rgb(0 0 0 / 0.18); }
.cal-chip.cal-active { box-shadow: 0 0 0 2px var(--rep); }
.cal-chip.cal-request {
  border: 1px dashed var(--rep);
  border-left: 3px dashed var(--rep);
  background-image: repeating-linear-gradient(
    135deg,
    color-mix(in srgb, var(--rep) 10%, transparent) 0 6px,
    transparent 6px 12px
  );
}
.cal-done { opacity: 0.55; }
.cal-noshow { opacity: 0.55; text-decoration: line-through; }

.cal-dot { display: inline-block; width: 8px; height: 8px; border-radius: 9999px; background: var(--rep); flex-shrink: 0; }
.cal-result-dot { display: inline-block; width: 7px; height: 7px; border-radius: 9999px; background: #f59e0b; flex-shrink: 0; }
.cal-row {
  display: flex;
  align-items: center;
  gap: 4px;
  width: 100%;
  min-width: 0;
  padding: 1px 4px;
  border-radius: 4px;
  font-size: 11px;
  text-align: left;
  cursor: pointer;
  transition: background-color 150ms ease;
}
.cal-row:hover { background: color-mix(in srgb, var(--rep) 14%, transparent); }
.cal-row.cal-request { outline: 1px dashed color-mix(in srgb, var(--rep) 60%, transparent); outline-offset: -1px; }

.cal-icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 8px;
  cursor: pointer;
  color: inherit;
  transition: background-color 150ms ease;
}
.cal-icon-btn:hover { background: rgb(127 127 127 / 0.14); }
.cal-focus:focus-visible,
.cal-icon-btn:focus-visible { outline: 2px solid var(--cal-accent); outline-offset: 1px; }

.cal-side-title {
  margin-bottom: 6px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  opacity: 0.6;
}
.cal-side-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 6px;
  margin: 0 -6px;
  border-radius: 6px;
  font-size: 13px;
  cursor: pointer;
  transition: background-color 150ms ease;
}
.cal-side-row:hover { background: rgb(127 127 127 / 0.1); }
.cal-check { width: 16px; height: 16px; border-radius: 4px; accent-color: var(--rep); cursor: pointer; }
.cal-check-neutral { accent-color: var(--cal-accent); }
.cal-pill {
  padding: 3px 10px;
  border-radius: 9999px;
  font-size: 12px;
  border: 1px solid rgb(127 127 127 / 0.3);
  cursor: pointer;
  transition: background-color 150ms ease, color 150ms ease;
}
.cal-pill:hover { background: rgb(127 127 127 / 0.1); }
.cal-pill-on { background: var(--cal-accent); border-color: var(--cal-accent); color: #fff; }
.cal-pill-on:hover { background: var(--cal-accent); }
.cal-need {
  padding: 6px 8px;
  margin: 0 -8px;
  border-radius: 6px;
  border-left: 3px solid var(--cal-red);
  background: color-mix(in srgb, var(--cal-red) 6%, transparent);
}
.cal-need-count {
  padding: 0 6px;
  border-radius: 9999px;
  font-size: 11px;
  letter-spacing: 0;
  background: var(--cal-red);
  color: #fff;
  opacity: 1;
}
.cal-need-btn {
  flex-shrink: 0;
  padding: 1px 8px;
  border-radius: 9999px;
  font-size: 12px;
  font-weight: 500;
  color: #fff;
  background: var(--cal-accent);
  cursor: pointer;
}
.cal-need-btn:hover { filter: brightness(1.08); }

@media (prefers-reduced-motion: reduce) {
  .crm-cal *,
  .crm-cal-card * { transition: none !important; }
}
</style>
