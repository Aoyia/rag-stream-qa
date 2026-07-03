<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <div class="flex h-screen w-screen flex-col bg-mdn-body overflow-hidden">
    <header class="bg-white border-b border-mdn-border shrink-0 z-10">
      <div class="flex items-center gap-8 px-6 py-3.5">
        <RouterLink
          to="/"
          class="flex items-center gap-2 text-lg font-semibold text-mdn-text no-underline transition-colors hover:text-mdn-accent sm:text-xl"
        >
          RAG 知识库
        </RouterLink>
        <span class="h-5 w-px shrink-0 bg-mdn-border" aria-hidden="true" />
        <nav class="flex items-center gap-1 sm:gap-2" aria-label="主导航">
          <RouterLink
            to="/"
            class="rounded px-4 py-2 text-sm font-medium no-underline transition-all text-mdn-text-secondary hover:bg-gray-100 hover:text-mdn-text"
            exact-active-class="!bg-[#e8f3ff] !text-[#165dff]"
          >
            知识库管理
          </RouterLink>
          <RouterLink
            to="/ask"
            class="rounded px-4 py-2 text-sm font-medium no-underline transition-all text-mdn-text-secondary hover:bg-gray-100 hover:text-mdn-text"
            exact-active-class="!bg-[#e8f3ff] !text-[#165dff]"
          >
            问答
          </RouterLink>
          <RouterLink
            to="/eval"
            class="rounded px-4 py-2 text-sm font-medium no-underline transition-all text-mdn-text-secondary hover:bg-gray-100 hover:text-mdn-text"
            exact-active-class="!bg-[#e8f3ff] !text-[#165dff]"
          >
            评估
          </RouterLink>
        </nav>
      </div>
    </header>
    <main class="flex-1 overflow-hidden">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
.mdn-header-text-muted {
  color: rgba(255, 255, 255, 0.85);
}
</style>
