<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { Message } from '@arco-design/web-vue'
import type { TableColumnData } from '@arco-design/web-vue/es/table/interface'
import {
  listEvalSets,
  runEval,
  retrieve,
  listEvalRuns,
  type EvalSetItem,
  type EvalRunResponse,
  type EvalRunRecord,
  type RetrieveDocument,
} from '@/api/kb'
import { useCollectionsStore } from '@/stores/collections'

const collectionsStore = useCollectionsStore()
const evalSets = ref<EvalSetItem[]>([])
const selectedCollection = ref('default')
const selectedSet = ref('')
const evalTopK = ref<number | ''>(5)
const evalLoading = ref(false)
const evalResult = ref<EvalRunResponse | null>(null)
const evalError = ref('')

const evalHistory = ref<EvalRunRecord[]>([])

const retrieveQuestion = ref('')
const retrieveTopK = ref<number | ''>(3)
const retrieveLoading = ref(false)
const retrieveResult = ref<{ documents: RetrieveDocument[] } | null>(null)
const retrieveError = ref('')

async function loadData() {
  try {
    const [, sets, runs] = await Promise.all([collectionsStore.ensureLoaded(), listEvalSets(), listEvalRuns()])
    evalSets.value = sets
    evalHistory.value = runs
    if (collectionsStore.collections.length && !collectionsStore.collections.find((c) => c.name === selectedCollection.value)) {
      selectedCollection.value = collectionsStore.collections[0]?.name ?? 'default'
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
  collectionsStore.collections.map((c) => ({ label: `${c.name} (${c.count} 条)`, value: c.name }))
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
    // 刷新历史记录
    listEvalRuns().then((runs) => { evalHistory.value = runs }).catch(() => {})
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
  { title: '错误', dataIndex: 'error_str', ellipsis: true, tooltip: true, width: 120 },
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
    error_str: d.error ?? '-',
  }))
})
</script>

<template>
  <div class="space-y-12 max-w-4xl mx-auto py-10 px-6 overflow-y-auto h-full">
    <header class="space-y-2">
      <h1 class="text-2xl font-semibold tracking-tight text-mdn-text sm:text-3xl">检索与评估</h1>
      <p class="text-sm text-mdn-muted">在页面上测试「仅检索」和「运行评估」功能，无需调接口。</p>
    </header>

    <a-card title="运行评估" class="page-card" :bordered="false" style="box-shadow: 0 4px 166px rgba(0, 0, 0, 0.03);">
      <div class="space-y-8">
        <a-form layout="vertical">
          <a-row :gutter="16" align="end">
            <a-col :span="8">
              <a-form-item label="评估集" required>
                <a-select
                  v-model="selectedSet"
                  :options="evalSetOptions"
                  placeholder="选择评估集"
                  allow-clear
                  :disabled="!evalSets.length"
                  class="w-full"
                />
              </a-form-item>
            </a-col>
            <a-col :span="8">
              <a-form-item label="知识库" required>
                <a-select v-model="selectedCollection" :options="collectionOptions" placeholder="选择知识库" allow-clear class="w-full" />
              </a-form-item>
            </a-col>
            <a-col :span="4">
              <a-form-item label="top_k">
                <a-input-number v-model="evalTopK" :min="1" :max="20" placeholder="5" class="w-full" />
              </a-form-item>
            </a-col>
            <a-col :span="4">
              <a-form-item>
                <a-button type="primary" long :disabled="!canRunEval" :loading="evalLoading" @click="runEvaluation">
                  运行评估
                </a-button>
              </a-form-item>
            </a-col>
          </a-row>
        </a-form>

        <a-alert v-if="evalError" type="error" :message="evalError" class="rounded" />
        <div v-if="evalResult" class="border-t border-mdn-border pt-8">
          <h3 class="mb-4 text-sm font-semibold text-mdn-text">汇总</h3>
          <ul class="mb-8 list-none space-y-3 text-mdn-text">
            <li>检索命中率 (Hit@K)：<strong>{{ (evalResult.summary.hit_at_k_rate * 100).toFixed(1) }}%</strong></li>
            <li>MRR：<strong>{{ evalResult.summary.mrr.toFixed(4) }}</strong></li>
            <li>答案要点通过率：<strong>{{ (evalResult.summary.point_pass_rate * 100).toFixed(1) }}%</strong></li>
          </ul>
          <h3 class="mb-4 text-sm font-semibold text-mdn-text">明细</h3>
          <div class="overflow-x-auto rounded border border-mdn-border">
            <a-table :columns="evalTableColumns" :data="evalTableData" :pagination="false" size="small" />
          </div>
        </div>
      </div>
    </a-card>

    <a-card v-if="evalHistory.length" title="历史评估记录" class="page-card" :bordered="false" style="box-shadow: 0 4px 16px rgba(0, 0, 0, 0.03);">
      <div class="overflow-x-auto rounded border border-mdn-border">
        <a-table :data="evalHistory" :pagination="false" size="small">
          <template #columns>
            <a-table-column title="评估集" data-index="set_name" :width="120" />
            <a-table-column title="知识库" data-index="collection_name" :width="100" />
            <a-table-column title="top_k" data-index="top_k" :width="70" />
            <a-table-column title="运行时间" data-index="run_at" :width="170" />
            <a-table-column title="Hit@K" :width="80">
              <template #cell="{ record }">{{ (record.summary.hit_at_k_rate * 100).toFixed(1) }}%</template>
            </a-table-column>
            <a-table-column title="MRR" :width="80">
              <template #cell="{ record }">{{ record.summary.mrr.toFixed(4) }}</template>
            </a-table-column>
            <a-table-column title="要点通过率" :width="100">
              <template #cell="{ record }">{{ (record.summary.point_pass_rate * 100).toFixed(1) }}%</template>
            </a-table-column>
          </template>
        </a-table>
      </div>
    </a-card>

    <a-card title="仅检索" class="page-card" :bordered="false" style="box-shadow: 0 4px 16px rgba(0, 0, 0, 0.03);">
      <p class="mb-4 text-xs text-mdn-muted">只查向量库，不调用大模型生成回答。用于评估和调试本地向量召回片段。</p>
      <div class="space-y-8">
        <a-form layout="vertical">
          <a-row :gutter="16" align="end">
            <a-col :span="10">
              <a-form-item label="测试问题" required>
                <a-input
                  v-model="retrieveQuestion"
                  placeholder="输入问题，查看会召回哪些文档片段..."
                  allow-clear
                  class="w-full"
                />
              </a-form-item>
            </a-col>
            <a-col :span="6">
              <a-form-item label="测试知识库" required>
                <a-select v-model="selectedCollection" :options="collectionOptions" placeholder="选择知识库" allow-clear class="w-full" />
              </a-form-item>
            </a-col>
            <a-col :span="4">
              <a-form-item label="top_k">
                <a-input-number v-model="retrieveTopK" :min="1" :max="20" placeholder="3" class="w-full" />
              </a-form-item>
            </a-col>
            <a-col :span="4">
              <a-form-item>
                <a-button type="primary" long :disabled="!canRetrieve" :loading="retrieveLoading" @click="doRetrieve">
                  执行检索
                </a-button>
              </a-form-item>
            </a-col>
          </a-row>
        </a-form>

        <a-alert v-if="retrieveError" type="error" :message="retrieveError" class="rounded" />
        <div v-if="retrieveResult?.documents?.length" class="border-t border-mdn-border pt-8">
          <h3 class="mb-4 text-sm font-semibold text-mdn-text">
            召回 {{ retrieveResult.documents.length }} 条（完整内容）
          </h3>
          <ul class="space-y-4">
            <li
              v-for="(doc, i) in retrieveResult.documents"
              :key="i"
              class="rounded border border-mdn-border bg-white p-4"
              style="border-color: var(--mdn-border); box-shadow: 0 2px 8px rgba(0, 0, 0, 0.02);"
            >
              <div class="mb-3 flex flex-wrap items-center gap-x-4 gap-y-1 border-b border-mdn-border pb-3">
                <a-tag color="arcoblue">第 {{ i + 1 }} 条召回块</a-tag>
                <span class="text-xs text-mdn-muted" :title="(doc.metadata?.source as string) || ''">
                  来源文献: {{ sourceLabel(doc.metadata?.source) }}
                </span>
                <span v-if="doc.score != null" class="text-xs text-mdn-muted">
                  匹配距离分数: <a-tag size="small" color="orange">{{ doc.score.toFixed(4) }}</a-tag>
                </span>
              </div>
              <pre
                class="max-h-[50vh] overflow-y-auto whitespace-pre-wrap break-words rounded p-3 text-sm"
                style="background: #fafafa; border: 1px solid var(--mdn-border); color: var(--mdn-text-secondary); line-height: 1.6;"
              >{{ doc.content || '' }}</pre>
            </li>
          </ul>
        </div>
        <p
          v-else-if="retrieveResult && !retrieveResult.documents?.length"
          class="py-4 text-center text-sm text-mdn-muted"
        >
          未召回任何文档。
        </p>
      </div>
    </a-card>
  </div>
</template>
