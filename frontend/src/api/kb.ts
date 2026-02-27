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

export async function ingestPath(path: string, collectionName: string): Promise<{ chunks: number; documents: number }> {
  const res = await fetch(`${API}/ingest/path`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path, collection_name: collectionName }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const d = err.detail
    throw new Error(typeof d === 'string' ? d : Array.isArray(d) ? d[0]?.msg ?? '接入失败' : '接入失败')
  }
  return await res.json()
}

export async function ingestUpload(file: File, collectionName: string): Promise<{ chunks: number }> {
  const form = new FormData()
  form.append('file', file)
  form.append('collection_name', collectionName)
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

export async function ask(question: string, collectionName: string, topK?: number): Promise<AskResponse> {
  const res = await fetch(`${API}/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, collection_name: collectionName, top_k: topK }),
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
  topK?: number
): Promise<void> {
  const res = await fetch(`${API}/ask/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, collection_name: collectionName, top_k: topK }),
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
  function processChunk(chunk: string) {
    const events = chunk.split('\n\n')
    for (const event of events) {
      const line = event.split('\n').find((l) => l.startsWith('data: '))
      if (!line) continue
      try {
        const data = JSON.parse(line.slice(6))
        if (data.error) {
          onError(data.error)
          return
        }
        if (data.delta) onDelta(data.delta)
        if (data.sources) onDone(data.sources)
      } catch {
        // skip invalid json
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
  } catch (e) {
    onError(e instanceof Error ? e.message : '流式读取失败')
  }
}
