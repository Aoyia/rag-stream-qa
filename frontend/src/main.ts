// 1. Arco 样式优先
import '@arco-design/web-vue/dist/arco.css'
// 2. 项目全局样式（base + 根布局）
import './assets/main.css'
// 3. Tailwind 工具类
import './assets/tailwind.css'

import ArcoVue from '@arco-design/web-vue'
import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'

const app = createApp(App)
app.use(ArcoVue)
app.use(createPinia())
app.use(router)

app.mount('#app')
