<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { Message } from '@arco-design/web-vue'
import { listCollections, ingestPath, ingestUpload, type CollectionItem } from '@/api/kb'

const collections = ref<CollectionItem[]>([])
const pathInput = ref('/Users/neoyuan/Desktop/aoyi/AI-study/sample-knowledge')
const collectionName = ref('default')
const loading = ref(false)
const uploadFile = ref<File | null>(null)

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
</script>

<template>
  <div class="mx-auto max-w-2xl space-y-10">
    <header class="space-y-1">
      <h1 class="text-2xl font-semibold tracking-tight text-gray-800 dark:text-gray-100">RAG 知识库管理</h1>
      <p class="text-sm text-gray-500 dark:text-gray-400">管理知识库列表，并通过本地目录或上传文件接入文档。</p>
    </header>

    <a-card
      title="知识库列表"
      class="rounded-xl border border-gray-200/80 bg-white shadow-sm dark:border-gray-700 dark:bg-gray-900"
    >
      <ul v-if="collections.length" class="list-inside list-disc space-y-2 text-gray-700 dark:text-gray-300">
        <li v-for="c in collections" :key="c.name">{{ c.name }} — {{ c.count }} 条</li>
      </ul>
      <p v-else class="py-2 text-gray-500 dark:text-gray-400">暂无知识库，请先接入文档。</p>
    </a-card>

    <a-card
      title="接入文档"
      class="rounded-xl border border-gray-200/80 bg-white shadow-sm dark:border-gray-700 dark:bg-gray-900"
    >
      <div class="space-y-6">
        <div>
          <label class="mb-2 block text-sm font-medium text-gray-700 dark:text-gray-300">知识库名称</label>
          <a-input v-model="collectionName" placeholder="default" allow-clear />
        </div>
        <div>
          <label class="mb-2 block text-sm font-medium text-gray-700 dark:text-gray-300">本地目录（绝对路径）</label>
          <a-space class="w-full" direction="vertical" fill>
            <a-input v-model="pathInput" placeholder="/path/to/your/docs" allow-clear />
            <a-button type="primary" :loading="loading" @click="ingestByPath">扫描并接入</a-button>
          </a-space>
        </div>
        <div>
          <label class="mb-2 block text-sm font-medium text-gray-700 dark:text-gray-300">或上传单文件（PDF / MD / TXT）</label>
          <a-space>
            <input
              type="file"
              accept=".pdf,.md,.txt"
              class="text-sm text-gray-600 dark:text-gray-400"
              @change="e => (uploadFile = (e.target as HTMLInputElement).files?.[0] ?? null)"
            />
            <a-button type="primary" :loading="loading" :disabled="!uploadFile" @click="ingestByUpload">
              上传并接入
            </a-button>
          </a-space>
        </div>
      </div>
    </a-card>
  </div>
</template>
