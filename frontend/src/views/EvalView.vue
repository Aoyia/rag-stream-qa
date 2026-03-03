<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import {
  listCollections,
  listEvalSets,
  runEval,
  retrieve,
  type CollectionItem,
  type EvalSetItem,
  type EvalRunResponse,
  type RetrieveDocument,
} from '@/api/kb'

const collections = ref<CollectionItem[]>([])
const evalSets = ref<EvalSetItem[]>([])
const selectedCollection = ref('default')
const selectedSet = ref('')
const evalTopK = ref<number | ''>(5)
const evalLoading = ref(false)
const evalResult = ref<EvalRunResponse | null>(null)
const evalError = ref('')

const retrieveQuestion = ref('')
const retrieveTopK = ref<number | ''>(3)
const retrieveLoading = ref(false)
const retrieveResult = ref<{ documents: RetrieveDocument[] } | null>(null)
const retrieveError = ref('')

async function loadData() {
  try {
    const [cols, sets] = await Promise.all([listCollections(), listEvalSets()])
    collections.value = cols
    evalSets.value = sets
    if (collections.value.length && !collections.value.find((c) => c.name === selectedCollection.value)) {
      selectedCollection.value = collections.value[0].name
    }
    if (evalSets.value.length && !selectedSet.value) {
      selectedSet.value = evalSets.value[0].file.replace(/\.json$/, '')
    }
  } catch (e) {
    evalError.value = e instanceof Error ? e.message : '加载失败'
  }
}

onMounted(loadData)

const canRunEval = computed(
  () => !!selectedSet.value && !evalLoading.value
)
const canRetrieve = computed(
  () => retrieveQuestion.value.trim().length > 0 && selectedCollection.value && !retrieveLoading.value
)

async function runEvaluation() {
  if (!canRunEval.value) return
  evalLoading.value = true
  evalError.value = ''
  evalResult.value = null
  try {
    evalResult.value = await runEval(
      selectedSet.value,
      evalTopK.value === '' ? undefined : Number(evalTopK.value),
      selectedCollection.value
    )
  } catch (e) {
    evalError.value = e instanceof Error ? e.message : '评估运行失败'
  } finally {
    evalLoading.value = false
  }
}

async function doRetrieve() {
  if (!canRetrieve.value) return
  retrieveLoading.value = true
  retrieveError.value = ''
  retrieveResult.value = null
  try {
    const res = await retrieve(
      retrieveQuestion.value.trim(),
      selectedCollection.value,
      retrieveTopK.value === '' ? undefined : Number(retrieveTopK.value)
    )
    retrieveResult.value = { documents: res.documents }
  } catch (e) {
    retrieveError.value = e instanceof Error ? e.message : '检索失败'
  } finally {
    retrieveLoading.value = false
  }
}

function snippet(text: string, maxLen: number) {
  if (!text) return ''
  return text.length <= maxLen ? text : text.slice(0, maxLen) + '...'
}

function sourceLabel(source: unknown): string {
  if (typeof source !== 'string') return '未知'
  const last = source.replace(/\\/g, '/').split('/').pop()
  return last || source
}
</script>

<template>
  <div class="eval-page">
    <h1>检索与评估</h1>
    <p class="intro">在页面上测试「仅检索」和「运行评估」功能，无需调接口。</p>

    <!-- 运行评估 -->
    <section class="card">
      <h2>运行评估</h2>
      <div class="form">
        <div class="field">
          <label>评估集</label>
          <select v-model="selectedSet">
            <option v-for="s in evalSets" :key="s.file" :value="s.file.replace(/\.json$/, '')">
              {{ s.name }} ({{ s.file }})
            </option>
            <option v-if="!evalSets.length" disabled>暂无评估集</option>
          </select>
        </div>
        <div class="field">
          <label>知识库</label>
          <select v-model="selectedCollection">
            <option v-for="c in collections" :key="c.name" :value="c.name">
              {{ c.name }} ({{ c.count }} 条)
            </option>
          </select>
        </div>
        <div class="field">
          <label>检索条数 top_k</label>
          <input v-model.number="evalTopK" type="number" min="1" max="20" placeholder="默认 5" />
        </div>
        <button type="button" :disabled="!canRunEval" @click="runEvaluation">
          {{ evalLoading ? '运行中…' : '运行评估' }}
        </button>
      </div>
      <p v-if="evalError" class="error">{{ evalError }}</p>
      <div v-if="evalResult" class="result">
        <h3>汇总</h3>
        <ul class="summary">
          <li>检索命中率 (Hit@K)：<strong>{{ (evalResult.summary.hit_at_k_rate * 100).toFixed(1) }}%</strong></li>
          <li>MRR：<strong>{{ evalResult.summary.mrr.toFixed(4) }}</strong></li>
          <li>答案要点通过率：<strong>{{ (evalResult.summary.point_pass_rate * 100).toFixed(1) }}%</strong></li>
        </ul>
        <h3>明细</h3>
        <table class="details-table">
          <thead>
            <tr>
              <th>用例</th>
              <th>问题</th>
              <th>检索命中</th>
              <th>排名</th>
              <th>答案通过</th>
              <th>命中要点</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="d in evalResult.details" :key="d.case_id">
              <td>{{ d.case_id }}</td>
              <td>{{ snippet(d.question, 30) }}</td>
              <td>{{ d.retrieval_hit ? '是' : '否' }}</td>
              <td>{{ d.retrieval_rank ?? '-' }}</td>
              <td>{{ d.answer_pass ? '是' : '否' }}</td>
              <td>{{ d.hit_points.join(', ') || '-' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- 仅检索 -->
    <section class="card">
      <h2>仅检索</h2>
      <p class="hint">只查向量库，不调用大模型生成回答。</p>
      <div class="form">
        <div class="field">
          <label>问题</label>
          <input v-model="retrieveQuestion" type="text" placeholder="输入问题，查看会召回哪些文档片段" />
        </div>
        <div class="field">
          <label>知识库</label>
          <select v-model="selectedCollection">
            <option v-for="c in collections" :key="c.name" :value="c.name">
              {{ c.name }} ({{ c.count }} 条)
            </option>
          </select>
        </div>
        <div class="field">
          <label>top_k</label>
          <input v-model.number="retrieveTopK" type="number" min="1" max="20" placeholder="3" />
        </div>
        <button type="button" :disabled="!canRetrieve" @click="doRetrieve">
          {{ retrieveLoading ? '检索中…' : '检索' }}
        </button>
      </div>
      <p v-if="retrieveError" class="error">{{ retrieveError }}</p>
      <div v-if="retrieveResult?.documents?.length" class="result">
        <h3>召回 {{ retrieveResult.documents.length }} 条（完整内容）</h3>
        <ul class="doc-list">
          <li v-for="(doc, i) in retrieveResult.documents" :key="i" class="doc-item">
            <div class="doc-header">
              <span class="doc-index">第 {{ i + 1 }} 条</span>
              <span class="doc-meta" :title="(doc.metadata?.source as string) || ''">{{ sourceLabel(doc.metadata?.source) }}</span>
              <span v-if="doc.score != null" class="doc-score">相似度: {{ doc.score.toFixed(4) }}</span>
            </div>
            <pre class="doc-content">{{ doc.content || '' }}</pre>
          </li>
        </ul>
      </div>
      <p v-else-if="retrieveResult && !retrieveResult.documents?.length" class="empty">未召回任何文档。</p>
    </section>
  </div>
</template>

<style scoped>
.eval-page {
  max-width: 900px;
  margin: 0 auto;
  padding: 1rem;
}
h1 {
  font-size: 1.5rem;
  margin-bottom: 0.5rem;
}
.intro {
  color: var(--color-text);
  opacity: 0.9;
  margin-bottom: 1.5rem;
}
.card {
  background: var(--color-border);
  border-radius: 8px;
  padding: 1rem 1.25rem;
  margin-bottom: 1.5rem;
}
.card h2 {
  font-size: 1.1rem;
  margin: 0 0 0.75rem;
}
.hint {
  font-size: 0.9rem;
  opacity: 0.85;
  margin: -0.25rem 0 0.75rem;
}
.form {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  align-items: flex-end;
}
.form .field {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}
.form label {
  font-size: 0.9rem;
  font-weight: 500;
}
.form select,
.form input[type='text'],
.form input[type='number'] {
  padding: 0.4rem 0.5rem;
  min-width: 140px;
}
.form button {
  padding: 0.5rem 1rem;
  cursor: pointer;
}
.form button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.error {
  color: #c00;
  margin-top: 0.5rem;
}
.result {
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px solid var(--color-border);
}
.result h3 {
  font-size: 1rem;
  margin: 0 0 0.5rem;
}
.summary {
  list-style: none;
  padding: 0;
  margin: 0 0 1rem;
}
.summary li {
  margin-bottom: 0.25rem;
}
.details-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.9rem;
}
.details-table th,
.details-table td {
  border: 1px solid var(--color-border);
  padding: 0.4rem 0.5rem;
  text-align: left;
}
.details-table th {
  background: var(--color-border);
}
.doc-list {
  list-style: none;
  padding: 0;
  margin: 0;
}
.doc-item {
  margin-bottom: 1rem;
  padding: 0.75rem;
  background: var(--color-border);
  border-radius: 8px;
  border-left: 4px solid var(--color-text);
}
.doc-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 1rem;
  margin-bottom: 0.5rem;
  padding-bottom: 0.35rem;
  border-bottom: 1px solid var(--color-border);
}
.doc-index {
  font-weight: 600;
  font-size: 0.9rem;
}
.doc-meta {
  font-size: 0.85rem;
  opacity: 0.95;
}
.doc-score {
  font-size: 0.85rem;
  opacity: 0.9;
}
.doc-content {
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 50vh;
  overflow-y: auto;
  padding: 0.5rem 0;
  font-family: inherit;
}
.empty {
  margin-top: 0.5rem;
  opacity: 0.8;
}
</style>
