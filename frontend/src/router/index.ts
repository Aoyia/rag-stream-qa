import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'home', component: HomeView },
    { path: '/ask', name: 'ask', component: () => import('../views/AskView.vue') },
    { path: '/eval', name: 'eval', component: () => import('../views/EvalView.vue') },
  ],
})

export default router
