<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { listCollections, ingestPath, ingestUpload, type CollectionItem } from '@/api/kb'

const collections = ref<CollectionItem[]>([])
const pathInput = ref('/Users/neoyuan/Desktop/aoyi/AI-study/sample-knowledge')
const collectionName = ref('default')
const loading = ref(false)
const message = ref('')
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
    message.value = '请输入本地目录路径'
    return
  }
  loading.value = true
  message.value = ''
  try {
    const res = await ingestPath(path, collectionName.value)
    message.value = `已接入，共 ${res.documents} 个文档，${res.chunks} 个片段。`
    await loadCollections()
  } catch (e) {
    message.value = e instanceof Error ? e.message : '接入失败'
  } finally {
    loading.value = false
  }
}

async function ingestByUpload() {
  if (!uploadFile.value) {
    message.value = '请选择文件（PDF/MD/TXT）'
    return
  }
  loading.value = true
  message.value = ''
  try {
    const res = await ingestUpload(uploadFile.value, collectionName.value)
    message.value = `已上传并接入，${res.chunks} 个片段。`
    uploadFile.value = null
    await loadCollections()
  } catch (e) {
    message.value = e instanceof Error ? e.message : '上传失败'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="home">
    <h1>RAG 知识库管理</h1>
    <section class="collections">
      <h2>知识库列表</h2>
      <ul v-if="collections.length">
        <li v-for="c in collections" :key="c.name">{{ c.name }} — {{ c.count }} 条</li>
      </ul>
      <p v-else>暂无知识库，请先接入文档。</p>
    </section>
    <section class="ingest">
      <h2>接入文档</h2>
      <div class="field">
        <label>知识库名称</label>
        <input v-model="collectionName" type="text" placeholder="default" />
      </div>
      <div class="ingest-path">
        <label>本地目录（绝对路径）</label>
        <input v-model="pathInput" type="text" placeholder="/path/to/your/docs" />
        <button type="button" :disabled="loading" @click="ingestByPath">扫描并接入</button>
      </div>
      <div class="ingest-upload">
        <label>或上传单文件（PDF / MD / TXT）</label>
        <input type="file" accept=".pdf,.md,.txt" @change="e => uploadFile = (e.target as HTMLInputElement).files?.[0] ?? null" />
        <button type="button" :disabled="loading || !uploadFile" @click="ingestByUpload">上传并接入</button>
      </div>
    </section>
    <p v-if="message" class="message">{{ message }}</p>
  </main>
</template>

<style scoped>
.home { max-width: 640px; margin: 0 auto; padding: 1rem; }
h1 { font-size: 1.5rem; }
section { margin-top: 1.5rem; }
.field label, .ingest-path label, .ingest-upload label { display: block; margin-bottom: 0.25rem; font-weight: 500; }
.field input, .ingest-path input, .ingest-upload input[type="text"] { width: 100%; padding: 0.5rem; margin-bottom: 0.5rem; }
.ingest-path button, .ingest-upload button { margin-left: 0.5rem; padding: 0.5rem 1rem; cursor: pointer; }
.ingest-upload { margin-top: 1rem; }
.message { margin-top: 1rem; color: var(--color-text); }
</style>
