<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <div class="flex min-h-screen flex-col bg-gray-50 dark:bg-gray-800">
    <header class="border-b border-gray-200 bg-white px-6 py-4 shadow-sm dark:border-gray-700 dark:bg-gray-900 dark:shadow-none">
      <nav class="flex items-center gap-2">
        <span class="mr-8 text-lg font-medium text-gray-800 dark:text-gray-200">RAG 知识库</span>
        <RouterLink
          to="/"
          class="rounded-lg px-4 py-2.5 text-sm text-gray-600 transition-colors hover:bg-gray-100 hover:text-gray-900 dark:text-gray-400 dark:hover:bg-gray-800 dark:hover:text-gray-200"
          exact-active-class="!bg-gray-100 !font-medium !text-gray-900 dark:!bg-gray-800 dark:!text-gray-100"
        >
          知识库管理
        </RouterLink>
        <RouterLink
          to="/ask"
          class="rounded-lg px-4 py-2.5 text-sm text-gray-600 transition-colors hover:bg-gray-100 hover:text-gray-900 dark:text-gray-400 dark:hover:bg-gray-800 dark:hover:text-gray-200"
          exact-active-class="!bg-gray-100 !font-medium !text-gray-900 dark:!bg-gray-800 dark:!text-gray-100"
        >
          问答
        </RouterLink>
        <RouterLink
          to="/eval"
          class="rounded-lg px-4 py-2.5 text-sm text-gray-600 transition-colors hover:bg-gray-100 hover:text-gray-900 dark:text-gray-400 dark:hover:bg-gray-800 dark:hover:text-gray-200"
          exact-active-class="!bg-gray-100 !font-medium !text-gray-900 dark:!bg-gray-800 dark:!text-gray-100"
        >
          评估
        </RouterLink>
      </nav>
    </header>
    <main class="flex-1 px-6 py-10 sm:px-8">
      <div class="mx-auto max-w-4xl">
        <RouterView />
      </div>
    </main>
  </div>
</template>
