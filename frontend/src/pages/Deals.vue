<template>
  <LayoutHeader>
    <template #left-header>
      <ViewBreadcrumbs v-model="viewControls" routeName="Deals" />
    </template>
    <template #right-header>
      <CustomActions
        v-if="dealsListView?.customListActions"
        :actions="dealsListView.customListActions"
      />
      <Button
        variant="solid"
        :label="__('Create')"
        iconLeft="plus"
        @click="showDealModal = true"
      />
    </template>
  </LayoutHeader>
  <ViewControls
    ref="viewControls"
    v-model="deals"
    v-model:loadMore="loadMore"
    v-model:resizeColumn="triggerResize"
    v-model:updatedPageCount="updatedPageCount"
    doctype="CRM Deal"
    :options="{
      allowedViews: ['list', 'group_by', 'kanban'],
    }"
  />
  <KanbanView
    v-if="route.params.viewType == 'kanban'"
    v-model="deals"
    :options="{
      getRoute: (row) => ({
        name: 'Deal',
        params: { dealId: row.name },
        query: { view: route.query.view, viewType: route.params.viewType },
      }),
      onNewClick: (column) => onNewClick(column),
      onCardClick: (row) => openCard(row.name),
      onMarkerClick: (row, marker) => openCard(row.name, marker.tab),
      background: boardBackground,
    }"
    @update="(data) => viewControls.updateKanbanSettings(data)"
    @loadMore="(columnName) => viewControls.loadMoreKanban(columnName)"
  >
    <template #title="{ titleField, itemName }">
      <div class="flex gap-2 items-center">
        <div v-if="titleField === 'status'">
          <IndicatorIcon :class="getRow(itemName, titleField).color" />
        </div>
        <div
          v-else-if="
            titleField === 'organization' && getRow(itemName, titleField).label
          "
        >
          <Avatar
            class="flex items-center"
            :image="getRow(itemName, titleField).logo"
            :label="getRow(itemName, titleField).label"
            size="sm"
          />
        </div>
        <div
          v-else-if="
            titleField === 'deal_owner' &&
            getRow(itemName, titleField).full_name
          "
        >
          <Avatar
            class="flex items-center"
            :image="getRow(itemName, titleField).user_image"
            :label="getRow(itemName, titleField).full_name"
            size="sm"
          />
        </div>
        <div
          v-if="
            [
              'modified',
              'creation',
              'first_response_time',
              'first_responded_on',
              'response_by',
            ].includes(titleField)
          "
          class="truncate text-base"
        >
          <Tooltip :text="getRow(itemName, titleField).label">
            <div>{{ getRow(itemName, titleField).timeAgo }}</div>
          </Tooltip>
        </div>
        <div v-else-if="titleField === 'sla_status'" class="truncate text-base">
          <Badge
            v-if="getRow(itemName, titleField).value"
            :variant="'subtle'"
            :theme="getRow(itemName, titleField).color"
            size="md"
            :label="getRow(itemName, titleField).value"
          />
        </div>
        <div
          v-else-if="getRow(itemName, titleField).label"
          class="truncate text-base"
        >
          {{ getRow(itemName, titleField).label }}
        </div>
        <div v-else class="text-ink-gray-4">{{ __('No Title') }}</div>
      </div>
    </template>

    <template #fields="{ fieldName, itemName }">
      <div
        v-if="getRow(itemName, fieldName).label"
        class="truncate flex items-center gap-1.5"
      >
        <div v-if="fieldName === 'status'">
          <IndicatorIcon :class="getRow(itemName, fieldName).color" />
        </div>
        <div v-else-if="fieldName === 'organization'">
          <Avatar
            v-if="getRow(itemName, fieldName).label"
            class="flex items-center"
            :image="getRow(itemName, fieldName).logo"
            :label="getRow(itemName, fieldName).label"
            size="xs"
          />
        </div>
        <div v-else-if="fieldName === 'deal_owner'">
          <Avatar
            v-if="getRow(itemName, fieldName).full_name"
            class="flex items-center"
            :image="getRow(itemName, fieldName).user_image"
            :label="getRow(itemName, fieldName).full_name"
            size="xs"
          />
        </div>
        <div
          v-if="fieldName === 'creation' && getRow(itemName, fieldName).age"
          class="truncate text-base"
        >
          <Tooltip :text="__('Age: days since it was created')">
            <Badge
              variant="subtle"
              :theme="getRow(itemName, fieldName).color"
              size="sm"
              :label="getRow(itemName, fieldName).label"
            />
          </Tooltip>
        </div>
        <div
          v-else-if="
            [
              'modified',
              'creation',
              'first_response_time',
              'first_responded_on',
              'response_by',
            ].includes(fieldName)
          "
          class="truncate text-base"
        >
          <Tooltip :text="getRow(itemName, fieldName).label">
            <div>{{ getRow(itemName, fieldName).timeAgo }}</div>
          </Tooltip>
        </div>
        <div v-else-if="fieldName === 'labels'" class="w-full">
          <LabelChips :names="getRow(itemName, fieldName).names" size="sm" />
        </div>
        <div
          v-else-if="
            fieldName.endsWith('_due') ||
            fieldName.endsWith('_badge') ||
            ['lead_temperature', 'source'].includes(fieldName)
          "
          class="truncate text-base"
        >
          <Badge
            v-if="getRow(itemName, fieldName).label"
            variant="subtle"
            :theme="getRow(itemName, fieldName).color || 'gray'"
            size="sm"
            :label="getRow(itemName, fieldName).label"
          />
        </div>
        <div v-else-if="fieldName === 'sla_status'" class="truncate text-base">
          <Badge
            v-if="getRow(itemName, fieldName).value"
            :variant="'subtle'"
            :theme="getRow(itemName, fieldName).color"
            size="sm"
            :label="getRow(itemName, fieldName).value"
          />
        </div>
        <div
          v-else-if="fieldName === '_assign'"
          class="flex items-center truncate"
        >
          <MultipleAvatar
            :avatars="getRow(itemName, fieldName).label"
            size="xs"
          />
        </div>
        <div v-else class="truncate text-base">
          {{ getRow(itemName, fieldName).label }}
        </div>
      </div>
    </template>

    <template #hover-actions="{ itemName }">
      <Dropdown :options="quickActions(itemName)" placement="right">
        <Button
          size="sm"
          variant="outline"
          icon="edit-2"
          class="!rounded-full bg-surface-base shadow-sm"
          :aria-label="__('Quick actions')"
        />
      </Dropdown>
    </template>
    <template #actions="{ itemName }">
      <div class="flex gap-2 items-center justify-between">
        <div class="flex min-h-5 items-center gap-2.5 text-xs text-ink-gray-5">
          <span
            v-if="getRow(itemName, '_email_count').label"
            class="inline-flex items-center gap-1"
          >
            <EmailAtIcon class="size-3.5" />{{ getRow(itemName, '_email_count').label }}
          </span>
          <span
            v-if="getRow(itemName, '_note_count').label"
            class="inline-flex items-center gap-1"
          >
            <NoteIcon class="size-3.5" />{{ getRow(itemName, '_note_count').label }}
          </span>
          <span
            v-if="getRow(itemName, '_task_count').label"
            class="inline-flex items-center gap-1"
          >
            <TaskIcon class="size-3.5" />{{ getRow(itemName, '_task_count').label }}
          </span>
          <span
            v-if="getRow(itemName, '_comment_count').label"
            class="inline-flex items-center gap-1"
          >
            <CommentIcon class="size-3.5" />{{ getRow(itemName, '_comment_count').label }}
          </span>
        </div>
        <Dropdown
          class="flex items-center gap-2"
          :options="actions(itemName)"
          variant="ghost"
          @click.stop.prevent
        >
          <Button icon="lucide-plus" variant="ghost" size="sm" />
        </Dropdown>
      </div>
    </template>
  </KanbanView>
  <QuickLabelsDialog
    v-if="quickLabels"
    :key="quickLabels"
    doctype="CRM Deal"
    :name="quickLabels"
    @close="onQuickLabelsClose"
  />
  <CardModal
    v-if="route.params.viewType == 'kanban' && route.query.card"
    :key="route.query.card"
    doctype="CRM Deal"
    :name="route.query.card"
    @close="closeCard"
  />
  <DealsListView
    v-else-if="deals.data && rows.length"
    ref="dealsListView"
    v-model="deals.data.page_length_count"
    v-model:list="deals"
    :rows="rows"
    :columns="columns"
    :options="{
      showTooltip: false,
      resizeColumn: true,
      rowCount: deals.data.row_count,
      totalCount: deals.data.total_count,
    }"
    @loadMore="() => loadMore++"
    @columnWidthUpdated="() => triggerResize++"
    @updatePageCount="(count) => (updatedPageCount = count)"
    @applyFilter="(data) => viewControls.applyFilter(data)"
    @applyLikeFilter="(data) => viewControls.applyLikeFilter(data)"
    @likeDoc="(data) => viewControls.likeDoc(data)"
    @selectionsChanged="
      (selections) => viewControls.updateSelections(selections)
    "
  />
  <EmptyState
    v-else-if="deals.data && !rows.length"
    name="Deals"
    :icon="DealsIcon"
  />
  <DealModal
    v-if="showDealModal"
    v-model="showDealModal"
    :defaults="defaults"
  />
</template>

<script setup>
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import MultipleAvatar from '@/components/MultipleAvatar.vue'
import CustomActions from '@/components/CustomActions.vue'
import EmailAtIcon from '@/components/Icons/EmailAtIcon.vue'
import PhoneIcon from '@/components/Icons/PhoneIcon.vue'
import NoteIcon from '@/components/Icons/NoteIcon.vue'
import TaskIcon from '@/components/Icons/TaskIcon.vue'
import CommentIcon from '@/components/Icons/CommentIcon.vue'
import IndicatorIcon from '@/components/Icons/IndicatorIcon.vue'
import DealsIcon from '@/components/Icons/DealsIcon.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import DealsListView from '@/components/ListViews/DealsListView.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'
import KanbanView from '@/components/Kanban/KanbanView.vue'
import DealModal from '@/components/Modals/DealModal.vue'
import ViewControls from '@/components/ViewControls.vue'
import { useDoctypeModal } from '@/composables/doctypeModal'
import { getMeta } from '@/stores/meta'
import { globalStore } from '@/stores/global'
import { usersStore } from '@/stores/users'
import { organizationsStore } from '@/stores/organizations'
import { statusesStore } from '@/stores/statuses'
import { callEnabled } from '@/composables/telephony'
import { formatDate, timeAgo, website, formatTime, dueBadge, ageBadge, parseBadge } from '@/utils'
import CardModal from '@/components/Modals/CardModal.vue'
import { useKanbanRefresh } from '@/composables/kanbanRefresh'
import QuickLabelsDialog from '@/components/Labels/QuickLabelsDialog.vue'
import { viewsStore } from '@/stores/views'
import LabelChips from '@/components/Labels/LabelChips.vue'
import { parseLabels } from '@/stores/labels'
import { timestampCell } from '@/composables/useTimelinePreferences'
import { useOnboarding, useTelemetry } from 'frappe-ui/frappe'
import { useBroadcast } from '@/composables/useBroadcast'
import { Tooltip, Avatar, Dropdown } from 'frappe-ui'
import { useRoute, useRouter } from 'vue-router'
import { ref, reactive, computed, h, watch } from 'vue'

const { getFormattedPercent, getFormattedFloat, getFormattedCurrency } =
  getMeta('CRM Deal')
const { makeCall } = globalStore()
const { getUser } = usersStore()
const { getOrganization } = organizationsStore()
const { getDealStatus } = statusesStore()
const { updateOnboardingStep } = useOnboarding('frappecrm')
const { capture } = useTelemetry()
const { showModal } = useDoctypeModal()
const { on } = useBroadcast()

const route = useRoute()
const router = useRouter()

const dealsListView = ref(null)
const showDealModal = ref(false)

on('trigger_deal_create', (data) => {
  showDealModal.value = Boolean(data)
})

const defaults = reactive({})

// deals data is loaded in the ViewControls component
const deals = ref({})

// Kanban cards open in place (CardModal) via ?card=; Back or close removes it.
function openCard(name, tab) {
  router.push({ query: { ...route.query, card: name }, hash: tab ? '#' + tab : '' })
}

// a card changed outside the board (e.g. a WhatsApp message came in or was read): refresh quietly
useKanbanRefresh('CRM Deal', deals)

// Trello-style board: background from the kanban view, quick actions on card hover.
const { getView: getBoardView } = viewsStore()
const boardBackground = computed(
  () => getBoardView(route.query.view, 'kanban', 'CRM Deal')?.kanban_background || null,
)
const quickLabels = ref(null)

function quickActions(name) {
  return [
    { label: __('Open card'), icon: 'maximize-2', onClick: () => openCard(name) },
    { label: __('Edit labels'), icon: 'tag', onClick: () => (quickLabels.value = name) },
    {
      label: __('Open in new tab'),
      icon: 'external-link',
      onClick: () =>
        window.open(
          router.resolve({ name: 'Deal', params: { dealId: name } }).href,
          '_blank',
        ),
    },
  ]
}

function onQuickLabelsClose() {
  quickLabels.value = null
  deals.value?.reload?.()
}

function closeCard() {
  if (!route.query.card) return
  const { card, ...query } = route.query
  router.replace({ query, hash: '' })
}

watch(
  () => route.query.card,
  (card, previous) => {
    // after the closed card is off the screen and torn down, not in the same burst of work
    if (previous && !card) setTimeout(() => !route.query.card && deals.value?.reload?.(), 350)
  },
)
const loadMore = ref(1)
const triggerResize = ref(1)
const updatedPageCount = ref(20)
const viewControls = ref(null)

function getRow(name, field) {
  function getValue(value) {
    if (value && typeof value === 'object' && !Array.isArray(value)) {
      return value
    }
    return { label: value }
  }
  return getValue(rows.value?.find((row) => row.name == name)[field])
}

// Rows
const rows = computed(() => {
  if (!deals.value?.data?.data) return []
  if (deals.value.data.view_type === 'group_by') {
    if (!deals.value?.data.group_by_field?.fieldname) return []
    return getGroupedByRows(
      deals.value?.data.data,
      deals.value?.data.group_by_field,
      deals.value.data.columns,
    )
  } else if (deals.value.data.view_type === 'kanban') {
    return getKanbanRows(deals.value.data.data, deals.value.data.fields)
  } else {
    return parseRows(deals.value?.data.data, deals.value.data.columns)
  }
})

const columns = computed(() => {
  let _columns = deals.value?.data?.columns || []

  if (_columns.length) {
    _columns = _columns.map((col, index) => {
      if (index === _columns.length - 1) {
        return { ...col, align: 'right' }
      }
      return col
    })
  }

  return _columns
})

function getGroupedByRows(listRows, groupByField, columns) {
  let groupedRows = []

  groupByField.options?.forEach((option) => {
    let filteredRows

    if (!option) {
      filteredRows = listRows.filter((row) => !row[groupByField.fieldname])
    } else {
      filteredRows = listRows.filter(
        (row) => row[groupByField.fieldname] == option,
      )
    }

    let groupDetail = {
      label: groupByField.label,
      group: option || __(' '),
      collapsed: false,
      rows: parseRows(filteredRows, columns),
    }
    if (groupByField.fieldname == 'status') {
      groupDetail.icon = () =>
        h(IndicatorIcon, {
          class: getDealStatus(option)?.color,
        })
    }
    groupedRows.push(groupDetail)
  })

  return groupedRows || listRows
}

function getKanbanRows(data, columns) {
  let _rows = []
  data.forEach((column) => {
    column.data?.forEach((row) => {
      _rows.push(row)
    })
  })
  return parseRows(_rows, columns)
}

function parseRows(rows, columns = []) {
  let view_type = deals.value.data.view_type
  let key = view_type === 'kanban' ? 'fieldname' : 'key'
  let type = view_type === 'kanban' ? 'fieldtype' : 'type'

  return rows.map((deal) => {
    let _rows = {}
    deals.value.data.rows.forEach((row) => {
      if (!row) return // an empty entry in a saved view must not break the list
      _rows[row] = deal[row]

      let fieldType = columns?.find((col) => (col[key] || col.value) == row)?.[
        type
      ]

      if (
        fieldType &&
        ['Date', 'Datetime'].includes(fieldType) &&
        !['modified', 'creation'].includes(row)
      ) {
        _rows[row] = formatDate(deal[row], '', true, fieldType == 'Datetime')
        if (row.endsWith('_due')) _rows[row] = dueBadge(deal[row], _rows[row])
      }

      if (row == 'lead_temperature' && deal[row]) {
        _rows[row] = { label: deal[row], color: { Hot: 'red', Warm: 'orange', Cold: 'blue' }[deal[row]] || 'gray' }
      }
      if (row == 'labels') {
        const names = parseLabels(deal[row])
        _rows[row] = { label: names.join(', '), names }
      }
      // an app's card badge: a Data field ending in _badge holding "colour|text" (e.g. the demo state)
      if (row.endsWith('_badge')) {
        _rows[row] = parseBadge(deal[row])
      }
      if (row == 'source' && deal[row]) {
        _rows[row] = { label: deal[row], color: 'gray' }
      }

      if (fieldType && fieldType == 'Currency') {
        _rows[row] = getFormattedCurrency(row, deal)
      }

      if (fieldType && fieldType == 'Float') {
        _rows[row] = getFormattedFloat(row, deal)
      }

      if (fieldType && fieldType == 'Percent') {
        _rows[row] = getFormattedPercent(row, deal)
      }

      if (row == 'organization') {
        _rows[row] = {
          label: deal.organization,
          logo: getOrganization(deal.organization)?.organization_logo,
        }
      } else if (row === 'website') {
        _rows[row] = website(deal.website)
      } else if (row == 'status') {
        _rows[row] = {
          label: deal.status,
          color: getDealStatus(deal.status)?.color,
        }
      } else if (row == 'sla_status') {
        let value = deal.sla_status
        let tooltipText = value
        let color =
          deal.sla_status == 'Failed'
            ? 'red'
            : deal.sla_status == 'Fulfilled'
              ? 'green'
              : 'orange'
        if (value == 'First Response Due' || value == 'Rolling Response Due') {
          value = __(timeAgo(deal.response_by))
          tooltipText = formatDate(deal.response_by)
          if (new Date(deal.response_by) < new Date()) {
            color = 'red'
          }
        }
        _rows[row] = {
          label: tooltipText,
          value: value,
          color: color,
        }
      } else if (row == 'deal_owner') {
        _rows[row] = {
          label: deal.deal_owner && getUser(deal.deal_owner).full_name,
          ...(deal.deal_owner && getUser(deal.deal_owner)),
        }
      } else if (row == '_assign') {
        let assignees = JSON.parse(deal._assign || '[]')
        _rows[row] = assignees.map((user) => ({
          name: user,
          image: getUser(user).user_image,
          label: getUser(user).full_name,
        }))
      } else if (['modified', 'creation'].includes(row)) {
        _rows[row] = timestampCell(deal[row])
        if (row == 'creation' && view_type === 'kanban') {
          const type = getDealStatus(deal.status)?.type
          _rows[row] = ageBadge(deal[row], ['Won', 'Lost'].includes(type))
        }
      } else if (
        ['first_response_time', 'first_responded_on', 'response_by'].includes(
          row,
        )
      ) {
        let field = row == 'response_by' ? 'response_by' : 'first_responded_on'
        _rows[row] = {
          label: deal[field] ? formatDate(deal[field]) : '',
          timeAgo: deal[row]
            ? row == 'first_response_time'
              ? formatTime(deal[row])
              : __(timeAgo(deal[row]))
            : '',
        }
      }
    })
    _rows['_email_count'] = deal._email_count
    _rows['_note_count'] = deal._note_count
    _rows['_task_count'] = deal._task_count
    _rows['_comment_count'] = deal._comment_count
    return _rows
  })
}

function onNewClick(column) {
  let column_field = deals.value.params.column_field

  if (column_field) {
    defaults[column_field] = column.column.name
  }

  showDealModal.value = true
}

function actions(itemName) {
  let mobile_no = getRow(itemName, 'mobile_no')?.label || ''
  let actions = [
    {
      icon: h(PhoneIcon, { class: 'h-4 w-4' }),
      label: __('Make a Call'),
      onClick: () => makeCall(mobile_no),
      condition: () => mobile_no && callEnabled.value,
    },
    {
      icon: h(NoteIcon, { class: 'h-4 w-4' }),
      label: __('New Note'),
      onClick: () => showNote(itemName),
    },
    {
      icon: h(TaskIcon, { class: 'h-4 w-4' }),
      label: __('New Task'),
      onClick: () => showTask(itemName),
    },
  ]
  return actions.filter((action) =>
    action.condition ? action.condition() : true,
  )
}

function showNote(name) {
  showModal({
    doctype: 'FCRM Note',
    title: 'Note',
    defaults: {
      reference_doctype: 'CRM Deal',
      reference_docname: name,
    },
    callbacks: {
      afterInsert: (d) => after(d, true),
      afterUpdate: after,
    },
  })
}

function showTask(name) {
  showModal({
    doctype: 'CRM Task',
    title: 'Task',
    defaults: {
      reference_doctype: 'CRM Deal',
      reference_docname: name,
    },
    callbacks: {
      afterInsert: (d) => after(d, true),
      afterUpdate: after,
    },
  })
}

function after(d, isNew = false) {
  let a = d.doctype == 'CRM Task' ? 'task' : 'note'
  if (isNew) {
    updateOnboardingStep('create_first_' + a)
    capture(a + '_created')
  } else {
    capture(a + '_updated')
  }
}
</script>
