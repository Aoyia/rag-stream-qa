import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Conversation, Message, ConversationDetail } from '@/api/kb'
import {
  createConversation,
  listConversations,
  getConversation,
  deleteConversation as apiDeleteConversation,
  sendConversationMessage,
  sendConversationMessageStream,
} from '@/api/kb'

export const useChatStore = defineStore('chat', () => {
  // 状态
  const conversations = ref<Conversation[]>([])
  const currentConversationId = ref<string | null>(null)
  const currentMessages = ref<Message[]>([])
  const isLoading = ref(false)
  const isStreaming = ref(false)
  const error = ref<string | null>(null)

  // 计算属性
  const currentConversation = computed(() => {
    return conversations.value.find((c) => c.id === currentConversationId.value) || null
  })

  // 加载会话列表
  async function loadConversations() {
    try {
      const data = await listConversations(50, 0)
      conversations.value = data.conversations
    } catch (e) {
      error.value = e instanceof Error ? e.message : '加载会话列表失败'
    }
  }

  // 创建新会话
  async function createNewConversation(title = '新对话', collectionName = 'default') {
    try {
      const conv = await createConversation(title, collectionName)
      conversations.value.unshift(conv)
      currentConversationId.value = conv.id
      currentMessages.value = []
      return conv
    } catch (e) {
      error.value = e instanceof Error ? e.message : '创建会话失败'
      throw e
    }
  }

  // 切换会话
  async function selectConversation(conversationId: string) {
    if (currentConversationId.value === conversationId) return
    currentConversationId.value = conversationId
    currentMessages.value = []
    try {
      const detail = await getConversation(conversationId)
      currentMessages.value = detail.messages
    } catch (e) {
      error.value = e instanceof Error ? e.message : '加载会话详情失败'
    }
  }

  // 删除会话
  async function deleteConversation(conversationId: string) {
    try {
      await apiDeleteConversation(conversationId)
      conversations.value = conversations.value.filter((c) => c.id !== conversationId)
      if (currentConversationId.value === conversationId) {
        currentConversationId.value = null
        currentMessages.value = []
      }
    } catch (e) {
      error.value = e instanceof Error ? e.message : '删除会话失败'
      throw e
    }
  }

  // 发送消息（非流式）
  async function sendMessage(question: string, options?: { topK?: number; chatModel?: string }) {
    if (!currentConversationId.value) {
      throw new Error('请先选择或创建一个会话')
    }

    isLoading.value = true
    error.value = null

    try {
      // 先添加用户消息到本地
      const userMsg: Message = {
        id: `temp_user_${Date.now()}`,
        role: 'user',
        content: question,
        sources: [],
        created_at: new Date().toISOString(),
      }
      currentMessages.value.push(userMsg)

      const msg = await sendConversationMessage(currentConversationId.value, question, options)
      currentMessages.value.push(msg)

      // 更新会话列表中的更新时间
      const idx = conversations.value.findIndex((c) => c.id === currentConversationId.value)
      if (idx !== -1) {
        const conv = conversations.value[idx]
        if (conv) {
          conv.updated_at = msg.created_at
          conv.message_count += 2
          // 移到最前面
          conversations.value.splice(idx, 1)
          conversations.value.unshift(conv)
        }
      }

      return msg
    } catch (e) {
      error.value = e instanceof Error ? e.message : '发送消息失败'
      throw e
    } finally {
      isLoading.value = false
    }
  }

  // 发送消息（流式）
  async function sendMessageStream(
    question: string,
    options?: { topK?: number; chatModel?: string }
  ) {
    if (!currentConversationId.value) {
      throw new Error('请先选择或创建一个会话')
    }

    isStreaming.value = true
    isLoading.value = true
    error.value = null

    try {
      // 先添加用户消息
      const userMsg: Message = {
        id: `temp_user_${Date.now()}`,
        role: 'user',
        content: question,
        sources: [],
        created_at: new Date().toISOString(),
      }
      currentMessages.value.push(userMsg)

      // 添加一个空的 assistant 消息，用于流式填充
      const assistantMsg: Message = {
        id: `temp_assistant_${Date.now()}`,
        role: 'assistant',
        content: '',
        sources: [],
        created_at: new Date().toISOString(),
      }
      currentMessages.value.push(assistantMsg)

      await sendConversationMessageStream(
        currentConversationId.value,
        question,
        (delta) => {
          // 流式追加内容
          const lastMsg = currentMessages.value[currentMessages.value.length - 1]
          if (lastMsg && lastMsg.role === 'assistant') {
            lastMsg.content += delta
          }
        },
        (sources) => {
          // 流式结束，保存 sources
          const lastMsg = currentMessages.value[currentMessages.value.length - 1]
          if (lastMsg && lastMsg.role === 'assistant') {
            lastMsg.sources = sources
          }
          // 保存到历史记录（后端已经保存了，这里只更新前端状态）
          // 更新会话列表
          const idx = conversations.value.findIndex((c) => c.id === currentConversationId.value)
          if (idx !== -1) {
            const conv = conversations.value[idx]
            if (conv) {
              conv.updated_at = new Date().toISOString()
              conv.message_count += 2
              conversations.value.splice(idx, 1)
              conversations.value.unshift(conv)
            }
          }
        },
        (errMsg) => {
          error.value = errMsg
          // 移除临时的 assistant 消息
          currentMessages.value.pop()
        },
        options
      )
    } catch (e) {
      error.value = e instanceof Error ? e.message : '发送消息失败'
      throw e
    } finally {
      isStreaming.value = false
      isLoading.value = false
    }
  }

  // 清除错误
  function clearError() {
    error.value = null
  }

  return {
    // 状态
    conversations,
    currentConversationId,
    currentMessages,
    isLoading,
    isStreaming,
    error,
    // 计算属性
    currentConversation,
    // 方法
    loadConversations,
    createNewConversation,
    selectConversation,
    deleteConversation,
    sendMessage,
    sendMessageStream,
    clearError,
  }
})
