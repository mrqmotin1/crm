<!-- List view: the meetings of the next two weeks, grouped by day. -->
<template>
  <div class="h-full overflow-y-auto px-6 py-4">
    <div v-if="!groups.length" class="flex h-full flex-col items-center justify-center gap-2 text-ink-gray-5">
      <LucideCalendar class="size-8 opacity-60" />
      <span class="text-base">{{ __('No meetings in these two weeks') }}</span>
    </div>
    <section v-for="g in groups" :key="g.key" class="mb-5">
      <h3 class="sticky top-0 z-10 mb-1 flex items-baseline gap-2 bg-surface-base py-1">
        <span class="text-2xl font-semibold" :class="g.today ? 'cal-accent-text' : 'text-ink-gray-9'">{{ g.date.getDate() }}</span>
        <span class="text-sm uppercase tracking-wide text-ink-gray-5">
          {{ g.date.toLocaleDateString(undefined, { weekday: 'long', month: 'short' }) }}<span v-if="g.today"> · {{ __('Today') }}</span>
        </span>
      </h3>
      <button
        v-for="it in g.items"
        :key="it.id"
        class="cal-focus group flex w-full items-center gap-3 rounded-lg px-2 py-2 text-left transition-colors duration-150 hover:bg-surface-gray-2"
        :class="[`cal-${it.color || 'gray'}`, { 'cal-done': it.status === 'done', 'cal-noshow': it.status === 'no_show' }]"
        @click="(e) => $emit('open', it, e.currentTarget.getBoundingClientRect())"
      >
        <span class="w-28 shrink-0 text-sm tabular-nums text-ink-gray-6">
          {{ timeLabel(parse(it.start)) }} – {{ timeLabel(parse(it.end)) }}
        </span>
        <span class="cal-dot size-2.5 shrink-0" />
        <component :is="ICONS[it.icon] || ICONS.calendar" class="size-4 shrink-0 text-ink-gray-6" />
        <span class="min-w-0 flex-1">
          <span class="block truncate text-base font-medium text-ink-gray-9">{{ it.title }}</span>
          <span class="block truncate text-sm text-ink-gray-5">
            {{ it.type_label }}<span v-if="it.subtitle"> · {{ it.subtitle }}</span>
          </span>
        </span>
        <span class="hidden shrink-0 text-sm text-ink-gray-6 sm:block">{{ it.person_name }}</span>
        <span v-if="it.result_due" class="cal-result-dot shrink-0" :title="__('Time passed: mark the result')" />
        <Badge v-if="it.tag" theme="blue" :label="__(it.tag)" size="sm" />
        <Badge v-if="it.status === 'done'" theme="green" :label="__('Done')" size="sm" />
        <Badge v-else-if="it.status === 'no_show'" theme="gray" :label="__('Didn\'t join')" size="sm" />
        <Badge v-else-if="it.kind === 'request'" theme="orange" :label="__('Not confirmed')" size="sm" />
      </button>
    </section>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Badge } from 'frappe-ui'
import LucideCalendar from '~icons/lucide/calendar'
import { ICONS, parse, sameDay, timeLabel } from './calendarUtils'

const props = defineProps({ items: { type: Array, default: () => [] } })
defineEmits(['open'])

const groups = computed(() => {
  const today = new Date()
  const out = {}
  for (const it of [...props.items].sort((a, b) => parse(a.start) - parse(b.start))) {
    const key = String(it.start).slice(0, 10)
    out[key] ||= { key, date: parse(`${key} 00:00:00`), items: [], today: sameDay(parse(it.start), today) }
    out[key].items.push(it)
  }
  return Object.values(out)
})
</script>
