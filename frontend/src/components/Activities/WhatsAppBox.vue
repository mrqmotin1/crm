<!-- eslint-disable vue/no-v-html -->
<!--
  The reply box of a lead's / deal's WhatsApp tab, the same as the inbox's: when the record has a conversation it writes
  through it (the number the customer wrote to, the 24-hour rule) and offers the draft assistant (✨, language menu,
  undo). Without a conversation yet it falls back to a plain message to the record's mobile number.
-->
<template>
  <div class="wa-bar border-t">
    <div
      v-if="reply?.message"
      class="flex items-center justify-around gap-2 px-3 pt-2 sm:px-10"
    >
      <div
        class="mb-1 flex-1 cursor-pointer rounded border-0 border-l-4 border-green-500 bg-surface-gray-2 p-2 text-base text-ink-gray-5"
        :class="reply.type == 'Incoming' ? 'border-green-500' : 'border-blue-400'"
      >
        <div
          class="mb-1 text-sm-bold"
          :class="
            reply.type == 'Incoming' ? 'text-ink-green-5' : 'text-ink-blue-link'
          "
        >
          {{ reply.from_name || __('You') }}
        </div>
        <div
          class="max-h-12 overflow-hidden"
          v-html="sanitizeHTML(reply.message)"
        />
      </div>

      <Button variant="ghost" icon="lucide-x" @click="reply = {}" />
    </div>
    <div
      v-if="conv?.blocked"
      class="px-3 py-3 text-sm text-ink-gray-5 sm:px-10"
    >
      {{ __('This number is blocked. Unblock it in the WhatsApp inbox before writing to it.') }}
    </div>
    <div
      v-else-if="conv && !conv.can_send"
      class="px-3 py-3 text-sm text-ink-gray-5 sm:px-10"
    >
      {{ __("Receive-only: sending isn't switched on for this WhatsApp number yet.") }}
    </div>
    <div
      v-else-if="conv && !conv.window_open"
      class="px-3 py-3 text-sm text-ink-gray-5 sm:px-10"
    >
      {{ __('More than 24 hours since the customer last wrote: WhatsApp allows an approved template only (Send Template above).') }}
    </div>
    <div v-else class="flex items-end gap-2 px-3 py-2.5 sm:px-10" v-bind="$attrs">
      <div class="flex h-8 items-center gap-1">
        <FileUploader @success="(file) => uploadFile(file)">
          <template #default="{ openFileSelector }">
            <Dropdown :options="uploadOptions(openFileSelector)">
              <Button variant="ghost" icon="plus" />
            </Dropdown>
          </template>
        </FileUploader>
        <IconPicker
          v-slot="{ togglePopover }"
          v-model="emoji"
          @update:modelValue="
            () => {
              content += emoji
              $refs.textareaRef.el.focus()
              capture('whatsapp_emoji_added')
            }
          "
        >
          <Button variant="ghost" @click="togglePopover">
            <template #icon><SmileIcon class="size-4.5 text-ink-gray-5" /></template>
          </Button>
        </IconPicker>
        <template v-if="conv?.can_draft">
          <Button
            variant="ghost"
            :loading="drafting"
            :title="
              content.trim()
                ? __('Mona writes the message from what you typed (a draft or an instruction). You review and send it.')
                : __('Draft a reply with Mona (you review and send it)')
            "
            @click="draftReply()"
          >
            <template #icon><span aria-hidden="true">✨</span></template>
          </Button>
          <Dropdown :options="languageOptions">
            <Button
              variant="ghost"
              icon="globe"
              :disabled="drafting"
              :title="__('Mona writes it in the language you pick')"
            />
          </Dropdown>
          <Button
            v-if="beforeMona !== null"
            variant="ghost"
            icon="rotate-ccw"
            :title="__('Bring back what you typed')"
            @click="undoDraft"
          />
        </template>
      </div>
      <Textarea
        ref="textareaRef"
        v-model="content"
        variant="outline"
        class="wa-input min-h-8 w-full"
        :rows="rows"
        :placeholder="
          conv?.can_draft
            ? __('Type your message, or a draft or instruction for Mona and press ✨')
            : __('Type your message here...')
        "
        @focus="rows = 4"
        @blur="rows = content ? 4 : 1"
        @keydown.enter.exact.prevent="sendTextMessage"
      />
      <Button
        variant="solid"
        theme="green"
        class="!rounded-full"
        icon="send"
        :title="__('Send')"
        :loading="sending"
        :disabled="!content.trim()"
        @click="sendTextMessage"
      />
    </div>
  </div>
</template>

<script setup>
import IconPicker from '@/components/IconPicker.vue'
import SmileIcon from '@/components/Icons/SmileIcon.vue'
import { sanitizeHTML } from '@/utils'
import { useTelemetry } from 'frappe-ui/frappe'
import {
  call,
  createResource,
  Textarea,
  FileUploader,
  Dropdown,
  toast,
} from 'frappe-ui'
import { ref, computed, nextTick, watch } from 'vue'

defineOptions({ inheritAttrs: false })

const props = defineProps({
  doctype: { type: String, default: '' },
})

const doc = defineModel({ type: Object, default: () => ({}) })
const whatsapp = defineModel('whatsapp', { type: Object, default: () => ({}) })
const reply = defineModel('reply', { type: Object, default: () => ({}) })

const { capture } = useTelemetry()

const rows = ref(1)
const textareaRef = ref(null)
const emoji = ref('')
const content = ref('')
const fileType = ref('')
const sending = ref(false)
const drafting = ref(false)
const beforeMona = ref(null)

// the record's conversation (same as the inbox's): number, 24-hour window, draft assistant
const conversation = createResource({
  url: 'crm.api.whatsapp_inbox.record_conversation',
  makeParams: () => ({ doctype: props.doctype, name: doc.value?.name }),
  auto: Boolean(props.doctype && doc.value?.name),
})
const conv = computed(() => conversation.data || null)

watch(
  () => [props.doctype, doc.value?.name],
  ([doctype, name]) => doctype && name && conversation.reload(),
)
// a new message (often the customer's first, which opens the conversation and its window): look again
watch(
  () => whatsapp.value?.data?.length,
  () => props.doctype && doc.value?.name && conversation.reload(),
)

function show() {
  nextTick(() => textareaRef.value?.el?.focus())
}

function uploadFile(file) {
  whatsapp.value.attach = file.file_url
  whatsapp.value.content_type = fileType.value
  sendWhatsAppMessage()
  capture('whatsapp_upload_file')
}

function sendTextMessage() {
  if (!content.value.trim()) return
  sendWhatsAppMessage()
  textareaRef.value?.el?.blur()
  capture('whatsapp_send_message')
}

async function sendWhatsAppMessage() {
  const message = content.value
  const attach = whatsapp.value.attach || ''
  const content_type = whatsapp.value.content_type || 'text'
  const reply_to = reply.value?.name || ''
  content.value = ''
  beforeMona.value = null
  rows.value = 1
  fileType.value = ''
  whatsapp.value.attach = ''
  whatsapp.value.content_type = 'text'
  reply.value = {}
  sending.value = true
  try {
    if (conv.value?.name) {
      // like the inbox: from the number the customer wrote to
      await call('crm.api.whatsapp_inbox.send', {
        conversation: conv.value.name,
        message,
        attach,
        content_type,
        reply_to,
      })
    } else {
      await call('crm.api.whatsapp.create_whatsapp_message', {
        reference_doctype: props.doctype,
        reference_name: doc.value.name,
        message,
        to: doc.value.mobile_no,
        attach,
        reply_to,
        content_type,
      })
    }
    whatsapp.value.reload()
  } catch (error) {
    content.value = message
    toast.error(error.messages?.[0] || __('Failed to send WhatsApp message'))
  } finally {
    sending.value = false
  }
}

// Mona writes the reply (as in the inbox). Text already in the box goes to her as the rep's draft or instruction; a
// language picked from the menu is the language she writes in (none: the customer's language, or the one asked for).
const draftLanguages = ['English', 'Bangla', 'Banglish', 'Arabic', 'Hindi', 'Urdu']
const languageOptions = [
  { label: __("Customer's language"), onClick: () => draftReply() },
  ...draftLanguages.map((language) => ({
    label: __(language),
    onClick: () => draftReply(language),
  })),
]

async function draftReply(language) {
  if (drafting.value || !conv.value?.name) return
  const typed = content.value.trim()
  drafting.value = true
  try {
    const out = await call('crm.api.whatsapp_inbox.draft_reply', {
      conversation: conv.value.name,
      language: language || null,
      instruction: typed || null,
    })
    // the rep kept typing while Mona was writing: leave their box alone
    if (content.value.trim() !== typed) return
    if (out?.reply) {
      beforeMona.value = typed ? content.value : null
      content.value = out.reply
      rows.value = 4
    }
  } catch (e) {
    toast.error(e.messages?.[0] || __('Could not draft a reply'))
  } finally {
    drafting.value = false
  }
}

function undoDraft() {
  content.value = beforeMona.value
  beforeMona.value = null
}

function uploadOptions(openFileSelector) {
  return [
    {
      label: __('Upload Document'),
      icon: 'file',
      onClick: () => {
        fileType.value = 'document'
        openFileSelector()
      },
    },
    {
      label: __('Upload Image'),
      icon: 'image',
      onClick: () => {
        fileType.value = 'image'
        openFileSelector('image/*')
      },
    },
    {
      label: __('Upload Video'),
      icon: 'video',
      onClick: () => {
        fileType.value = 'video'
        openFileSelector('video/*')
      },
    },
  ]
}

watch(reply, (value) => {
  if (value?.message) {
    show()
  }
})

defineExpose({ show })
</script>
