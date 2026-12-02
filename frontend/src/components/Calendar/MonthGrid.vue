<!-- Month grid: six weeks, up to three meetings a day as compact rows (rep dot, time, customer), "+N more" opens the day. -->
<template>
  <div class="flex h-full flex-col overflow-hidden">
    <div class="grid grid-cols-7 border-b border-outline-gray-2">
      <span
        v-for="w in weekdays"
        :key="w"
        class="py-2 text-center text-[11px] font-medium uppercase tracking-wide text-ink-gray-5"
      >
        {{ w }}
      </span>
    </div>
    <div class="grid flex-1 grid-cols-7 grid-rows-6 overflow-hidden">
      <div
        v-for="cell in cells"
        :key="cell.key"
        class="flex min-h-0 flex-col gap-px overflow-hidden border-b border-l border-outline-gray-1 p-1"
        :class="[cell.weekend ? 'bg-surface-gray-1' : '', cell.inMonth ? '' : 'opacity-60']"
        @click.self="$emit('create', cell.date, 11 * 60)"
      >
        <button
          class="cal-focus mx-auto mb-0.5 flex size-6 items-center justify-center rounded-full text-xs transition-colors duration-150"
          :class="cell.today ? 'cal-today font-semibold' : 'text-ink-gray-7 hover:bg-surface-gray-2'"
          @click="$emit('day', cell.date)"
        >
          {{ cell.date.getDate() }}
        </button>
        <button
          v-for="it in cell.items.slice(0, cell.items.length > 4 ? 3 : 4)"
          :key="it.id"
          class="cal-row cal-focus"
          :class="[`cal-${it.color || 'gray'}`, { 'cal-done': it.status === 'done', 'cal-noshow': it.status === 'no_show', 'cal-request': it.kind === 'request' }]"
          :title="`${timeLabel(parse(it.start))} · ${it.type_label} · ${it.title}${it.person_name ? ' · ' + it.person_name : ''}`"
          @click="(e) => $emit('open', it, e.currentTarget.getBoundingClientRect())"
        >
          <span class="cal-dot" />
          <span class="shrink-0 tabular-nums text-ink-gray-6">{{ timeLabel(parse(it.start), true) }}</span>
          <span class="truncate text-ink-gray-8">{{ it.title }}</span>
        </button>
        <button
          v-if="cell.items.length > 4"
          class="cal-focus rounded px-1 text-left text-[11px] font-medium text-ink-gray-6 hover:bg-surface-gray-2"
          @click="$emit('day', cell.date)"
        >
          {{ __('+{0} more', [cell.items.length - 3]) }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { addDays, monthGridStart, parse, sameDay, timeLabel, ymd } from './calendarUtils'

const props = defineProps({
  date: { type: Date, required: true },
  items: { type: Array, default: () => [] },
})
defineEmits(['open', 'create', 'day'])

const weekdays = computed(() =>
  Array.from({ length: 7 }, (_, i) => addDays(monthGridStart(props.date), i).toLocaleDateString(undefined, { weekday: 'short' })),
)

const cells = computed(() => {
  const start = monthGridStart(props.date)
  const today = new Date()
  const byDay = {}
  for (const it of [...props.items].sort((a, b) => parse(a.start) - parse(b.start))) {
    ;(byDay[String(it.start).slice(0, 10)] ||= []).push(it)
  }
  return Array.from({ length: 42 }, (_, i) => {
    const date = addDays(start, i)
    return {
      key: ymd(date),
      date,
      today: sameDay(date, today),
      inMonth: date.getMonth() === props.date.getMonth(),
      weekend: date.getDay() === 0 || date.getDay() === 6,
      items: byDay[ymd(date)] || [],
    }
  })
})
</script>
