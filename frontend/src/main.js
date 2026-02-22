import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import './assets/fonts.css'
import App from './App.vue'
import router from './router'
import { useAuthStore } from '@/stores/auth'
import { startTokenExpirationMonitor } from '@/utils/auth'

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
app.use(router)
app.use(ElementPlus)

// 启动应用后初始化认证监控
app.mount('#app')

// 在应用挂载后启动token监控
const authStore = useAuthStore()
const stopMonitoring = startTokenExpirationMonitor(() => {
  // token过期时的处理逻辑
  authStore.logout()
  router.push({ name: 'Login', query: { expired: '1' } })
})

// 在应用卸载时停止监控
window.addEventListener('beforeunload', () => {
  stopMonitoring()
})
