<script setup lang="ts">
import { computed } from 'vue'
import { useChatStore } from '@/stores/chat'
import { IconPlus, IconDelete } from '@arco-design/web-vue/es/icon'

const chatStore = useChatStore()

const conversations = computed(() => chatStore.conversations)
const currentId = computed(() => chatStore.currentConversationId)

async function handleNewChat() {
  try {
    await chatStore.createNewConversation()
  } catch (e) {
    console.error('创建会话失败', e)
  }
}

async function handleSelect(id: string) {
  await chatStore.selectConversation(id)
}

async function handleDelete(id: string) {
  try {
    await chatStore.deleteConversation(id)
  } catch (err) {
    console.error('删除会话失败', err)
  }
}

function formatTime(isoStr: string) {
  const date = new Date(isoStr)
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const day = 24 * 60 * 60 * 1000

  if (diff < day) {
    // 今天
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  } else if (diff < 7 * day) {
    // 一周内
    const days = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
    return days[date.getDay()]
  } else {
    return date.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' })
  }
}
</script>

<template>
  <div class="chat-sidebar">
    <div class="sidebar-header">
      <a-button type="primary" long class="new-chat-btn" @click="handleNewChat">
        <template #icon>
          <icon-plus />
        </template>
        新会话
      </a-button>
    </div>

    <div class="conversation-list">
      <div
        v-for="conv in conversations"
        :key="conv.id"
        class="conversation-item"
        :class="{ active: currentId === conv.id }"
        @click="handleSelect(conv.id)"
      >
        <div class="conv-info">
          <div class="conv-title" :title="conv.title">{{ conv.title }}</div>
          <div class="conv-meta">
            <span>{{ conv.message_count }} 条消息</span>
            <span class="conv-time">{{ formatTime(conv.updated_at) }}</span>
          </div>
        </div>
        
        <a-popconfirm
          content="确定要删除这个会话吗？"
          type="warning"
          position="right"
          @ok="handleDelete(conv.id)"
        >
          <a-button
            type="text"
            size="small"
            class="delete-btn"
            @click.stop
          >
            <template #icon>
              <icon-delete />
            </template>
          </a-button>
        </a-popconfirm>
      </div>

      <div v-if="conversations.length === 0" class="empty-state">
        <p>暂无会话</p>
        <p class="hint">点击上方「新会话」开始</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.chat-sidebar {
  width: 260px;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--color-bg-2);
  border-right: 1px solid var(--color-border-2);
}

.sidebar-header {
  padding: 16px;
  border-bottom: 1px solid var(--color-border-2);
}

/* .new-chat-btn 主题由 Arco 原生托管 */

.conversation-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.conversation-item {
  display: flex;
  align-items: center;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  margin-bottom: 4px;
  transition: background 0.2s;
}

.conversation-item:hover {
  background: var(--color-fill-2);
}

.conversation-item.active {
  background: var(--color-primary-light-1);
}

.conv-info {
  flex: 1;
  min-width: 0;
}

.conv-title {
  font-size: 14px;
  font-weight: 500;
  color: var(--color-text-1);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-bottom: 4px;
}

.conv-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--color-text-3);
}

.conv-time {
  margin-left: auto;
}

.delete-btn {
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: 4px;
  color: var(--color-text-3);
  cursor: pointer;
  opacity: 0;
  transition: all 0.2s;
}

.conversation-item:hover .delete-btn {
  opacity: 1;
}

.delete-btn:hover {
  background: var(--color-fill-3);
  color: var(--color-danger-6);
}

.empty-state {
  text-align: center;
  padding: 40px 16px;
  color: var(--color-text-3);
}

.empty-state p {
  margin: 0;
  font-size: 14px;
}

.empty-state .hint {
  font-size: 12px;
  margin-top: 8px;
  opacity: 0.7;
}
</style>
