<!--
  Day / week time grid: hours down the side, a column per day, meetings placed by time (overlapping ones side by side),
  a red line for now. Click an empty slot: create (emits create). Click a meeting: open (emits open with its box).
  Drag a movable meeting (15-minute steps, to another day in week view): emits move; the page asks before saving.
-->
<template>
  <div class="flex h-full flex-col overflow-hidden">
    <!-- day headers -->
    <div class="flex border-b border-outline-gray-2 pr-[var(--sbw)]">
      <div class="w-14 shrink-0" />
      <div
        v-for="(d, i) in days"
        :key="i"
        class="flex flex-1 flex-col items-center py-2"
        :class="isWeekend(d) ? 'bg-surface-gray-1' : ''"
      >
        <span class="text-[11px] font-medium uppercase tracking-wide" :class="isToday(d) ? 'cal-accent-text' : 'text-ink-gray-5'">
          {{ d.toLocaleDateString(undefined, { weekday: 'short' }) }}
        </span>
        <button
          class="cal-focus mt-0.5 flex size-8 items-center justify-center rounded-full text-lg transition-colors duration-150"
          :class="isToday(d) ? 'cal-today font-semibold' : 'text-ink-gray-8 hover:bg-surface-gray-2'"
          :aria-label="d.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long' })"
          @click="$emit('day', d)"
        >
          {{ d.getDate() }}
        </button>
      </div>
    </div>
    <!-- grid -->
    <div ref="scroller" class="relative flex-1 overflow-y-auto" @scroll.passive="$emit('scrolled')">
      <div class="relative flex" :style="{ height: `${24 * H}px` }">
        <div class="relative w-14 shrink-0">
          <span
            v-for="h in 23"
            :key="h"
            class="absolute right-2 -translate-y-1/2 text-[11px] text-ink-gray-5"
            :style="{ top: `${h * H}px` }"
          >
            {{ hourLabel(h) }}
          </span>
        </div>
        <div
          v-for="(d, i) in days"
          :key="i"
          ref="cols"
          class="cal-col relative flex-1 border-l border-outline-gray-1"
          :class="isWeekend(d) ? 'bg-surface-gray-1' : ''"
          :style="{ '--h': `${H}px` }"
          @click.self="(e) => clickSlot(e, d)"
        >
          <!-- now -->
          <div v-if="isToday(d)" class="cal-now pointer-events-none absolute inset-x-0 z-20" :style="{ top: `${nowMinutes * H / 60}px` }">
            <span class="cal-now-dot absolute -left-1.5 -top-[5px] size-2.5 rounded-full" />
          </div>
          <div
            v-for="it in placed[i]"
            :key="it.id"
            class="absolute z-10 px-px"
            :class="drag && drag.id === it.id && drag.moved ? 'opacity-30' : ''"
            :style="boxStyle(it)"
            @pointerdown="(e) => pointerDown(e, it, i)"
          >
            <EventChip :item="it" :height="boxHeight(it)" :active="activeId === it.id" class="h-full" />
          </div>
          <!-- where a dragged meeting would land -->
          <div
            v-if="drag && drag.moved && drag.day === i"
            class="pointer-events-none absolute inset-x-0 z-30 px-px"
            :style="{ top: `${drag.minutes * H / 60}px`, height: `${drag.height}px` }"
          >
            <EventChip :item="{ ...drag.item, start: previewStart }" :height="drag.height" class="h-full shadow-lg" active />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch, nextTick } from 'vue'
import EventChip from './EventChip.vue'
import { layoutDay, minutesOf, pad, parse, sameDay, ymd } from './calendarUtils'

const props = defineProps({
  days: { type: Array, required: true },
  items: { type: Array, default: () => [] },
  activeId: { type: [String, Number], default: null },
})
const emit = defineEmits(['open', 'move', 'create', 'day', 'scrolled'])

const H = 52 // px per hour
const SNAP = 15
const scroller = ref(null)
const cols = ref([])

const isToday = (d) => sameDay(d, now.value)
const isWeekend = (d) => d.getDay() === 0 || d.getDay() === 6
const hourLabel = (h) => (h === 12 ? '12 PM' : h < 12 ? `${h} AM` : `${h - 12} PM`)

const now = ref(new Date())
const nowMinutes = computed(() => minutesOf(now.value))
let timer = null
onMounted(() => {
  timer = setInterval(() => (now.value = new Date()), 60000)
  nextTick(scrollToStart)
})
onBeforeUnmount(() => clearInterval(timer))

function scrollToStart() {
  if (!scroller.value) return
  const first = Math.min(...props.items.map((it) => minutesOf(parse(it.start))), 9 * 60)
  scroller.value.scrollTop = Math.max(0, (first / 60 - 0.75) * H)
  scroller.value.parentElement?.style.setProperty('--sbw', `${scroller.value.offsetWidth - scroller.value.clientWidth}px`)
}
watch(() => props.days.map(ymd).join(), () => nextTick(scrollToStart))

const placed = computed(() =>
  props.days.map((d) =>
    layoutDay(
      props.items
        .filter((it) => sameDay(parse(it.start), d))
        .map((it) => {
          const s = parse(it.start)
          const e = parse(it.end)
          const start = minutesOf(s)
          return { ...it, _start: start, _end: Math.max(start + 25, sameDay(s, e) ? minutesOf(e) : 24 * 60) }
        }),
    ),
  ),
)

const boxHeight = (it) => Math.max(20, ((it._end - it._start) * H) / 60 - 2)
function boxStyle(it) {
  const width = 100 / it._cols
  return {
    top: `${(it._start * H) / 60}px`,
    height: `${boxHeight(it)}px`,
    left: `${it._col * width}%`,
    width: `calc(${width}% - 2px)`,
  }
}

function clickSlot(e, d) {
  const minutes = Math.floor((e.offsetY / H) * 2) * 30
  emit('create', d, Math.min(minutes, 23 * 60 + 30))
}

// ---- drag to move (pointer events); a click without movement opens the card
const drag = ref(null)
const previewStart = computed(() => {
  if (!drag.value) return null
  const d = props.days[drag.value.day]
  return `${ymd(d)} ${pad(Math.floor(drag.value.minutes / 60))}:${pad(drag.value.minutes % 60)}:00`
})

function pointerDown(e, it, dayIndex) {
  if (e.button !== 0) return
  const box = e.currentTarget
  const rect = box.getBoundingClientRect()
  drag.value = {
    id: it.id, item: it, x: e.clientX, y: e.clientY, startDay: dayIndex, day: dayIndex,
    startMinutes: it._start, minutes: it._start, height: boxHeight(it), moved: false, rect,
  }
  box.setPointerCapture?.(e.pointerId)
  box.addEventListener('pointermove', pointerMove)
  box.addEventListener('pointerup', pointerUp, { once: true })
  box.addEventListener('pointercancel', pointerCancel, { once: true })
}

function pointerMove(e) {
  const d = drag.value
  if (!d) return
  const dx = e.clientX - d.x
  const dy = e.clientY - d.y
  if (!d.moved && Math.abs(dx) + Math.abs(dy) < 5) return
  if (!d.item.movable) return
  d.moved = true
  const colWidth = cols.value[0]?.offsetWidth || 1
  const shiftDays = props.days.length > 1 ? Math.round(dx / colWidth) : 0
  d.day = Math.min(props.days.length - 1, Math.max(0, d.startDay + shiftDays))
  const minutes = d.startMinutes + Math.round(((dy / H) * 60) / SNAP) * SNAP
  d.minutes = Math.min(24 * 60 - SNAP, Math.max(0, minutes))
}

function pointerUp(e) {
  const d = drag.value
  e.currentTarget?.removeEventListener('pointermove', pointerMove)
  drag.value = null
  if (!d) return
  if (!d.moved) {
    emit('open', d.item, d.rect)
    return
  }
  if (d.day !== d.startDay || d.minutes !== d.startMinutes) {
    const day = props.days[d.day]
    emit('move', d.item, `${ymd(day)} ${pad(Math.floor(d.minutes / 60))}:${pad(d.minutes % 60)}:00`)
  }
}

function pointerCancel(e) {
  e.currentTarget?.removeEventListener('pointermove', pointerMove)
  drag.value = null
}
</script>
