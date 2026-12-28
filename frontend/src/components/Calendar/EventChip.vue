<!--
  One meeting in the day / week grid: the rep's colour as the left bar and a light tint, then
  time · type, the customer, the rep (as the height allows). Requests are dashed, done meetings faded with a tick,
  no-shows struck through, a demo whose time passed without a result gets an amber dot.
-->
<template>
  <div
    class="cal-chip"
    :class="[
      `cal-${item.color || 'gray'}`,
      {
        'cal-request': item.kind === 'request',
        'cal-done': item.status === 'done',
        'cal-noshow': item.status === 'no_show',
        'cal-active': active,
        'cursor-grab': item.movable,
      },
    ]"
    :title="tooltip"
  >
    <div v-if="lines === 1" class="flex min-w-0 items-center gap-1">
      <component :is="icon" class="size-3 shrink-0 opacity-80" />
      <span class="truncate"><b class="font-semibold">{{ time }}</b> {{ item.title }}</span>
    </div>
    <template v-else>
      <div class="flex min-w-0 items-center gap-1 text-[11px] opacity-90">
        <component :is="icon" class="size-3 shrink-0" />
        <span class="truncate">{{ time }} · {{ item.type_label }}</span>
        <LucideSparkles v-if="item.tag" class="size-3 shrink-0" :title="__(item.tag)" />
        <LucideCheck v-if="item.status === 'done'" class="size-3 shrink-0" />
        <span v-if="item.result_due" class="cal-result-dot" :title="__('Time passed: mark the result')" />
      </div>
      <div class="truncate font-semibold">{{ item.title }}</div>
      <div v-if="lines >= 3" class="truncate text-[11px] opacity-80">
        {{ item.subtitle || item.person_name }}
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import LucideCheck from '~icons/lucide/check'
import LucideSparkles from '~icons/lucide/sparkles'
import { ICONS, parse, timeLabel } from './calendarUtils'

const props = defineProps({
  item: { type: Object, required: true },
  height: { type: Number, default: 60 },
  active: { type: Boolean, default: false },
})

const icon = computed(() => ICONS[props.item.icon] || ICONS.calendar)
const time = computed(() => timeLabel(parse(props.item.start), props.height < 40))
const lines = computed(() => (props.height < 40 ? 1 : props.height < 62 ? 2 : 3))
const tooltip = computed(() =>
  [`${timeLabel(parse(props.item.start))} – ${timeLabel(parse(props.item.end))}`, props.item.type_label, props.item.title,
    props.item.subtitle, props.item.person_name, props.item.tag && __(props.item.tag)].filter(Boolean).join('\n'),
)
</script>
