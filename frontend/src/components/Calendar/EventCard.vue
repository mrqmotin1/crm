<!-- The card that opens next to a meeting (Google Calendar style). Closes on Escape or a click outside. -->
<template>
  <Teleport to="body">
    <div class="fixed inset-0 z-40" @click="$emit('close')" />
    <div
      ref="card"
      role="dialog"
      :aria-label="item.title"
      class="crm-cal-card fixed z-50 w-[340px] rounded-xl border border-outline-gray-2 bg-surface-elevation-2 p-4 text-base shadow-2xl"
      :class="`cal-${item.color || 'gray'}`"
      :style="pos"
    >
      <div class="mb-3 flex items-start gap-3">
        <span class="cal-dot mt-1.5 size-3 shrink-0 rounded" />
        <div class="min-w-0 flex-1">
          <div class="truncate text-lg font-semibold text-ink-gray-9">{{ item.title }}</div>
          <div class="text-sm text-ink-gray-6">{{ when }}</div>
        </div>
        <button class="cal-icon-btn" :aria-label="__('Close')" @click="$emit('close')">
          <LucideX class="size-4" />
        </button>
      </div>
      <div class="flex flex-col gap-2 text-ink-gray-7">
        <div class="flex items-center gap-2">
          <component :is="ICONS[item.icon] || ICONS.calendar" class="size-4 shrink-0 text-ink-gray-5" />
          <span>{{ item.type_label }}</span>
          <Badge v-if="item.status === 'done'" theme="green" :label="__('Done')" size="sm" />
          <Badge v-else-if="item.status === 'no_show'" theme="gray" :label="__('Didn\'t join')" size="sm" />
          <Badge v-else-if="item.result_due" theme="orange" :label="__('Result?')" size="sm" />
          <Badge v-if="item.tag" theme="blue" :label="__(item.tag)" size="sm" />
        </div>
        <div v-if="item.subtitle" class="flex items-start gap-2">
          <LucideListChecks class="mt-0.5 size-4 shrink-0 text-ink-gray-5" />
          <span>{{ item.subtitle }}</span>
        </div>
        <div v-if="item.person_name" class="flex items-center gap-2">
          <LucideUser class="size-4 shrink-0 text-ink-gray-5" />
          <span>{{ item.person_name }}</span>
          <a v-if="item.phone" :href="`tel:${item.phone}`" class="text-ink-gray-5 hover:underline">{{ item.phone }}</a>
        </div>
        <div v-if="item.record_status || item.mobile" class="flex items-center gap-2">
          <LucideContact class="size-4 shrink-0 text-ink-gray-5" />
          <span>{{ [item.record_status, item.mobile].filter(Boolean).join(' · ') }}</span>
        </div>
        <div v-if="item.last_message" class="flex items-start gap-2">
          <LucideMessageCircle class="mt-0.5 size-4 shrink-0 text-ink-gray-5" />
          <span class="line-clamp-2 text-sm text-ink-gray-6">{{ item.last_message }}</span>
        </div>
      </div>
      <div class="mt-4 flex flex-wrap gap-2">
        <Button v-if="item.meet_link" variant="solid" theme="green" @click="open(item.meet_link)">
          <template #prefix><LucideVideo class="size-4" /></template>
          {{ __('Join') }}
        </Button>
        <Button @click="$emit('record', item)">
          <template #prefix><LucideExternalLink class="size-4" /></template>
          {{ item.reference_doctype === 'CRM Deal' ? __('Open deal') : __('Open lead') }}
        </Button>
      </div>
      <div v-if="item.actions?.length" class="mt-3 flex flex-wrap gap-2 border-t border-outline-gray-1 pt-3">
        <Button
          v-for="a in item.actions"
          :key="a.key"
          :label="__(a.label)"
          :loading="busy === a.key"
          @click="$emit('action', item, a)"
        />
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted } from 'vue'
import { Badge } from 'frappe-ui'
import LucideContact from '~icons/lucide/contact'
import LucideExternalLink from '~icons/lucide/external-link'
import LucideListChecks from '~icons/lucide/list-checks'
import LucideMessageCircle from '~icons/lucide/message-circle'
import LucideUser from '~icons/lucide/user'
import LucideVideo from '~icons/lucide/video'
import LucideX from '~icons/lucide/x'
import { ICONS, parse, timeLabel } from './calendarUtils'

const props = defineProps({
  item: { type: Object, required: true },
  anchor: { type: Object, default: null }, // DOMRect of the clicked meeting
  busy: { type: String, default: null },
})
const emit = defineEmits(['close', 'record', 'action'])

const when = computed(() => {
  const s = parse(props.item.start)
  const e = parse(props.item.end)
  const day = s.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long' })
  let text = `${day} · ${timeLabel(s)} – ${timeLabel(e)}`
  if (props.item.uae) text += ` (${__('UAE')} ${timeLabel(new Date(s.getTime() - 2 * 3600 * 1000))})`
  return text
})

// beside the meeting, flipped to the other side or up when it would leave the window
const pos = computed(() => {
  const W = 340
  const Hc = 360
  const a = props.anchor || { left: window.innerWidth / 2, right: window.innerWidth / 2, top: 120, bottom: 120 }
  let left = a.right + 8
  if (left + W > window.innerWidth - 8) left = a.left - W - 8
  if (left < 8) left = Math.max(8, (window.innerWidth - W) / 2)
  let top = a.top
  if (top + Hc > window.innerHeight - 8) top = Math.max(8, window.innerHeight - Hc - 8)
  return { left: `${left}px`, top: `${top}px` }
})

function open(url) {
  window.open(url, '_blank', 'noopener')
}
function onKey(e) {
  if (e.key === 'Escape') emit('close')
}
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>
