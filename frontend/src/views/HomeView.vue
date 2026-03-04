<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { Message } from '@arco-design/web-vue'
import { Modal } from '@arco-design/web-vue'
import { listCollections, ingestPath, ingestUpload, deleteCollection, type CollectionItem } from '@/api/kb'

const collections = ref<CollectionItem[]>([])
const pathInput = ref('/Users/neoyuan/Desktop/aoyi/AI-study/sample-knowledge')
const collectionName = ref('default')
const loading = ref(false)
const uploadFile = ref<File | null>(null)
const resetting = ref<string | null>(null)

async function loadCollections() {
  try {
    collections.value = await listCollections()
  } catch {
    collections.value = []
  }
}

onMounted(loadCollections)

async function ingestByPath() {
  const path = pathInput.value.trim()
  if (!path) {
    Message.warning('请输入本地目录路径')
    return
  }
  loading.value = true
  try {
    const res = await ingestPath(path, collectionName.value)
    Message.success(`已接入，共 ${res.documents} 个文档，${res.chunks} 个片段。`)
    await loadCollections()
  } catch (e) {
    Message.error(e instanceof Error ? e.message : '接入失败')
  } finally {
    loading.value = false
  }
}

async function ingestByUpload() {
  if (!uploadFile.value) {
    Message.warning('请选择文件（PDF/MD/TXT）')
    return
  }
  loading.value = true
  try {
    const res = await ingestUpload(uploadFile.value, collectionName.value)
    Message.success(`已上传并接入，${res.chunks} 个片段。`)
    uploadFile.value = null
    await loadCollections()
  } catch (e) {
    Message.error(e instanceof Error ? e.message : '上传失败')
  } finally {
    loading.value = false
  }
}

function confirmReset(c: CollectionItem) {
  Modal.confirm({
    title: '重置知识库',
    content: `确定要清空知识库「${c.name}」的全部数据吗？清空后可重新接入文档。`,
    okText: '确定重置',
    cancelText: '取消',
    onOk: async () => {
      resetting.value = c.name
      try {
        await deleteCollection(c.name)
        Message.success('已重置该知识库')
        await loadCollections()
      } catch (e) {
        Message.error(e instanceof Error ? e.message : '重置失败')
      } finally {
        resetting.value = null
      }
    },
  })
}
</script>

<template>
  <div class="space-y-12">
    <header class="space-y-2">
      <h1 class="text-2xl font-semibold tracking-tight text-mdn-text sm:text-3xl">RAG 知识库管理</h1>
      <p class="text-sm text-mdn-muted">管理知识库列表，并通过本地目录或上传文件接入文档。</p>
    </header>

    <a-card title="知识库列表" class="page-card">
      <ul v-if="collections.length" class="list-none space-y-3 text-mdn-text">
        <li
          v-for="c in collections"
          :key="c.name"
          class="flex flex-wrap items-center justify-between gap-2 rounded border border-mdn-border bg-mdn-block py-2.5 pl-4 pr-3 text-sm"
        >
          <span>
            <span class="font-medium text-mdn-text">{{ c.name }}</span>
            <span class="ml-2 text-mdn-muted">— {{ c.count }} 条</span>
          </span>
          <a-button
            type="outline"
            size="small"
            status="warning"
            :loading="resetting === c.name"
            @click="confirmReset(c)"
          >
            重置
          </a-button>
        </li>
      </ul>
      <p v-else class="py-6 text-center text-sm text-mdn-muted">暂无知识库，请先接入文档。</p>
    </a-card>

    <a-card title="接入文档" class="page-card">
      <div class="space-y-8">
        <div>
          <label class="mb-2 block text-sm font-medium text-mdn-text">知识库名称</label>
          <a-input v-model="collectionName" placeholder="default" allow-clear class="max-w-xs" />
        </div>
        <div class="rounded border border-mdn-border bg-mdn-block p-4">
          <label class="mb-2 block text-sm font-medium text-mdn-text">本地目录（绝对路径）</label>
          <a-space class="w-full" direction="vertical" fill :size="12">
            <a-input v-model="pathInput" placeholder="/path/to/your/docs" allow-clear />
            <a-button type="primary" :loading="loading" @click="ingestByPath">扫描并接入</a-button>
          </a-space>
        </div>
        <div class="rounded border border-mdn-border bg-mdn-block p-4">
          <label class="mb-2 block text-sm font-medium text-mdn-text">或上传单文件（PDF / MD / TXT）</label>
          <div class="flex flex-wrap items-center gap-3">
            <input
              type="file"
              accept=".pdf,.md,.txt"
              class="rounded border border-mdn-border bg-mdn-content px-3 py-2 text-sm text-mdn-muted"
              @change="e => (uploadFile = (e.target as HTMLInputElement).files?.[0] ?? null)"
            />
            <a-button type="primary" :loading="loading" :disabled="!uploadFile" @click="ingestByUpload">
              上传并接入
            </a-button>
          </div>
        </div>
      </div>
    </a-card>
  </div>
</template>
