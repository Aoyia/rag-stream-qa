<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { Message } from '@arco-design/web-vue'
import { Modal } from '@arco-design/web-vue'
import { ingestPath, ingestUpload, deleteCollection, type CollectionItem } from '@/api/kb'
import { useCollectionsStore } from '@/stores/collections'

const collectionsStore = useCollectionsStore()
const collections = computed(() => collectionsStore.collections)
const pathInput = ref('/Users/neoyuan/Desktop/aoyi/AI-study/sample-knowledge')
const collectionName = ref('default')
const chunkSize = ref<number | ''>('')
const chunkOverlap = ref<number | ''>('')
const loading = ref(false)
const uploadFile = ref<File | null>(null)
const resetting = ref<string | null>(null)

onMounted(() => collectionsStore.refresh())

async function ingestByPath() {
  const path = pathInput.value.trim()
  if (!path) {
    Message.warning('请输入本地目录路径')
    return
  }
  loading.value = true
  try {
    const res = await ingestPath(
      path,
      collectionName.value,
      chunkSize.value === '' ? undefined : Number(chunkSize.value),
      chunkOverlap.value === '' ? undefined : Number(chunkOverlap.value)
    )
    Message.success(`已接入，共 ${res.documents} 个文档，${res.chunks} 个片段。`)
    await collectionsStore.refresh()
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
    const res = await ingestUpload(
      uploadFile.value,
      collectionName.value,
      chunkSize.value === '' ? undefined : Number(chunkSize.value),
      chunkOverlap.value === '' ? undefined : Number(chunkOverlap.value)
    )
    Message.success(`已上传并接入，${res.chunks} 个片段。`)
    uploadFile.value = null
    await collectionsStore.refresh()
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
        await collectionsStore.refresh()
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
  <div class="space-y-8 max-w-4xl mx-auto py-10 px-6 overflow-y-auto h-full">
    <header class="space-y-2">
      <h1 class="text-2xl font-semibold tracking-tight text-mdn-text sm:text-3xl">RAG 知识库管理</h1>
      <p class="text-sm text-mdn-muted">管理知识库列表，并通过本地目录或上传文件接入文档。</p>
    </header>

    <a-card title="已接入知识库" class="page-card" :bordered="false" style="box-shadow: 0 4px 16px rgba(0, 0, 0, 0.03);">
      <a-list v-if="collections.length" :hoverable="true" size="small" style="border: 1px solid var(--mdn-border); border-radius: 8px; overflow: hidden;">
        <a-list-item
          v-for="c in collections"
          :key="c.name"
          style="padding: 12px 16px;"
        >
          <div class="flex items-center justify-between w-full">
            <div class="flex items-center gap-3">
              <span class="font-medium text-mdn-text" style="font-size: 14px;">{{ c.name }}</span>
              <a-tag color="arcoblue" size="small">{{ c.count }} 条文档片段</a-tag>
            </div>
            <a-button
              type="outline"
              size="small"
              status="warning"
              :loading="resetting === c.name"
              @click="confirmReset(c)"
            >
              清空并重置
            </a-button>
          </div>
        </a-list-item>
      </a-list>
      <p v-else class="py-8 text-center text-sm text-mdn-muted">暂无知识库，请在下方接入文档。</p>
    </a-card>

    <a-card title="接入文档数据" class="page-card" :bordered="false" style="box-shadow: 0 4px 16px rgba(0, 0, 0, 0.03);">
      <a-form layout="vertical">
        <a-row :gutter="16">
          <a-col :span="8">
            <a-form-item label="目标知识库名称" required>
              <a-input v-model="collectionName" placeholder="default" allow-clear />
            </a-form-item>
          </a-col>
          <a-col :span="8">
            <a-form-item label="分块 Token 大小 (Chunk Size)">
              <a-input-number v-model="chunkSize" :min="64" :max="4096" placeholder="默认 768" class="w-full" />
            </a-form-item>
          </a-col>
          <a-col :span="8">
            <a-form-item label="分块重叠大小 (Chunk Overlap)">
              <a-input-number v-model="chunkOverlap" :min="0" :max="1024" placeholder="默认 128" class="w-full" />
            </a-form-item>
          </a-col>
        </a-row>

        <a-row :gutter="16" style="margin-top: 16px;">
          <a-col :span="12">
            <div style="border: 1px solid var(--mdn-border); border-radius: 8px; padding: 16px; background: #fafafa; height: 100%;">
              <div style="font-size: 14px; font-weight: 600; color: var(--mdn-text); margin-bottom: 12px;">方法 A：扫描本地服务器目录</div>
              <a-space direction="vertical" fill :size="12">
                <div style="font-size: 12px; color: var(--mdn-text-secondary);">请输入宿主机文档文件夹的绝对路径：</div>
                <a-input v-model="pathInput" placeholder="/path/to/your/docs" allow-clear />
                <a-button type="primary" long :loading="loading" @click="ingestByPath">扫描并开始解析</a-button>
              </a-space>
            </div>
          </a-col>

          <a-col :span="12">
            <div style="border: 1px solid var(--mdn-border); border-radius: 8px; padding: 16px; background: #fafafa; height: 100%;">
              <div style="font-size: 14px; font-weight: 600; color: var(--mdn-text); margin-bottom: 12px;">方法 B：上传单文件</div>
              <a-space direction="vertical" fill :size="12">
                <div style="font-size: 12px; color: var(--mdn-text-secondary);">支持 PDF、Markdown 及 TXT 格式单文件：</div>
                <input
                  type="file"
                  accept=".pdf,.md,.txt"
                  class="rounded border border-mdn-border bg-white px-3 py-1.5 text-sm text-mdn-muted w-full"
                  style="border-color: var(--mdn-border);"
                  @change="e => (uploadFile = (e.target as HTMLInputElement).files?.[0] ?? null)"
                />
                <a-button type="primary" long :loading="loading" :disabled="!uploadFile" @click="ingestByUpload">
                  上传并解析入库
                </a-button>
              </a-space>
            </div>
          </a-col>
        </a-row>
      </a-form>
    </a-card>
  </div>
</template>
