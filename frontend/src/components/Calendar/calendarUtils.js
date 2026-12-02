// Shared helpers for the CRM calendar (pages/Calendar.vue): dates (weeks start on Monday), meeting kinds and icons,
// and the side-by-side layout of overlapping meetings in the day / week grid.
import LucideBuilding from '~icons/lucide/building-2'
import LucideHourglass from '~icons/lucide/hourglass'
import LucidePhone from '~icons/lucide/phone'
import LucideStore from '~icons/lucide/store'
import LucideVideo from '~icons/lucide/video'
import LucideCalendar from '~icons/lucide/calendar'

export const ICONS = {
  video: LucideVideo,
  office: LucideBuilding,
  shop: LucideStore,
  request: LucideHourglass,
  phone: LucidePhone,
  calendar: LucideCalendar,
}

export const pad = (n) => String(n).padStart(2, '0')
export const ymd = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
export const parse = (s) => new Date(String(s).replace(' ', 'T'))
export const addDays = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n)
export const startOfDay = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate())
export const sameDay = (a, b) => ymd(a) === ymd(b)
export const minutesOf = (d) => d.getHours() * 60 + d.getMinutes()

export function startOfWeek(d) {
  const day = (d.getDay() + 6) % 7 // Monday = 0
  return addDays(startOfDay(d), -day)
}

export function monthGridStart(d) {
  return startOfWeek(new Date(d.getFullYear(), d.getMonth(), 1))
}

export function timeLabel(d, short = false) {
  const h = d.getHours()
  const m = d.getMinutes()
  const suffix = h < 12 ? 'AM' : 'PM'
  const hour = h % 12 || 12
  if (short) return m ? `${hour}:${pad(m)}${suffix[0].toLowerCase()}` : `${hour}${suffix[0].toLowerCase()}`
  return `${hour}:${pad(m)} ${suffix}`
}

export function dayTitle(d, opts = { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }) {
  return d.toLocaleDateString(undefined, opts)
}

// Side by side when they overlap: each meeting gets a column within its cluster (greedy, by start time).
export function layoutDay(items) {
  const sorted = [...items].sort((a, b) => a._start - b._start || b._end - a._end)
  const out = []
  let cluster = []
  let clusterEnd = 0
  const flush = () => {
    const cols = []
    for (const it of cluster) {
      let c = cols.findIndex((end) => end <= it._start)
      if (c < 0) {
        c = cols.length
        cols.push(0)
      }
      cols[c] = it._end
      it._col = c
    }
    for (const it of cluster) it._cols = cols.length
    out.push(...cluster)
    cluster = []
  }
  for (const it of sorted) {
    if (cluster.length && it._start >= clusterEnd) flush()
    cluster.push(it)
    clusterEnd = Math.max(clusterEnd, it._end)
  }
  if (cluster.length) flush()
  return out
}

export const COLOURS = ['blue', 'green', 'violet', 'orange', 'cyan', 'pink', 'amber', 'gray']
