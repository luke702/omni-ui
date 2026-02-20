import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes = [
  { path: '/login', name: 'Login', component: () => import('@/views/Login.vue'), meta: { requiresAuth: false } },
  { path: '/register', name: 'Register', component: () => import('@/views/Register.vue'), meta: { requiresAuth: false } },
  { path: '/', redirect: '/projects' },
  { path: '/projects', name: 'ProjectList', component: () => import('@/views/ProjectList.vue'), meta: { requiresAuth: true } },
  { path: '/projects/:projectId/testcases', name: 'TestCaseList', component: () => import('@/views/TestCaseList.vue'), meta: { requiresAuth: true } },
  { path: '/projects/:projectId/recording', name: 'Recording', component: () => import('@/views/Recording.vue'), meta: { requiresAuth: true } },
  // 兼容旧链接：/record 原本是内存会话的试验页，容易 404；统一重定向到扩展录制
  { path: '/projects/:projectId/record', redirect: (to) => `/projects/${to.params.projectId}/recording` },
  { path: '/projects/:projectId/testcases/new', name: 'TestCaseNew', component: () => import('@/views/TestCaseEdit.vue'), meta: { requiresAuth: true } },
  { path: '/projects/:projectId/testcases/:testcaseId/edit', name: 'TestCaseEdit', component: () => import('@/views/TestCaseEdit.vue'), meta: { requiresAuth: true } },
  { path: '/projects/:projectId/executions', name: 'ProjectExecutionList', component: () => import('@/views/ExecutionList.vue'), meta: { requiresAuth: true } },
  { path: '/executions', name: 'ExecutionList', component: () => import('@/views/ExecutionList.vue'), meta: { requiresAuth: true } },
  { path: '/executions/:executionId', name: 'ExecutionDetail', component: () => import('@/views/ExecutionDetail.vue'), meta: { requiresAuth: true } },
  { path: '/batch-runs', name: 'BatchRunList', component: () => import('@/views/BatchRunList.vue'), meta: { requiresAuth: true } },
  { path: '/batch-runs/:batchId', name: 'BatchRunDetail', component: () => import('@/views/BatchRunDetail.vue'), meta: { requiresAuth: true } },
  // Qt 自动化（独立于浏览器）
  { path: '/qt/projects', name: 'QtProjectList', component: () => import('@/views/qt/QtProjectList.vue'), meta: { requiresAuth: true } },
  { path: '/qt/projects/:projectId/testcases', name: 'QtTestCaseList', component: () => import('@/views/qt/QtTestCaseList.vue'), meta: { requiresAuth: true } },
  { path: '/qt/projects/:projectId/testcases/:caseId/edit', name: 'QtTestCaseEdit', component: () => import('@/views/qt/QtTestCaseDetail.vue'), meta: { requiresAuth: true } },
  { path: '/qt/projects/:projectId/recording', name: 'QtRecording', component: () => import('@/views/qt/QtRecording.vue'), meta: { requiresAuth: true } },
  { path: '/qt/executions', name: 'QtExecutionList', component: () => import('@/views/qt/QtExecutionList.vue'), meta: { requiresAuth: true } },
  { path: '/qt/executions/:executionId', name: 'QtExecutionDetail', component: () => import('@/views/qt/QtExecutionDetail.vue'), meta: { requiresAuth: true } },
  { path: '/qt/projects/:projectId/batch-runs', name: 'QtBatchRuns', component: () => import('@/views/qt/QtBatchRuns.vue'), meta: { requiresAuth: true } },
  { path: '/qt/batch-runs/:batchId', name: 'QtBatchRunDetail', component: () => import('@/views/qt/QtBatchRunDetail.vue'), meta: { requiresAuth: true } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()

  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    next({ name: 'Login', query: { redirect: to.fullPath } })
  } else if (!to.meta.requiresAuth && authStore.isAuthenticated && (to.name === 'Login' || to.name === 'Register')) {
    // 点击「退出」带 logout=1 时允许留在登录页，不重定向
    if (to.name === 'Login' && to.query.logout === '1') {
      next()
    } else {
      next({ name: 'ProjectList' })
    }
  } else {
    next()
  }
})

// 监听认证状态变化，如果token失效则自动跳转到登录页
router.afterEach((to, from) => {
  const authStore = useAuthStore()
  
  // 如果是从需要认证的页面跳转，但认证已失效，则跳转到登录页
  if (from.meta.requiresAuth && !authStore.isAuthenticated) {
    router.push({ name: 'Login', query: { redirect: from.fullPath } })
  }
})

export default router
