<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { listCollections, askStream, type CollectionItem, type AskResponse } from '@/api/kb'

const collections = ref<CollectionItem[]>([])
const selectedCollection = ref('default')
const question = ref('')
const loading = ref(false)
const streaming = ref(false)
const result = ref<AskResponse | null>(null)
const error = ref('')
const answerHtml = ref('')
const streamedText = ref('')

async function renderAnswer(text: string) {
  if (!text) {
    answerHtml.value = ''
    return
  }
  try {
    const { marked } = await import('marked')
    const DOMPurify = (await import('dompurify')).default
    const out = marked.parse(text, { gfm: true, breaks: true })
    const html = typeof out === 'string' ? out : await out
    answerHtml.value = DOMPurify.sanitize(html)
  } catch {
    answerHtml.value = text.replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/\n/g, '<br>')
  }
}

watch([result, streamedText], () => {
  const text = streaming.value ? streamedText.value : (result.value?.answer ?? '')
  if (text) renderAnswer(text)
  else answerHtml.value = ''
}, { immediate: true })

async function loadCollections() {
  try {
    collections.value = await listCollections()
    if (collections.value.length && !collections.value.find(c => c.name === selectedCollection.value)) {
      selectedCollection.value = collections.value[0].name
    }
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载知识库失败'
  }
}

onMounted(loadCollections)

const canAsk = computed(() => question.value.trim().length > 0 && selectedCollection.value)

function sourceBasename(path: string) {
  if (!path) return '未知'
  const last = path.replace(/\\/g, '/').split('/').pop()
  return last || path
}

async function submit() {
  if (!canAsk.value || loading.value) return
  loading.value = true
  streaming.value = true
  error.value = ''
  result.value = null
  streamedText.value = ''
  try {
    await askStream(
      question.value.trim(),
      selectedCollection.value,
      (delta) => {
        streamedText.value += delta
      },
      (sources) => {
        result.value = { answer: streamedText.value, sources }
        loading.value = false
        streaming.value = false
      },
      (err) => {
        error.value = err
        loading.value = false
        streaming.value = false
      }
    )
  } catch (e) {
    error.value = e instanceof Error ? e.message : '请求失败'
    loading.value = false
    streaming.value = false
  }
}
</script>

<template>
  <div class="ask-page">
    <h1>知识库问答</h1>
    <div class="form">
      <div class="field">
        <label>选择知识库</label>
        <select v-model="selectedCollection">
          <option v-for="c in collections" :key="c.name" :value="c.name">
            {{ c.name }} ({{ c.count }} 条)
          </option>
          <option v-if="!collections.length" value="default">default</option>
        </select>
      </div>
      <div class="field">
        <label>你的问题</label>
        <textarea v-model="question" rows="3" placeholder="输入问题，基于当前知识库回答..." />
      </div>
      <button type="button" :disabled="!canAsk || loading" @click="submit">
        {{ loading ? '回答中…' : '提问' }}
      </button>
    </div>
    <p v-if="error" class="error">{{ error }}</p>
    <div v-if="result || streaming" class="result">
      <h2>回答 <span v-if="streaming" class="streaming-dot">···</span></h2>
      <div class="answer markdown-body" v-html="answerHtml"></div>
      <template v-if="result?.sources?.length">
        <h3>参考来源</h3>
        <ul class="sources">
          <li v-for="(s, i) in result.sources" :key="i" class="source-card">
            <span class="source-title" :title="s.path">{{ i + 1 }}. {{ sourceBasename(s.path) }}</span>
            <p class="source-snippet">{{ s.snippet }}</p>
          </li>
        </ul>
      </template>
    </div>
  </div>
</template>

<style scoped>
.ask-page { max-width: 720px; margin: 0 auto; padding: 1rem; }
h1 { font-size: 1.5rem; margin-bottom: 1rem; }
.form .field { margin-bottom: 1rem; }
.form label { display: block; margin-bottom: 0.25rem; font-weight: 500; }
.form select, .form textarea { width: 100%; padding: 0.5rem; }
.form button { padding: 0.5rem 1rem; cursor: pointer; }
.form button:disabled { opacity: 0.6; cursor: not-allowed; }
.error { color: #c00; margin-top: 0.5rem; }
.streaming-dot { opacity: 0.7; font-weight: normal; }
.result { margin-top: 1.5rem; padding-top: 1rem; border-top: 1px solid var(--color-border); }
.result .answer { margin: 0.5rem 0; }
.result .markdown-body :deep(h1) { font-size: 1.25rem; margin: 0.75em 0 0.5em; }
.result .markdown-body :deep(h2) { font-size: 1.1rem; margin: 0.6em 0 0.4em; }
.result .markdown-body :deep(h3) { font-size: 1rem; margin: 0.5em 0 0.3em; }
.result .markdown-body :deep(p) { margin: 0.5em 0; line-height: 1.6; }
.result .markdown-body :deep(ul), .result .markdown-body :deep(ol) { margin: 0.5em 0; padding-left: 1.5em; }
.result .markdown-body :deep(li) { margin: 0.25em 0; }
.result .markdown-body :deep(code) { background: var(--color-border); padding: 0.2em 0.4em; border-radius: 4px; font-size: 0.9em; }
.result .markdown-body :deep(pre) { background: var(--color-border); padding: 0.75rem; border-radius: 6px; overflow-x: auto; margin: 0.5em 0; }
.result .markdown-body :deep(pre code) { background: none; padding: 0; }
.result .markdown-body :deep(blockquote) { border-left: 4px solid var(--color-border); margin: 0.5em 0; padding-left: 1em; opacity: 0.9; }
.result .markdown-body :deep(strong) { font-weight: 600; }
.sources { list-style: none; padding: 0; margin: 0.5rem 0 0; }
.source-card {
  margin-bottom: 0.75rem;
  padding: 0.6rem 0.75rem;
  background: var(--color-border);
  border-radius: 8px;
  font-size: 0.9rem;
  border-left: 3px solid var(--color-text);
}
.source-title {
  font-weight: 600;
  display: block;
  margin-bottom: 0.35rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.source-snippet {
  margin: 0;
  color: var(--color-text);
  opacity: 0.85;
  line-height: 1.45;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
