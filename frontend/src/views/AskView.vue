<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { Message } from '@arco-design/web-vue'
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

watch(
  [result, streamedText],
  () => {
    const text = streaming.value ? streamedText.value : (result.value?.answer ?? '')
    if (text) renderAnswer(text)
    else answerHtml.value = ''
  },
  { immediate: true }
)

async function loadCollections() {
  try {
    collections.value = await listCollections()
    if (collections.value.length && !collections.value.find((c) => c.name === selectedCollection.value)) {
      selectedCollection.value = collections.value[0]?.name ?? 'default'
    }
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载知识库失败'
    Message.error(error.value ?? '加载知识库失败')
  }
}

onMounted(loadCollections)

const canAsk = computed(() => question.value.trim().length > 0 && selectedCollection.value)

const collectionOptions = computed(() =>
  collections.value.map((c) => ({ label: `${c.name} (${c.count} 条)`, value: c.name }))
)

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
        Message.error(err)
        loading.value = false
        streaming.value = false
      }
    )
  } catch (e) {
    error.value = e instanceof Error ? e.message : '请求失败'
    Message.error(error.value ?? '请求失败')
    loading.value = false
    streaming.value = false
  }
}
</script>

<template>
  <div class="mx-auto max-w-3xl space-y-10">
    <header class="space-y-1">
      <h1 class="text-2xl font-semibold tracking-tight text-gray-800 dark:text-gray-100">知识库问答</h1>
      <p class="text-sm text-gray-500 dark:text-gray-400">选择知识库后输入问题，将基于当前知识库生成回答。</p>
    </header>

    <a-card class="rounded-xl border border-gray-200/80 bg-white p-6 shadow-sm dark:border-gray-700 dark:bg-gray-900 sm:p-8">
      <div class="space-y-6">
        <div>
          <label class="mb-2 block text-sm font-medium text-gray-700 dark:text-gray-300">选择知识库</label>
          <a-select
            v-model="selectedCollection"
            :options="collectionOptions.length ? collectionOptions : [{ label: 'default', value: 'default' }]"
            placeholder="选择知识库"
            allow-clear
            class="w-full"
          />
        </div>
        <div>
          <label class="mb-2 block text-sm font-medium text-gray-700 dark:text-gray-300">你的问题</label>
          <a-textarea
            v-model="question"
            :auto-size="{ minRows: 4 }"
            placeholder="输入问题，基于当前知识库回答..."
            allow-clear
          />
        </div>
        <div class="pt-2">
          <a-button type="primary" size="large" :disabled="!canAsk" :loading="loading" @click="submit">
            {{ loading ? '回答中…' : '提问' }}
          </a-button>
        </div>
      </div>
    </a-card>

    <a-alert v-if="error" type="error" :message="error" class="rounded-xl" />

    <a-card
      v-if="result || streaming"
      title="回答"
      class="rounded-xl border border-gray-200/80 bg-white shadow-sm dark:border-gray-700 dark:bg-gray-900"
    >
      <template v-if="streaming" #extra>
        <span class="text-sm text-gray-500">···</span>
      </template>
      <div class="answer markdown-body px-1 text-gray-700 dark:text-gray-300" v-html="answerHtml"></div>
      <template v-if="result?.sources?.length">
        <h3 class="mb-3 mt-8 text-sm font-semibold text-gray-800 dark:text-gray-200">参考来源</h3>
        <ul class="space-y-4">
          <li
            v-for="(s, i) in result.sources"
            :key="i"
            class="rounded-lg border-l-4 border-gray-400 bg-gray-50 p-3 text-sm dark:border-gray-500 dark:bg-gray-800"
          >
            <span
              class="block truncate font-medium text-gray-800 dark:text-gray-200"
              :title="s.path"
            >
              {{ i + 1 }}. {{ sourceBasename(s.path) }}
            </span>
            <p class="mt-1 line-clamp-3 text-gray-600 dark:text-gray-400">{{ s.snippet }}</p>
          </li>
        </ul>
      </template>
    </a-card>
  </div>
</template>

<style scoped>
.answer.markdown-body :deep(h1) {
  font-size: 1.25rem;
  margin: 0.75em 0 0.5em;
}
.answer.markdown-body :deep(h2) {
  font-size: 1.1rem;
  margin: 0.6em 0 0.4em;
}
.answer.markdown-body :deep(h3) {
  font-size: 1rem;
  margin: 0.5em 0 0.3em;
}
.answer.markdown-body :deep(p) {
  margin: 0.5em 0;
  line-height: 1.6;
}
.answer.markdown-body :deep(ul),
.answer.markdown-body :deep(ol) {
  margin: 0.5em 0;
  padding-left: 1.5em;
}
.answer.markdown-body :deep(li) {
  margin: 0.25em 0;
}
.answer.markdown-body :deep(code) {
  background: var(--color-border);
  padding: 0.2em 0.4em;
  border-radius: 4px;
  font-size: 0.9em;
}
.answer.markdown-body :deep(pre) {
  background: var(--color-border);
  padding: 0.75rem;
  border-radius: 6px;
  overflow-x: auto;
  margin: 0.5em 0;
}
.answer.markdown-body :deep(pre code) {
  background: none;
  padding: 0;
}
.answer.markdown-body :deep(blockquote) {
  border-left: 4px solid var(--color-border);
  margin: 0.5em 0;
  padding-left: 1em;
  opacity: 0.9;
}
.answer.markdown-body :deep(strong) {
  font-weight: 600;
}
</style>
