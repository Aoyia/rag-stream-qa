<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <div class="flex min-h-screen flex-col bg-mdn-body">
    <header class="bg-mdn-header border-b border-black/20">
      <div class="mx-auto flex max-w-4xl items-center gap-8 px-6 py-4 sm:px-8 sm:py-5">
        <RouterLink
          to="/"
          class="flex items-center gap-2 text-lg font-semibold text-white no-underline transition-colors hover:text-mdn-accent sm:text-xl"
        >
          RAG 知识库
        </RouterLink>
        <span class="h-5 w-px shrink-0 bg-white/30" aria-hidden="true" />
        <nav class="flex items-center gap-1 sm:gap-2" aria-label="主导航">
          <RouterLink
            to="/"
            class="mdn-nav-link mdn-header-text-muted rounded px-4 py-2.5 text-sm font-medium no-underline transition-colors hover:bg-white/10 hover:text-white"
            exact-active-class="!bg-white/10 !text-white"
          >
            知识库管理
          </RouterLink>
          <RouterLink
            to="/ask"
            class="mdn-nav-link mdn-header-text-muted rounded px-4 py-2.5 text-sm font-medium no-underline transition-colors hover:bg-white/10 hover:text-white"
            exact-active-class="!bg-white/10 !text-white"
          >
            问答
          </RouterLink>
          <RouterLink
            to="/eval"
            class="mdn-nav-link mdn-header-text-muted rounded px-4 py-2.5 text-sm font-medium no-underline transition-colors hover:bg-white/10 hover:text-white"
            exact-active-class="!bg-white/10 !text-white"
          >
            评估
          </RouterLink>
        </nav>
      </div>
    </header>
    <main class="flex-1 px-6 py-10 sm:px-8 sm:py-14">
      <div class="mx-auto w-full max-w-4xl">
        <RouterView />
      </div>
    </main>
  </div>
</template>

<style scoped>
.mdn-header-text-muted {
  color: rgba(255, 255, 255, 0.85);
}
</style>
