const API = '/api'

export interface CollectionItem {
  name: string
  count: number
}

export interface AskResponse {
  answer: string
  sources: { path: string; snippet: string }[]
}

export async function listCollections(): Promise<CollectionItem[]> {
  const res = await fetch(`${API}/collections`)
  if (!res.ok) throw new Error('获取知识库列表失败（请确认后端已启动：npm run dev 且后端在 8000 端口）')
  const data = await res.json().catch(() => ({}))
  return Array.isArray(data?.collections) ? data.collections : []
}

/** 重置知识库：清空该库下所有数据，之后可重新接入。 */
export async function deleteCollection(collectionName: string): Promise<void> {
  const res = await fetch(`${API}/collections/${encodeURIComponent(collectionName)}`, { method: 'DELETE' })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const d = err.detail
    throw new Error(typeof d === 'string' ? d : '重置失败')
  }
}

export async function ingestPath(
  path: string,
  collectionName: string,
  chunkSize?: number,
  chunkOverlap?: number
): Promise<{ chunks: number; documents: number }> {
  const body: Record<string, unknown> = { path, collection_name: collectionName }
  if (chunkSize != null) body.chunk_size = chunkSize
  if (chunkOverlap != null) body.chunk_overlap = chunkOverlap
  const res = await fetch(`${API}/ingest/path`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const d = err.detail
    throw new Error(typeof d === 'string' ? d : Array.isArray(d) ? d[0]?.msg ?? '接入失败' : '接入失败')
  }
  return await res.json()
}

export async function ingestUpload(
  file: File,
  collectionName: string,
  chunkSize?: number,
  chunkOverlap?: number
): Promise<{ chunks: number }> {
  const form = new FormData()
  form.append('file', file)
  form.append('collection_name', collectionName)
  if (chunkSize != null) form.append('chunk_size', String(chunkSize))
  if (chunkOverlap != null) form.append('chunk_overlap', String(chunkOverlap))
  const res = await fetch(`${API}/ingest/upload`, {
    method: 'POST',
    body: form,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const d = err.detail
    throw new Error(typeof d === 'string' ? d : Array.isArray(d) ? d[0]?.msg ?? '上传失败' : '上传失败')
  }
  return await res.json()
}

export async function ask(
  question: string,
  collectionName: string,
  topK?: number,
  chatModel?: string
): Promise<AskResponse> {
  const body: Record<string, unknown> = { question, collection_name: collectionName, top_k: topK }
  if (chatModel != null && chatModel !== '') body.chat_model = chatModel
  const res = await fetch(`${API}/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const d = err.detail
    throw new Error(typeof d === 'string' ? d : Array.isArray(d) ? d[0]?.msg ?? '问答失败' : '问答失败')
  }
  return await res.json()
}

/** 流式问答：onDelta 每收到一段文本调用一次，onDone 结束时调用并传入 sources */
export async function askStream(
  question: string,
  collectionName: string,
  onDelta: (text: string) => void,
  onDone: (sources: { path: string; snippet: string }[]) => void,
  onError: (err: string) => void,
  topK?: number,
  chatModel?: string
): Promise<void> {
  const body: Record<string, unknown> = { question, collection_name: collectionName, top_k: topK }
  if (chatModel != null && chatModel !== '') body.chat_model = chatModel
  const res = await fetch(`${API}/ask/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    onError('请求失败')
    return
  }
  const reader = res.body?.getReader()
  if (!reader) {
    onError('无法读取流')
    return
  }
  const dec = new TextDecoder()
  let buf = ''
  let receivedSources = false
  let hasError = false
  function processChunk(chunk: string) {
    const events = chunk.split('\n\n')
    for (const event of events) {
      const line = event.split('\n').find((l) => l.startsWith('data: '))
      if (!line) continue
      try {
        const data = JSON.parse(line.slice(6))
        if (data.error) {
          onError(data.error)
          hasError = true
          return
        }
        if (data.delta) onDelta(data.delta)
        if (data.sources) {
          receivedSources = true
          onDone(data.sources)
        }
      } catch {
        console.warn('SSE JSON 解析失败:', line)
      }
    }
  }
  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buf += dec.decode(value, { stream: true })
      const parts = buf.split('\n\n')
      buf = parts.pop() ?? ''
      for (const p of parts) {
        processChunk(p)
      }
    }
    if (buf) processChunk(buf)
    // 流结束但未收到 sources 事件，说明流被截断
    if (!receivedSources && !hasError) {
      onError('回答生成中断，未收到完整响应，请重试')
    }
  } catch (e) {
    onError(e instanceof Error ? e.message : '流式读取失败')
  }
}

// ---------- 评估与仅检索 ----------

export interface EvalSetItem {
  name: string
  version: string
  file: string
}

export async function listEvalSets(): Promise<EvalSetItem[]> {
  const res = await fetch(`${API}/eval/sets`)
  if (!res.ok) throw new Error('获取评估集列表失败')
  const data = await res.json().catch(() => ({}))
  return Array.isArray(data?.sets) ? data.sets : []
}

export interface EvalRunDetail {
  case_id: string
  question: string
  retrieval_hit: boolean
  retrieval_rank: number | null
  answer_pass: boolean
  hit_points: string[]
  error: string | null
}

export interface EvalRunResponse {
  set_name: string
  total_cases: number
  summary: { hit_at_k_rate: number; mrr: number; point_pass_rate: number }
  details: EvalRunDetail[]
}

export async function runEval(
  setName: string,
  topK?: number,
  collectionName?: string
): Promise<EvalRunResponse> {
  const res = await fetch(`${API}/eval/run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      set_name: setName,
      top_k: topK ?? undefined,
      collection_name: collectionName ?? undefined,
    }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const d = err.detail
    throw new Error(typeof d === 'string' ? d : '评估运行失败')
  }
  return await res.json()
}

// ---------- 评估历史 ----------

export interface EvalRunRecord {
  run_id: string
  set_name: string
  collection_name: string
  top_k: number
  run_at: string
  total_cases: number
  summary: { hit_at_k_rate: number; mrr: number; point_pass_rate: number }
}

export async function listEvalRuns(setName?: string): Promise<EvalRunRecord[]> {
  const params = setName ? `?set_name=${encodeURIComponent(setName)}` : ''
  const res = await fetch(`${API}/eval/runs${params}`)
  if (!res.ok) throw new Error('获取评估历史失败')
  const data = await res.json().catch(() => ({}))
  return Array.isArray(data?.runs) ? data.runs : []
}

export async function getEvalRun(runId: string): Promise<EvalRunResponse & { run_id: string; run_at: string; collection_name: string }> {
  const res = await fetch(`${API}/eval/runs/${encodeURIComponent(runId)}`)
  if (!res.ok) throw new Error('获取评估运行详情失败')
  return await res.json()
}

// ---------- 仅检索 ----------

export interface RetrieveDocument {
  content: string
  metadata: Record<string, unknown>
  score: number | null
}

export async function retrieve(
  question: string,
  collectionName: string,
  topK?: number
): Promise<{ query: string; collection_name: string; top_k: number; documents: RetrieveDocument[] }> {
  const res = await fetch(`${API}/retrieve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      question,
      collection_name: collectionName,
      top_k: topK ?? undefined,
    }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const d = err.detail
    throw new Error(typeof d === 'string' ? d : '检索失败')
  }
  return await res.json()
}

// ---------- 会话管理 ----------

export interface Conversation {
  id: string
  title: string
  collection_name: string
  message_count: number
  created_at: string
  updated_at: string
}

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  sources: { path: string; snippet: string; score?: number }[]
  created_at: string
}

export interface ConversationDetail {
  id: string
  title: string
  collection_name: string
  created_at: string
  updated_at: string
  messages: Message[]
}

/** 创建会话 */
export async function createConversation(
  title: string = '新对话',
  collectionName: string = 'default'
): Promise<Conversation> {
  const res = await fetch(`${API}/conversations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, collection_name: collectionName }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const d = err.detail
    throw new Error(typeof d === 'string' ? d : '创建会话失败')
  }
  return await res.json()
}

/** 会话列表 */
export async function listConversations(limit = 50, offset = 0): Promise<{
  conversations: Conversation[]
  total: number
}> {
  const res = await fetch(`${API}/conversations?limit=${limit}&offset=${offset}`)
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const d = err.detail
    throw new Error(typeof d === 'string' ? d : '获取会话列表失败')
  }
  return await res.json()
}

/** 会话详情（含消息） */
export async function getConversation(conversationId: string): Promise<ConversationDetail> {
  const res = await fetch(`${API}/conversations/${encodeURIComponent(conversationId)}`)
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const d = err.detail
    throw new Error(typeof d === 'string' ? d : '获取会话详情失败')
  }
  return await res.json()
}

/** 删除会话 */
export async function deleteConversation(conversationId: string): Promise<void> {
  const res = await fetch(`${API}/conversations/${encodeURIComponent(conversationId)}`, {
    method: 'DELETE',
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const d = err.detail
    throw new Error(typeof d === 'string' ? d : '删除会话失败')
  }
}

/** 向会话发送消息（多轮问答）- 非流式 */
export async function sendConversationMessage(
  conversationId: string,
  question: string,
  options?: { topK?: number; chatModel?: string }
): Promise<Message> {
  const body: Record<string, unknown> = { question, stream: false }
  if (options?.topK != null) body.top_k = options.topK
  if (options?.chatModel) body.chat_model = options.chatModel

  const res = await fetch(`${API}/conversations/${encodeURIComponent(conversationId)}/messages`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const d = err.detail
    throw new Error(typeof d === 'string' ? d : '发送消息失败')
  }
  const data = await res.json()
  return data.message
}

/** 向会话发送消息（多轮问答）- 流式 */
export async function sendConversationMessageStream(
  conversationId: string,
  question: string,
  onDelta: (text: string) => void,
  onDone: (sources: { path: string; snippet: string; score?: number }[]) => void,
  onError: (err: string) => void,
  options?: { topK?: number; chatModel?: string }
): Promise<void> {
  const body: Record<string, unknown> = { question, stream: true }
  if (options?.topK != null) body.top_k = options.topK
  if (options?.chatModel) body.chat_model = options.chatModel

  const res = await fetch(`${API}/conversations/${encodeURIComponent(conversationId)}/messages`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    onError('请求失败')
    return
  }
  const reader = res.body?.getReader()
  if (!reader) {
    onError('无法读取流')
    return
  }
  const dec = new TextDecoder()
  let buf = ''
  let receivedSources = false
  let hasError = false

  function processChunk(chunk: string) {
    const events = chunk.split('\n\n')
    for (const event of events) {
      const line = event.split('\n').find((l) => l.startsWith('data: '))
      if (!line) continue
      try {
        const data = JSON.parse(line.slice(6))
        if (data.error) {
          onError(data.error)
          hasError = true
          return
        }
        if (data.delta) onDelta(data.delta)
        if (data.sources) {
          receivedSources = true
          onDone(data.sources)
        }
      } catch {
        console.warn('SSE JSON 解析失败:', line)
      }
    }
  }

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buf += dec.decode(value, { stream: true })
      const parts = buf.split('\n\n')
      buf = parts.pop() ?? ''
      for (const p of parts) {
        processChunk(p)
      }
    }
    if (buf) processChunk(buf)
    if (!receivedSources && !hasError) {
      onError('回答生成中断，未收到完整响应，请重试')
    }
  } catch (e) {
    onError(e instanceof Error ? e.message : '流式读取失败')
  }
}
