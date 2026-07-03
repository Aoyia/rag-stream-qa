<script setup lang="ts">
import { ref, computed } from 'vue'
import { IconSend } from '@arco-design/web-vue/es/icon'

const props = defineProps<{
  disabled?: boolean
  loading?: boolean
  placeholder?: string
}>()

const emit = defineEmits<{
  (e: 'send', value: string): void
}>()

const inputValue = ref('')

const canSend = computed(() => {
  return inputValue.value.trim().length > 0 && !props.disabled && !props.loading
})

function handleSend() {
  const text = inputValue.value.trim()
  if (!text || props.disabled || props.loading) return
  emit('send', text)
  inputValue.value = ''
}

function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    handleSend()
  }
}
</script>

<template>
  <div class="chat-input-container">
    <div class="chat-input-wrapper" :class="{ 'is-disabled': disabled }">
      <a-textarea
        v-model="inputValue"
        :placeholder="placeholder || '输入你的问题，按 Enter 发送，Shift+Enter 换行'"
        :disabled="disabled"
        :auto-size="{ minRows: 1, maxRows: 6 }"
        class="chat-input"
        @keydown="handleKeydown"
      />
      <a-button
        type="primary"
        shape="circle"
        class="send-btn"
        :disabled="!canSend"
        @click="handleSend"
        title="发送"
      >
        <template #icon>
          <icon-send />
        </template>
      </a-button>
    </div>
  </div>
</template>

<style scoped>
.chat-input-container {
  padding: 0;
  background: transparent;
  border-top: none;
}

.chat-input-wrapper {
  display: flex;
  align-items: flex-end;
  gap: 12px;
  padding: 10px 14px;
  background: #ffffff;
  border: 1px solid var(--color-border-2);
  border-radius: 16px;
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.06);
  transition: all 0.2s;
}

.chat-input-wrapper:focus-within {
  border-color: var(--color-primary-5);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.04);
}

.chat-input-wrapper.is-disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.chat-input {
  flex: 1;
}

:deep(.arco-textarea-wrapper),
:deep(.arco-textarea-wrapper):focus-within,
:deep(.arco-textarea-wrapper-focus),
.chat-input :deep(.arco-textarea),
.chat-input :deep(.arco-textarea):focus,
.chat-input :deep(.arco-textarea-focus) {
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
  padding: 0 !important;
  resize: none;
  font-size: 14px;
  line-height: 1.6;
  color: var(--color-text-1);
}

.send-btn {
  flex-shrink: 0;
}

</style>
