import { ref } from 'vue'
import { defineStore } from 'pinia'
import { listCollections, type CollectionItem } from '@/api/kb'

export const useCollectionsStore = defineStore('collections', () => {
  const collections = ref<CollectionItem[]>([])
  const loaded = ref(false)
  const loading = ref(false)

  async function refresh() {
    loading.value = true
    try {
      collections.value = await listCollections()
      loaded.value = true
    } finally {
      loading.value = false
    }
  }

  /** 确保至少加载过一次，已加载则不重复请求 */
  async function ensureLoaded() {
    if (!loaded.value) {
      await refresh()
    }
  }

  return { collections, loaded, loading, refresh, ensureLoaded }
})
