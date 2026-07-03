<script setup lang="ts">
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import { Message } from '@arco-design/web-vue'
import { useChatStore } from '@/stores/chat'
import { useCollectionsStore } from '@/stores/collections'
import ChatSidebar from '@/components/ChatSidebar.vue'
import ChatMessage from '@/components/ChatMessage.vue'
import ChatInput from '@/components/ChatInput.vue'

const chatStore = useChatStore()
const collectionsStore = useCollectionsStore()

const selectedCollection = ref('default')
const chatModel = ref('qwen3.7-plus')
const messagesContainer = ref<HTMLElement | null>(null)

const messages = computed(() => chatStore.currentMessages)
const isLoading = computed(() => chatStore.isLoading)
const isStreaming = computed(() => chatStore.isStreaming)
const currentConversation = computed(() => chatStore.currentConversation)

const collectionOptions = computed(() =>
  collectionsStore.collections.map((c) => ({ label: `${c.name} (${c.count} 条)`, value: c.name }))
)

const chatModelOptions = [
  { label: '千问', value: 'qwen3.7-plus' },
  { label: 'Gemini', value: 'gemini-1.5-flash' },
]

async function loadData() {
  try {
    await Promise.all([
      collectionsStore.ensureLoaded(),
      chatStore.loadConversations(),
    ])

    // 如果有会话，选中第一个；否则创建一个新的
    const firstConv = chatStore.conversations[0]
    if (firstConv) {
      await chatStore.selectConversation(firstConv.id)
    } else {
      await chatStore.createNewConversation('新对话', selectedCollection.value)
    }
  } catch (e) {
    console.error('加载数据失败', e)
  }
}

onMounted(loadData)

// 自动滚动到底部
watch(
  () => messages.value.length,
  async () => {
    await nextTick()
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  }
)

watch(
  () => messages.value[messages.value.length - 1]?.content,
  async () => {
    await nextTick()
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  }
)

async function handleSend(question: string) {
  try {
    await chatStore.sendMessageStream(question, {
      chatModel: chatModel.value,
    })
  } catch (e) {
    const msg = e instanceof Error ? e.message : '发送失败'
    Message.error(msg)
  }
}

async function handleNewChat() {
  try {
    await chatStore.createNewConversation('新对话', selectedCollection.value)
  } catch (e) {
    const msg = e instanceof Error ? e.message : '创建会话失败'
    Message.error(msg)
  }
}
</script>

<template>
  <div class="chat-page">
    <!-- 顶部工具栏 -->
    <div class="chat-toolbar">
      <div class="toolbar-left">
        <h1 class="page-title">知识库问答</h1>
      </div>
      <div class="toolbar-right">
        <div class="toolbar-item">
          <label class="toolbar-label">知识库</label>
          <a-select
            v-model="selectedCollection"
            :options="collectionOptions.length ? collectionOptions : [{ label: 'default', value: 'default' }]"
            size="small"
            style="width: 160px"
          />
        </div>
        <div class="toolbar-item">
          <label class="toolbar-label">模型</label>
          <a-select
            v-model="chatModel"
            :options="chatModelOptions"
            size="small"
            style="width: 140px"
          />
        </div>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="chat-main">
      <!-- 左侧会话列表 -->
      <ChatSidebar />

      <!-- 右侧聊天区 -->
      <div class="chat-area">
        <!-- 消息列表 -->
        <div ref="messagesContainer" class="messages-container">
          <div class="messages-inner">
            <div v-if="messages.length === 0" class="empty-chat">
              <div class="empty-icon">💬</div>
              <h2>开始对话</h2>
              <p>选择知识库后，在下方输入你的问题</p>
            </div>

            <ChatMessage
              v-for="msg in messages"
              :key="msg.id"
              :message="msg"
            />
          </div>
        </div>

        <!-- 输入框外层悬浮定位 -->
        <div class="input-area-wrapper">
          <div class="input-area-inner">
            <ChatInput
              :loading="isLoading || isStreaming"
              @send="handleSend"
            />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.chat-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.chat-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 24px;
  background: var(--color-bg-2);
  border-bottom: 1px solid var(--color-border-2);
  flex-shrink: 0;
  z-index: 5;
}

.toolbar-left .page-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text-1);
  margin: 0;
}

.toolbar-right {
  display: flex;
  align-items: center;
  gap: 20px;
}

.toolbar-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.toolbar-label {
  font-size: 13px;
  color: var(--color-text-2);
  white-space: nowrap;
}

.chat-main {
  flex: 1;
  display: flex;
  overflow: hidden;
}

.chat-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  position: relative;
  background: #f7f8fa; /* 经典企业级冷灰底色 */
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 24px 0 140px 0; /* 底部预留 140px 高度给悬浮输入卡片，防止遮挡消息 */
}

.messages-inner {
  max-width: 850px;
  margin: 0 auto;
  width: 100%;
  padding: 0 16px;
}

.empty-chat {
  margin-top: 100px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--color-text-3);
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.empty-chat h2 {
  font-size: 18px;
  font-weight: 600;
  color: var(--color-text-2);
  margin: 0 0 8px 0;
}

.empty-chat p {
  font-size: 14px;
  margin: 0;
}

.input-area-wrapper {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 120px;
  background: linear-gradient(to top, #f7f8fa 65%, rgba(247, 248, 250, 0) 100%);
  display: flex;
  align-items: flex-end;
  justify-content: center;
  padding-bottom: 24px;
  pointer-events: none;
  z-index: 10;
}

.input-area-inner {
  width: 100%;
  max-width: 800px;
  padding: 0 24px;
  pointer-events: auto;
}
</style>
