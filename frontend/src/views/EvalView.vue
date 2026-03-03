<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { Message } from '@arco-design/web-vue'
import type { TableColumnData } from '@arco-design/web-vue/es/table/interface'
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
      selectedCollection.value = collections.value[0]?.name ?? 'default'
    }
    if (evalSets.value.length && !selectedSet.value) {
      const first = evalSets.value[0]
      selectedSet.value = first ? first.file.replace(/\.json$/, '') : ''
    }
  } catch (e) {
    evalError.value = e instanceof Error ? e.message : '加载失败'
    Message.error(evalError.value ?? '加载失败')
  }
}

onMounted(loadData)

const canRunEval = computed(() => !!selectedSet.value && !evalLoading.value)
const canRetrieve = computed(
  () => retrieveQuestion.value.trim().length > 0 && selectedCollection.value && !retrieveLoading.value
)

const evalSetOptions = computed(() =>
  evalSets.value.map((s) => ({
    label: `${s.name} (${s.file})`,
    value: s.file.replace(/\.json$/, ''),
  }))
)
const collectionOptions = computed(() =>
  collections.value.map((c) => ({ label: `${c.name} (${c.count} 条)`, value: c.name }))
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
    Message.error(evalError.value)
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
    Message.error(retrieveError.value)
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

const evalTableColumns: TableColumnData[] = [
  { title: '用例', dataIndex: 'case_id', width: 80 },
  { title: '问题', dataIndex: 'question_short', ellipsis: true, tooltip: true },
  { title: '检索命中', dataIndex: 'retrieval_hit_str', width: 90 },
  { title: '排名', dataIndex: 'retrieval_rank_str', width: 80 },
  { title: '答案通过', dataIndex: 'answer_pass_str', width: 90 },
  { title: '命中要点', dataIndex: 'hit_points_str', ellipsis: true, tooltip: true },
]
const evalTableData = computed(() => {
  if (!evalResult.value?.details) return []
  return evalResult.value.details.map((d) => ({
    case_id: d.case_id,
    question_short: snippet(d.question, 30),
    retrieval_hit_str: d.retrieval_hit ? '是' : '否',
    retrieval_rank_str: d.retrieval_rank ?? '-',
    answer_pass_str: d.answer_pass ? '是' : '否',
    hit_points_str: d.hit_points.join(', ') || '-',
  }))
})
</script>

<template>
  <div class="mx-auto max-w-4xl space-y-10">
    <header class="space-y-1">
      <h1 class="text-2xl font-semibold tracking-tight text-gray-800 dark:text-gray-100">检索与评估</h1>
      <p class="text-sm text-gray-500 dark:text-gray-400">在页面上测试「仅检索」和「运行评估」功能，无需调接口。</p>
    </header>

    <!-- 运行评估 -->
    <a-card
      title="运行评估"
      class="rounded-xl border border-gray-200/80 bg-white shadow-sm dark:border-gray-700 dark:bg-gray-900"
    >
      <div class="space-y-6">
        <div class="flex flex-wrap items-end gap-4">
          <div class="min-w-[160px]">
            <label class="mb-2 block text-sm font-medium text-gray-700 dark:text-gray-300">评估集</label>
            <a-select
              v-model="selectedSet"
              :options="evalSetOptions"
              placeholder="选择评估集"
              allow-clear
              :disabled="!evalSets.length"
            />
          </div>
          <div class="min-w-[140px]">
            <label class="mb-2 block text-sm font-medium text-gray-700 dark:text-gray-300">知识库</label>
            <a-select v-model="selectedCollection" :options="collectionOptions" placeholder="选择知识库" allow-clear />
          </div>
          <div class="w-28">
            <label class="mb-2 block text-sm font-medium text-gray-700 dark:text-gray-300">top_k</label>
            <a-inputNumber v-model="evalTopK" :min="1" :max="20" placeholder="5" class="w-full" />
          </div>
          <a-button type="primary" :disabled="!canRunEval" :loading="evalLoading" @click="runEvaluation">
            运行评估
          </a-button>
        </div>
        <a-alert v-if="evalError" type="error" :message="evalError" class="rounded-xl" />
        <div v-if="evalResult" class="border-t border-gray-200 pt-6 dark:border-gray-700">
          <h3 class="mb-3 text-sm font-semibold text-gray-800 dark:text-gray-200">汇总</h3>
          <ul class="mb-6 list-none space-y-2 text-gray-700 dark:text-gray-300">
            <li>检索命中率 (Hit@K)：<strong>{{ (evalResult.summary.hit_at_k_rate * 100).toFixed(1) }}%</strong></li>
            <li>MRR：<strong>{{ evalResult.summary.mrr.toFixed(4) }}</strong></li>
            <li>答案要点通过率：<strong>{{ (evalResult.summary.point_pass_rate * 100).toFixed(1) }}%</strong></li>
          </ul>
          <h3 class="mb-3 text-sm font-semibold text-gray-800 dark:text-gray-200">明细</h3>
          <a-table :columns="evalTableColumns" :data="evalTableData" :pagination="false" size="small" />
        </div>
      </div>
    </a-card>

    <!-- 仅检索 -->
    <a-card
      title="仅检索"
      class="rounded-xl border border-gray-200/80 bg-white shadow-sm dark:border-gray-700 dark:bg-gray-900"
    >
      <p class="mb-6 text-sm text-gray-500 dark:text-gray-400">只查向量库，不调用大模型生成回答。</p>
      <div class="space-y-6">
        <div class="flex flex-wrap items-end gap-4">
          <div class="min-w-[240px] flex-1">
            <label class="mb-2 block text-sm font-medium text-gray-700 dark:text-gray-300">问题</label>
            <a-input
              v-model="retrieveQuestion"
              placeholder="输入问题，查看会召回哪些文档片段"
              allow-clear
            />
          </div>
          <div class="min-w-[140px]">
            <label class="mb-2 block text-sm font-medium text-gray-700 dark:text-gray-300">知识库</label>
            <a-select v-model="selectedCollection" :options="collectionOptions" placeholder="选择知识库" allow-clear />
          </div>
          <div class="w-24">
            <label class="mb-2 block text-sm font-medium text-gray-700 dark:text-gray-300">top_k</label>
            <a-inputNumber v-model="retrieveTopK" :min="1" :max="20" placeholder="3" class="w-full" />
          </div>
          <a-button type="primary" :disabled="!canRetrieve" :loading="retrieveLoading" @click="doRetrieve">
            检索
          </a-button>
        </div>
        <a-alert v-if="retrieveError" type="error" :message="retrieveError" class="rounded-xl" />
        <div v-if="retrieveResult?.documents?.length" class="border-t border-gray-200 pt-6 dark:border-gray-700">
          <h3 class="mb-4 text-sm font-semibold text-gray-800 dark:text-gray-200">
            召回 {{ retrieveResult.documents.length }} 条（完整内容）
          </h3>
          <ul class="space-y-4">
            <li
              v-for="(doc, i) in retrieveResult.documents"
              :key="i"
              class="rounded-lg border-l-4 border-gray-400 bg-gray-50 p-3 dark:border-gray-500 dark:bg-gray-800"
            >
              <div class="mb-2 flex flex-wrap items-center gap-x-4 gap-y-1 border-b border-gray-200 pb-2 dark:border-gray-600">
                <span class="font-semibold text-gray-800 dark:text-gray-200">第 {{ i + 1 }} 条</span>
                <span class="text-sm text-gray-600 dark:text-gray-400" :title="(doc.metadata?.source as string) || ''">
                  {{ sourceLabel(doc.metadata?.source) }}
                </span>
                <span v-if="doc.score != null" class="text-sm text-gray-500">相似度: {{ doc.score.toFixed(4) }}</span>
              </div>
              <pre
                class="max-h-[50vh] overflow-y-auto whitespace-pre-wrap break-words rounded bg-gray-100 p-2 text-sm dark:bg-gray-900"
              >{{ doc.content || '' }}</pre>
            </li>
          </ul>
        </div>
        <p
          v-else-if="retrieveResult && !retrieveResult.documents?.length"
          class="text-sm text-gray-500 dark:text-gray-400"
        >
          未召回任何文档。
        </p>
      </div>
    </a-card>
  </div>
</template>
