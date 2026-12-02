<!-- The sidebar's small month: pick a day; the days of the current view are highlighted. -->
<template>
  <div class="select-none">
    <div class="mb-1 flex items-center justify-between">
      <span class="text-sm font-medium text-ink-gray-8">{{ title }}</span>
      <div class="flex">
        <button class="cal-icon-btn" :aria-label="__('Previous month')" @click="shift(-1)">
          <LucideChevronLeft class="size-4" />
        </button>
        <button class="cal-icon-btn" :aria-label="__('Next month')" @click="shift(1)">
          <LucideChevronRight class="size-4" />
        </button>
      </div>
    </div>
    <div class="grid grid-cols-7 text-center text-[11px] text-ink-gray-5">
      <span v-for="(d, i) in weekdays" :key="i" class="py-1">{{ d }}</span>
    </div>
    <div class="grid grid-cols-7 text-center text-xs">
      <button
        v-for="d in days"
        :key="d.key"
        class="cal-focus mx-auto my-px flex size-7 items-center justify-center rounded-full transition-colors duration-150"
        :class="[
          d.today
            ? 'cal-today font-semibold'
            : d.inView
              ? 'bg-surface-gray-3 text-ink-gray-9'
              : d.inMonth
                ? 'text-ink-gray-8 hover:bg-surface-gray-2'
                : 'text-ink-gray-4 hover:bg-surface-gray-2',
        ]"
        :aria-label="d.label"
        @click="$emit('pick', d.date)"
      >
        {{ d.date.getDate() }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import LucideChevronLeft from '~icons/lucide/chevron-left'
import LucideChevronRight from '~icons/lucide/chevron-right'
import { addDays, monthGridStart, sameDay, ymd } from './calendarUtils'

const props = defineProps({
  date: { type: Date, required: true },
  rangeStart: { type: Date, default: null },
  rangeEnd: { type: Date, default: null },
})
defineEmits(['pick'])

const month = ref(new Date(props.date.getFullYear(), props.date.getMonth(), 1))
watch(
  () => props.date,
  (d) => (month.value = new Date(d.getFullYear(), d.getMonth(), 1)),
)

const weekdays = ['M', 'T', 'W', 'T', 'F', 'S', 'S']
const title = computed(() => month.value.toLocaleDateString(undefined, { month: 'long', year: 'numeric' }))

function shift(n) {
  month.value = new Date(month.value.getFullYear(), month.value.getMonth() + n, 1)
}

const days = computed(() => {
  const start = monthGridStart(month.value)
  const today = new Date()
  return Array.from({ length: 42 }, (_, i) => {
    const date = addDays(start, i)
    return {
      key: ymd(date),
      date,
      today: sameDay(date, today),
      inMonth: date.getMonth() === month.value.getMonth(),
      inView: props.rangeStart && props.rangeEnd && date >= props.rangeStart && date <= props.rangeEnd,
      label: date.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long' }),
    }
  })
})
</script>
