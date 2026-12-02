<!--
  Calendar (crm fork, Mondaysys, Dec 2026): meetings of leads and deals in month / week / day views, one colour per
  person. The items come from crm.api.calendar (an app can supply them: demos, demo requests, call-backs…).
  Click: side panel. Drag: move (asks whether to tell the customer). Empty slot: a new meeting there.
-->
<template>
  <div class="flex h-full flex-col overflow-hidden">
    <LayoutHeader>
      <template #left-header>
        <Breadcrumbs :items="[{ label: __('Calendar'), route: { name: 'Calendar' } }]" />
      </template>
      <template #right-header>
        <Button :label="__('Refresh')" icon-left="refresh-cw" @click="reload" />
      </template>
    </LayoutHeader>
    <div class="flex flex-1 overflow-hidden">
      <Calendar
        :key="calendarKey"
        class="flex-1 overflow-hidden"
        :config="{
          defaultMode: defaultMode,
          isEditMode: true,
          enableShortcuts: false,
          noBorder: true,
          timeFormat: '12h',
          weekends: ['saturday', 'sunday'],
          scrollToHour: 10,
        }"
        :events="shown"
        :onClick="openPanel"
        :onDblClick="openPanel"
        :onCellClick="newAt"
        @update="(e) => moved(e)"
        @rangeChange="onRange"
      >
        <template
          #header="{ currentMonthYear, activeView, decrement, increment, updateActiveView, setCalendarDate }"
        >
          <div class="mx-5 my-3 flex flex-wrap items-center justify-between gap-2">
            <div class="flex items-center gap-1">
              <span class="mr-2 text-lg font-medium text-ink-gray-8">{{ currentMonthYear }}</span>
              <Button variant="ghost" icon="chevron-left" @click="decrement" />
              <Button variant="ghost" :label="__('Today')" @click="setCalendarDate()" />
              <Button variant="ghost" icon="chevron-right" @click="increment" />
              <FormControl
                type="select"
                class="ml-1 w-24"
                :modelValue="activeView"
                :options="[
                  { label: __('Day'), value: 'Day' },
                  { label: __('Week'), value: 'Week' },
                  { label: __('Month'), value: 'Month' },
                ]"
                @update:modelValue="(v) => { updateActiveView(v); remember('view', v) }"
              />
            </div>
            <div class="flex flex-wrap items-center gap-1.5">
              <button
                v-for="p in peopleShown"
                :key="p.user"
                class="flex items-center gap-1 rounded px-1.5 py-0.5 text-sm text-ink-gray-7 hover:bg-surface-gray-2"
                :class="hidden.includes(p.user) ? 'opacity-40 line-through' : ''"
                :title="__('Show or hide')"
                @click="togglePerson(p.user)"
              >
                <span class="inline-block size-2.5 rounded-full" :style="{ background: dot(p.color) }" />
                {{ p.name }}
              </button>
            </div>
          </div>
          <!-- filters (operator, 2 Dec 2026): sales rep, meeting type, demo type, status -->
          <div class="mx-5 mb-3 flex flex-wrap items-end gap-2">
            <FormControl
              type="select"
              class="w-44"
              :label="__('Sales rep')"
              :modelValue="filters.rep"
              :options="[{ label: __('All reps'), value: '' }, ...(people.data || []).map((p) => ({ label: p.name, value: p.user }))]"
              @update:modelValue="(v) => setFilter('rep', v)"
            />
            <FormControl
              type="select"
              class="w-44"
              :label="__('Type')"
              :modelValue="filters.kind"
              :options="[
                { label: __('All types'), value: '' },
                { label: __('Demos'), value: 'demo' },
                { label: __('Demo requests'), value: 'request' },
                { label: __('Call-backs / follow-ups'), value: 'task' },
              ]"
              @update:modelValue="(v) => setFilter('kind', v)"
            />
            <FormControl
              type="select"
              class="w-36"
              :label="__('Demo type')"
              :modelValue="filters.demo_type"
              :options="[
                { label: __('Any'), value: '' },
                { label: __('Online'), value: 'Online' },
                { label: __('Office'), value: 'Office' },
                { label: __('Shop'), value: 'Shop' },
              ]"
              @update:modelValue="(v) => setFilter('demo_type', v)"
            />
            <FormControl
              type="select"
              class="w-36"
              :label="__('Status')"
              :modelValue="filters.status"
              :options="[
                { label: __('Any'), value: '' },
                { label: __('Open'), value: 'open' },
                { label: __('Done'), value: 'done' },
                { label: __('Didn\'t join'), value: 'no_show' },
              ]"
              @update:modelValue="(v) => setFilter('status', v)"
            />
            <Button
              v-if="filtered"
              variant="ghost"
              :label="__('Clear filters')"
              icon-left="x"
              @click="clearFilters"
            />
            <span class="ml-auto self-center text-sm text-ink-gray-5">
              {{ __('{0} meetings', [shown.length]) }}
            </span>
          </div>
        </template>
      </Calendar>

      <!-- side panel -->
      <div
        class="flex-none overflow-y-auto border-l bg-surface-base transition-all duration-200"
        :class="active ? 'w-[340px]' : 'w-0 border-l-0'"
      >
        <div v-if="active" class="flex flex-col gap-3 p-4 text-base">
          <div class="flex items-start justify-between gap-2">
            <div>
              <div class="text-lg font-medium text-ink-gray-9">{{ active.record_label }}</div>
              <div class="text-sm text-ink-gray-5">{{ active.kind_label }}{{ active.demo_type ? ' · ' + active.demo_type : '' }}</div>
            </div>
            <Button variant="ghost" icon="x" @click="active = null" />
          </div>
          <Badge
            v-if="active.status !== 'open'"
            :theme="active.status === 'done' ? 'green' : 'gray'"
            :label="active.status === 'done' ? __('Done') : __('Didn\'t join')"
            class="self-start"
          />
          <div class="flex items-center gap-2 text-ink-gray-7">
            <span class="lucide-clock size-4" aria-hidden="true" />
            {{ whenText(active) }}
          </div>
          <div v-if="active.person_name" class="flex items-center gap-2 text-ink-gray-7">
            <span class="inline-block size-2.5 rounded-full" :style="{ background: dot(active.color) }" />
            {{ active.person_name }}<span v-if="active.phone" class="text-ink-gray-5">· {{ active.phone }}</span>
          </div>
          <div v-if="active.task_title && active.task_title !== active.record_label" class="text-ink-gray-6">
            {{ active.task_title }}
          </div>
          <div v-if="active.record_status" class="text-sm text-ink-gray-5">
            {{ __('Status') }}: {{ active.record_status }}<span v-if="active.mobile"> · {{ active.mobile }}</span>
          </div>
          <div v-if="active.last_message" class="rounded bg-surface-gray-2 p-2 text-sm text-ink-gray-6">
            {{ active.last_message }}
          </div>
          <div class="flex flex-wrap gap-2">
            <Button
              v-if="active.meet_link"
              variant="solid"
              theme="green"
              icon-left="video"
              :label="__('Join')"
              @click="openLink(active.meet_link)"
            />
            <Button :label="__('Open')" icon-left="external-link" @click="openRecord(active)" />
          </div>
          <div v-if="active.actions?.length" class="flex flex-wrap gap-2 border-t pt-3">
            <Button
              v-for="a in active.actions"
              :key="a.key"
              :label="__(a.label)"
              :loading="acting === a.key"
              @click="runAction(active, a)"
            />
          </div>
        </div>
      </div>
    </div>

    <!-- drag: tell the customer? -->
    <Dialog v-model="moveDialog.show" :options="{ title: __('Move this meeting?'), size: 'md' }">
      <template #body-content>
        <p class="text-base text-ink-gray-7">
          {{ moveDialog.item?.record_label }}: {{ moveDialog.label }}
        </p>
        <p v-if="moveDialog.item?.kind === 'demo'" class="mt-2 text-sm text-ink-gray-5">
          {{ __('Telling the customer sends the updated calendar invitation and a WhatsApp confirmation of the new time. The reminders follow the new time either way.') }}
        </p>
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

    <!-- empty slot: new meeting -->
    <Dialog v-model="newDialog.show" :options="{ title: __('New meeting'), size: 'md' }">
      <template #body-content>
        <div class="flex flex-col gap-3">
          <p class="text-base text-ink-gray-7">{{ newDialog.label }}</p>
          <Link
            v-model="newDialog.lead"
            doctype="CRM Lead"
            :label="__('Lead')"
            :placeholder="__('Search a lead')"
          />
          <FormControl
            v-model="newDialog.demo_type"
            type="select"
            :label="__('Demo')"
            :options="[
              { label: __('Online demo'), value: 'Online' },
              { label: __('Office demo'), value: 'Office' },
              { label: __('Shop demo'), value: 'Shop' },
            ]"
          />
          <Link v-model="newDialog.person" doctype="User" :label="__('Presenter')" :filters="{ user_type: 'System User' }" />
        </div>
      </template>
      <template #actions>
        <div class="flex justify-end gap-2">
          <Button :label="__('Cancel')" @click="newDialog.show = false" />
          <Button
            variant="solid"
            :label="__('Create')"
            :disabled="!newDialog.lead"
            :loading="newDialog.busy"
            @click="createNew"
          />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import LayoutHeader from '@/components/LayoutHeader.vue'
import Link from '@/components/Controls/Link.vue'
import { sessionStore } from '@/stores/session'
import {
  usePageMeta,
  Badge,
  Breadcrumbs,
  Calendar,
  Dialog,
  FormControl,
  call,
  createResource,
  toast,
} from 'frappe-ui'
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const { user } = sessionStore()
const API = 'crm.api.calendar'
const STORE = 'crm-calendar'

function stored(key, fallback) {
  try {
    const v = JSON.parse(localStorage.getItem(`${STORE}:${key}`))
    return v ?? fallback
  } catch (e) {
    return fallback
  }
}
function remember(key, value) {
  try {
    localStorage.setItem(`${STORE}:${key}`, JSON.stringify(value))
  } catch (e) {
    // private window: nothing to keep
  }
}

usePageMeta(() => ({ title: __('Calendar') }))

const defaultMode = stored('view', 'Week')
const calendarKey = ref(0)
const EMPTY = { rep: '', kind: '', demo_type: '', status: '' }
const filters = reactive({ ...EMPTY, ...stored('filters', {}) })
const hidden = ref(stored('hidden', []))
const filtered = computed(() => Object.values(filters).some(Boolean) || hidden.value.length > 0)

function setFilter(key, value) {
  filters[key] = value || ''
  remember('filters', { ...filters })
}
function clearFilters() {
  Object.assign(filters, EMPTY)
  hidden.value = []
  remember('filters', { ...filters })
  remember('hidden', [])
}
function togglePerson(u) {
  hidden.value = hidden.value.includes(u) ? hidden.value.filter((x) => x !== u) : [...hidden.value, u]
  remember('hidden', hidden.value)
}

const people = createResource({ url: `${API}.get_people`, auto: true })
const peopleShown = computed(() => {
  const inRange = new Set((events.data || []).map((e) => e.person))
  return (people.data || []).filter((p) => inRange.has(p.user))
})

const range = ref(null)
const events = createResource({
  url: `${API}.get_events`,
  makeParams: () => ({ start: range.value.start, end: range.value.end }),
})

function onRange({ startDate, endDate }) {
  range.value = { start: `${startDate} 00:00:00`, end: `${endDate} 23:59:59` }
  events.fetch()
}
function reload() {
  if (range.value) events.reload()
  people.reload()
}

const pad = (n) => String(n).padStart(2, '0')
const datePart = (s) => String(s).slice(0, 10)
const timePart = (s) => String(s).slice(11, 16)

const shown = computed(() =>
  (events.data || [])
    .filter(
      (e) =>
        !hidden.value.includes(e.person) &&
        (!filters.rep || e.person === filters.rep) &&
        (!filters.kind || e.kind === filters.kind) &&
        (!filters.demo_type || (e.kind !== 'task' && (e.demo_type || 'Online') === filters.demo_type)) &&
        (!filters.status || e.status === filters.status),
    )
    .map((e) => ({
      id: e.id,
      title: e.title,
      date: datePart(e.start),
      fromDate: datePart(e.start),
      toDate: datePart(e.end),
      fromTime: timePart(e.start),
      toTime: timePart(e.end),
      isFullDay: false,
      color: e.color || 'gray',
      participant: e.person_name || '',
      venue: e.kind_label || '',
    })),
)

const COLOURS = {
  blue: '#2490ef', green: '#30a66d', violet: '#7c5ce0', orange: '#e86c13',
  cyan: '#0fa5b8', pink: '#e34aa6', amber: '#d6a100', gray: '#98a1a9',
}
const dot = (c) => COLOURS[c] || COLOURS.gray

const active = ref(null)
function findItem(id) {
  return (events.data || []).find((e) => e.id === id)
}
function openPanel({ calendarEvent }) {
  active.value = findItem(calendarEvent.id) || null
}

function whenText(item) {
  const d = new Date(String(item.start).replace(' ', 'T'))
  const text = d.toLocaleString(undefined, { weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })
  if (!item.uae) return text
  const uae = new Date(d.getTime() - 2 * 3600 * 1000)
  return `${text} (${__('UAE')} ${uae.toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' })})`
}
function openLink(url) {
  window.open(url, '_blank', 'noopener')
}
function openRecord(item) {
  if (item.reference_doctype === 'CRM Deal') router.push({ name: 'Deal', params: { dealId: item.reference_name } })
  else router.push({ name: 'Lead', params: { leadId: item.reference_name } })
}

const acting = ref(null)
async function runAction(item, a) {
  acting.value = a.key
  try {
    await call(`${API}.event_action`, { id: item.id, action: a.key })
    toast.success(__('Saved'))
    active.value = null
    events.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || __('Could not save'))
  } finally {
    acting.value = null
  }
}

// drag or resize: ask first; Cancel puts it back
const moveDialog = reactive({ show: false, item: null, start: null, label: '', busy: null })
function moved(e) {
  const item = findItem(e.id)
  if (!item) return
  const start = `${e.fromDate || e.date} ${e.fromTime}:00`
  if (start.slice(0, 16) === String(item.start).slice(0, 16)) return
  if (!item.movable) {
    toast.error(__('This meeting can no longer be moved.'))
    calendarKey.value++
    return
  }
  const d = new Date(start.replace(' ', 'T'))
  Object.assign(moveDialog, {
    show: true,
    item,
    start,
    busy: null,
    label: d.toLocaleString(undefined, { weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }),
  })
}
function cancelMove() {
  moveDialog.show = false
  events.reload()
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

// a click on an empty slot
const newDialog = reactive({ show: false, start: null, label: '', lead: '', demo_type: 'Online', person: '', busy: false })
function newAt({ date, time, isFullDay }) {
  const day = typeof date === 'string' ? date : `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
  const at = !isFullDay && time ? time.slice(0, 5) : '11:00'
  const d = new Date(`${day}T${at}`)
  Object.assign(newDialog, {
    show: true,
    start: `${day} ${at}:00`,
    label: d.toLocaleString(undefined, { weekday: 'long', day: 'numeric', month: 'long', hour: 'numeric', minute: '2-digit' }),
    lead: '',
    demo_type: 'Online',
    person: user.value,
    busy: false,
  })
}
async function createNew() {
  newDialog.busy = true
  try {
    await call(`${API}.new_event`, {
      start: newDialog.start,
      reference_doctype: 'CRM Lead',
      reference_name: newDialog.lead,
      person: newDialog.person || user.value,
      demo_type: newDialog.demo_type,
    })
    toast.success(__('Meeting created'))
    newDialog.show = false
    events.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || __('Could not create it'))
  } finally {
    newDialog.busy = false
  }
}
</script>
