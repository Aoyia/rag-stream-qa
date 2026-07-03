<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Message } from '@/api/kb'
import { IconUser, IconRobot, IconDown, IconBulb } from '@arco-design/web-vue/es/icon'
import { MarkdownRender } from 'markstream-vue'
import 'markstream-vue/index.css'
import { useChatStore } from '@/stores/chat'

const props = defineProps<{
  message: Message
}>()

const chatStore = useChatStore()
const isUser = computed(() => props.message.role === 'user')
const showSources = ref(false)
const isThoughtFolded = ref(false)

// 流式思考内容正则解析提取
const parsedMessage = computed(() => {
  const content = props.message.content || ''
  const thinkRegex = /<think>([\s\S]*?)<\/think>/i
  const match = content.match(thinkRegex)

  if (match) {
    const thought = (match[1] || '').trim()
    const answer = content.replace(thinkRegex, '').trim()
    return {
      hasThought: true,
      thought,
      answer,
      isThinking: false,
    }
  }

  // 正在思考（流式状态中只有 <think> 没有闭合 </think>）
  if (content.includes('<think>')) {
    const parts = content.split('<think>')
    const thought = parts[1] || ''
    return {
      hasThought: true,
      thought: thought.trim(),
      answer: '',
      isThinking: true,
    }
  }

  return {
    hasThought: false,
    thought: '',
    answer: content,
    isThinking: false,
  }
})

// 思考中强制展开，思考完后由折叠状态决定
const showThoughtBody = computed(() => {
  if (parsedMessage.value.isThinking) return true
  return !isThoughtFolded.value
})

// 精准计算消息是否流式结束
const isFinal = computed(() => {
  if (isUser.value) return true
  const messages = chatStore.currentMessages
  if (messages.length === 0) return true
  const lastMsg = messages[messages.length - 1]
  if (!lastMsg || lastMsg.id !== props.message.id) return true
  return !chatStore.isStreaming
})

const sources = computed(() => props.message.sources || [])

function toggleSources() {
  showSources.value = !showSources.value
}

function toggleThoughtFold() {
  isThoughtFolded.value = !isThoughtFolded.value
}
</script>

<template>
  <div class="chat-message" :class="{ 'is-user': isUser, 'is-assistant': !isUser }">
    <a-avatar
      :size="36"
      class="message-avatar"
      :style="{
        backgroundColor: isUser ? '#165dff' : 'var(--color-success-light-1)',
        color: isUser ? '#ffffff' : 'var(--color-success-6)'
      }"
    >
      <icon-user v-if="isUser" />
      <icon-robot v-else />
    </a-avatar>

    <div class="message-content">
      <div class="message-bubble">
        <!-- 思考卡片 -->
        <div v-if="parsedMessage.hasThought" class="thought-card">
          <div class="thought-header" @click="toggleThoughtFold">
            <div class="thought-title-wrapper">
              <icon-bulb :class="{ 'is-thinking': parsedMessage.isThinking }" class="thought-icon" />
              <span class="thought-title-text">
                {{ parsedMessage.isThinking ? 'Thinking...' : 'Thought' }}
              </span>
            </div>
            <icon-down :class="{ 'is-open': showThoughtBody }" class="fold-arrow" />
          </div>
          <div class="thought-content-wrapper" :class="{ 'is-open': showThoughtBody }">
            <div class="thought-content">
              <div class="thought-inner">{{ parsedMessage.thought }}</div>
            </div>
          </div>
        </div>

        <!-- 正式回复内容 -->
        <div v-if="parsedMessage.answer" class="message-text">
          <MarkdownRender
            mode="chat"
            :content="parsedMessage.answer"
            :final="isFinal"
            :fade="true"
            smooth-streaming="auto"
          />
        </div>
        
        <!-- 等待/流式过渡指示器 -->
        <div v-if="!isUser && !parsedMessage.answer" class="typing-indicator">
          <span></span>
          <span></span>
          <span></span>
        </div>
      </div>

      <!-- 参考来源 -->
      <div v-if="!isUser && sources.length > 0" class="message-sources">
        <button class="sources-toggle" @click="toggleSources">
          <span>参考来源 ({{ sources.length }})</span>
          <icon-down :size="12" :class="{ 'is-open': showSources }" />
        </button>
        <div v-if="showSources" class="sources-list">
          <div v-for="(src, idx) in sources" :key="idx" class="source-item">
            <div class="source-header">
              <span class="source-index">[{{ idx + 1 }}]</span>
              <span class="source-path" :title="src.path">
                {{ src.path.split('/').pop() || src.path }}
              </span>
            </div>
            <div class="source-snippet">{{ src.snippet }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.chat-message {
  display: flex;
  gap: 12px;
  padding: 16px 24px;
}

.chat-message.is-user {
  flex-direction: row-reverse;
}

.message-avatar {
  flex-shrink: 0;
}

.message-content {
  max-width: 70%;
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 6px; /* 使气泡顶部稍微比头像低一点，让折角水平对准头像面部中心区域 */
}

.is-user .message-content {
  align-items: flex-end;
}

.message-bubble {
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.6;
  font-size: 14px;
}

.is-user .message-bubble {
  background: #165dff;
  color: white;
  border-top-right-radius: 4px;
  box-shadow: 0 4px 12px rgba(22, 93, 255, 0.15);
}

.is-assistant .message-bubble {
  background: #ffffff;
  color: var(--color-text-1);
  border: 1px solid var(--color-border-2);
  border-top-left-radius: 4px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03);
}

.message-text {
  font-size: 13px;
}

.message-text :deep(p) {
  margin: 0 0 8px 0;
  font-size: 13px;
}

.message-text :deep(p:last-child) {
  margin-bottom: 0;
}

.message-text :deep(code) {
  background: var(--color-fill-2);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 12px;
  font-family: 'SF Mono', Monaco, Consolas, monospace;
}

.message-text :deep(pre) {
  background: var(--color-fill-2);
  padding: 12px;
  border-radius: 8px;
  overflow-x: auto;
  margin: 8px 0;
  font-size: 12px;
}

.message-text :deep(pre code) {
  background: none;
  padding: 0;
}

.message-text :deep(ul),
.message-text :deep(ol) {
  padding-left: 20px;
  margin: 8px 0;
}

.message-text :deep(li) {
  margin: 4px 0;
  font-size: 13px;
}

.message-text :deep(strong) {
  font-weight: 600;
}

.is-user .message-text :deep(code) {
  background: rgba(255, 255, 255, 0.2);
}

/* 打字指示器 */
.typing-indicator {
  display: flex;
  gap: 4px;
  padding: 4px 0;
}

.typing-indicator span {
  width: 6px;
  height: 6px;
  background: var(--color-text-3);
  border-radius: 50%;
  animation: typing 1.4s infinite ease-in-out;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%, 60%, 100% {
    transform: translateY(0);
    opacity: 0.4;
  }
  30% {
    transform: translateY(-4px);
    opacity: 1;
  }
}

/* 参考来源 */
.message-sources {
  font-size: 12px;
}

.sources-toggle {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  background: transparent;
  border: 1px solid var(--color-border-2);
  border-radius: 6px;
  color: var(--color-text-2);
  cursor: pointer;
  font-size: 12px;
  transition: all 0.2s;
}

.sources-toggle:hover {
  border-color: var(--color-primary-5);
  color: var(--color-primary-6);
}

.sources-toggle .is-open {
  transform: rotate(180deg);
}

.sources-list {
  margin-top: 8px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.source-item {
  padding: 8px 12px;
  background: var(--color-fill-1);
  border-radius: 6px;
  border-left: 3px solid var(--color-primary-5);
}

.source-header {
  display: flex;
  align-items: center;
  margin-bottom: 4px;
}

.source-index {
  font-size: 12px;
  font-weight: 600;
  color: var(--color-primary-6);
  margin-right: 6px;
  flex-shrink: 0;
}

.source-path {
  font-size: 12px;
  font-weight: 500;
  color: var(--color-text-2);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex: 1;
}

.source-snippet {
  font-size: 12px;
  color: var(--color-text-3);
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* 思考折叠区域极简样式 */
.thought-card {
  margin-bottom: 14px;
  background: transparent;
  border: none;
  border-radius: 0;
  overflow: visible;
  box-shadow: none;
}

.thought-header {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 4px 10px;
  cursor: pointer;
  user-select: none;
  background: var(--color-fill-1);
  border-radius: 14px;
  color: var(--color-text-3);
  transition: all 0.2s ease-in-out;
  border: 1px solid var(--color-border-1);
}

.thought-header:hover {
  background: var(--color-fill-2);
  color: var(--color-text-2);
  border-color: var(--color-border-2);
}

.thought-title-wrapper {
  display: flex;
  align-items: center;
  gap: 6px;
}

.thought-icon {
  color: var(--color-text-3);
  font-size: 13px;
}

/* 思考中的小呼吸动画 */
.thought-icon.is-thinking {
  color: var(--color-primary-6);
  animation: bulb-pulse 1.5s infinite ease-in-out;
}

@keyframes bulb-pulse {
  0%, 100% {
    opacity: 0.6;
    transform: scale(0.9);
  }
  50% {
    opacity: 1;
    transform: scale(1.15);
  }
}

.thought-title-text {
  font-size: 12px;
  font-weight: 400;
}

.fold-arrow {
  font-size: 8px;
  color: var(--color-text-4);
  transition: transform 0.2s;
}

.fold-arrow.is-open {
  transform: rotate(180deg);
}

.thought-content-wrapper {
  display: grid;
  grid-template-rows: 0fr;
  transition: grid-template-rows 0.3s cubic-bezier(0.25, 1, 0.5, 1);
}

.thought-content-wrapper.is-open {
  grid-template-rows: 1fr;
}

.thought-content {
  overflow: hidden;
  min-height: 0;
}

.thought-inner {
  font-size: 12px;
  color: var(--color-text-3);
  line-height: 1.6;
  white-space: pre-wrap;
  font-family: inherit;
  padding: 2px 0 2px 14px;
  border-left: 2px solid var(--color-border-2);
  margin-top: 8px;
}

</style>
