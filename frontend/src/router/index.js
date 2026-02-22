import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes = [
  { path: '/login', name: 'Login', component: () => import('@/views/Login.vue'), meta: { requiresAuth: false } },
  { path: '/register', name: 'Register', component: () => import('@/views/Register.vue'), meta: { requiresAuth: false } },
  { path: '/', redirect: '/projects' },
  { path: '/statistics', name: 'Statistics', component: () => import('@/views/Statistics.vue'), meta: { requiresAuth: true } },
  { path: '/import', name: 'ExcelImport', component: () => import('@/views/ExcelImport.vue'), meta: { requiresAuth: true } },
  { path: '/settings/llm', name: 'LLMSettings', component: () => import('@/views/LLMSettings.vue'), meta: { requiresAuth: true } },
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

  // 只检查需要认证的页面，未登录则跳转登录页
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    next({ name: 'Login', query: { redirect: to.fullPath } })
  } else {
    next()
  }
})

export default router
