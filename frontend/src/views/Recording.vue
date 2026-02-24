<template>
  <div class="page recording-page">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <button type="button" class="back-btn" @click="goBack">
          <span class="back-icon">←</span>
          <span>返回</span>
        </button>
        <div class="header-title">
          <h1 class="page-title">脚本录制</h1>
          <span class="page-subtitle">真实页面操作会被记录并可复刻执行</span>
        </div>
      </div>
      <div class="header-right">
        <span :class="['status-tag', status]">
          <span v-if="status === 'recording'" class="status-dot"></span>
          {{ statusLabel(status) }}
        </span>
      </div>
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-state">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>正在创建录制会话…</span>
    </div>

    <template v-else>
      <!-- 操作卡片 -->
      <div class="card action-card">
        <div class="action-section">
          <div class="section-header">
            <h3 class="section-title">录制控制</h3>
            <span class="step-count">已录步骤：{{ steps.length }}</span>
          </div>
          
          <div class="info-row">
            <div class="info-item">
              <span class="info-label">会话 ID</span>
              <span class="info-value mono">{{ sessionId }}</span>
              <el-button type="primary" link size="small" @click="copy(sessionId)">复制</el-button>
            </div>
          </div>
          
          <div class="url-row">
            <span class="info-label">开始录制 URL</span>
            <el-input
              v-model="startUrl"
              placeholder="输入要录制页面的地址，如 https://example.com/login"
              class="url-input"
              clearable
            />
          </div>
          
          <div class="action-buttons">
            <el-button type="primary" size="default" @click="openStartUrl">
              <svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"/>
                <polygon points="10,8 16,12 10,16" fill="currentColor"/>
              </svg>
              打开并开始录制
            </el-button>
            <el-button @click="refresh">手动刷新</el-button>
            <el-button type="danger" :disabled="status !== 'recording'" @click="stop">停止录制</el-button>
            <el-button type="success" :disabled="steps.length === 0" @click="convert">生成测试用例</el-button>
          </div>
        </div>
      </div>

      <!-- 使用说明 -->
      <div class="card tips-card">
        <div class="tips-header">
          <h3 class="section-title">使用方法（需安装录制扩展）</h3>
          <el-button type="primary" link @click="downloadExt">下载扩展</el-button>
        </div>
        <ol class="tips-list">
          <li>安装并启用扩展（Chrome/Edge）。chrome://extensions/ 或 edge://extensions/ 打开扩展管理页。</li>
          <li>点击上方「打开并开始录制」，在目标系统页面正常操作（点击、输入、跳转）。</li>
          <li>扩展会把操作实时上报并转换为步骤，下方会实时显示。</li>
          <li>完成后点击「停止录制」→「生成测试用例」。</li>
        </ol>
        <div class="tips-warn">
          注意：为保证可复刻执行，推荐被测系统提供稳定定位（如 <code>data-testid</code>）。
        </div>
      </div>

      <!-- 步骤列表 -->
      <div class="card steps-card">
        <div class="section-header">
          <h3 class="section-title">已录步骤（实时）</h3>
          <span class="step-count">{{ steps.length }} 条</span>
        </div>
        
        <div v-if="steps.length === 0" class="empty-steps">
          <svg class="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <path d="M15 15l-2 5L9 9l11 4-5 2zm0 0l5 5M7.188 2.239l.777 2.897M5.136 7.965l-2.898-.777M13.95 4.05l-2.122 2.122m-5.657 5.656l-2.12 2.122"/>
          </svg>
          <p class="empty-text">暂无步骤，请在目标系统页面操作</p>
        </div>
        
        <ul v-else class="steps-list">
          <li v-for="(s, i) in steps" :key="i" class="step-item">
            <span class="step-index">{{ i + 1 }}</span>
            <span class="step-action">{{ s.action }}</span>
            <span class="step-selector">{{ s.selector || '—' }}</span>
            <span v-if="s.value" class="step-value">"{{ s.value }}"</span>
          </li>
        </ul>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createRecordingSession, getRecordingSession, stopRecordingSession, convertRecordingToTestCase, downloadExtension } from '@/api/recording'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const projectId = ref(route.params.projectId || '')
const sessionId = ref(route.query.session_id || '')
const startUrl = ref('')
const steps = ref([])
const status = ref('recording')
const loading = ref(true)
let timer = null

function goBack() {
  router.push(`/projects/${projectId.value}/testcases`)
}

function statusLabel(s) {
  const map = { recording: '录制中', stopped: '已停止', converted: '已生成' }
  return map[s] || s
}

async function init() {
  loading.value = true
  try {
    if (!sessionId.value) {
      const res = await createRecordingSession(projectId.value)
      const data = res.data?.data ?? res.data
      sessionId.value = data.session_id
      startUrl.value = data.start_url
      router.replace({ query: { ...route.query, session_id: sessionId.value } })
    }
    await refresh()
  } catch (e) {
    ElMessage.error(e?.response?.data?.message || e?.message || '创建录制会话失败')
  } finally {
    loading.value = false
  }
}

async function refresh() {
  if (!sessionId.value) return
  const res = await getRecordingSession(sessionId.value)
  const data = res.data?.data ?? res.data
  status.value = data?.status || status.value
  steps.value = Array.isArray(data?.steps) ? data.steps : []
}

function openStartUrl() {
  if (!startUrl.value) {
    ElMessage.warning('请输入录制URL')
    return
  }
  // 使用 width/height 等特征打开新窗口（而非新页签）
  const features = 'noopener,noreferrer,width=1280,height=800,menubar=no,toolbar=no,location=yes,scrollbars=yes'
  window.open(startUrl.value, '_blank', features)
}

async function stop() {
  if (!sessionId.value) return
  await stopRecordingSession(sessionId.value)
  await refresh()
  ElMessage.success('已停止录制')
}

async function convert() {
  if (!sessionId.value) return
  const name = await ElMessageBox.prompt('请输入测试用例名称', '生成测试用例', {
    confirmButtonText: '生成',
    cancelButtonText: '取消',
    inputValue: '系统登录（录制）',
  }).then(r => r.value).catch(() => '')
  if (!name) return
  const res = await convertRecordingToTestCase(sessionId.value, name)
  const data = res.data?.data ?? res.data
  const tcid = data?.testcase_id
  if (tcid) {
    ElMessage.success('已生成测试用例')
    router.push(`/projects/${projectId.value}/testcases/${tcid}/edit`)
  }
}

async function copy(text) {
  try {
    await navigator.clipboard.writeText(String(text))
    ElMessage.success('已复制')
  } catch {
    ElMessage.warning('复制失败')
  }
}

async function downloadExt() {
  try {
    const res = await downloadExtension()
    const blob = res.data
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    const cd = res.headers['content-disposition']
    const match = cd?.match(/filename\*?=(?:UTF-8'')?["']?([^"'\s]+)["']?/i) || cd?.match(/filename=([^;\s]+)/)
    a.download = (match?.[1]?.replace(/^["']|["']$/g, '') || 'recorder_extension.zip').trim()
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('扩展已开始下载')
  } catch (e) {
    ElMessage.error(e.response?.data?.message || e.message || '下载失败')
  }
}

onMounted(() => {
  init()
  timer = setInterval(() => {
    if (sessionId.value) refresh()
  }, 1000)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>

<style scoped>
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 16px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.back-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  font-size: 13px;
  color: var(--text-secondary);
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all 0.15s ease;
}

.back-btn:hover {
  color: var(--primary);
  border-color: var(--primary);
  background: var(--primary-bg);
}

.back-icon {
  font-size: 14px;
}

.header-title {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.page-title {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
  color: var(--text-primary);
}

.page-subtitle {
  font-size: 13px;
  color: var(--text-secondary);
}

/* 状态标签 */
.status-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  font-size: 13px;
  font-weight: 500;
  border-radius: var(--radius-md);
}

.status-tag.recording {
  background: var(--danger-bg);
  color: var(--danger);
}

.status-tag.stopped {
  background: var(--hover-bg);
  color: var(--text-secondary);
}

.status-tag.converted {
  background: var(--success-bg);
  color: var(--success);
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--danger);
  animation: pulse 1.2s ease-in-out infinite;
}

@keyframes pulse {
  50% { opacity: 0.5; }
}

/* 加载状态 */
.loading-state {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 80px 0;
  color: var(--text-secondary);
  font-size: 14px;
}

/* 卡片 */
.card {
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  background: var(--card-bg);
  margin-bottom: 16px;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.section-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

.step-count {
  font-size: 13px;
  color: var(--text-secondary);
}

/* 操作卡片 */
.action-card {
  padding: 20px;
}

.info-row {
  margin-bottom: 16px;
}

.info-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.info-label {
  font-size: 13px;
  color: var(--text-secondary);
  min-width: 80px;
}

.info-value {
  font-size: 13px;
  color: var(--text-primary);
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}

.url-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}

.url-input {
  flex: 1;
  max-width: 600px;
}

.action-buttons {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.btn-icon {
  width: 16px;
  height: 16px;
  margin-right: 6px;
}

/* 提示卡片 */
.tips-card {
  padding: 20px;
}

.tips-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.tips-list {
  margin: 0;
  padding-left: 20px;
  color: var(--text-secondary);
  font-size: 13px;
  line-height: 1.8;
}

.tips-list li {
  margin: 4px 0;
}

.tips-warn {
  margin-top: 12px;
  padding: 12px;
  background: var(--page-bg);
  border-radius: var(--radius-md);
  font-size: 12px;
  color: var(--text-secondary);
}

.tips-warn code {
  padding: 2px 6px;
  background: var(--hover-bg);
  border-radius: 4px;
  font-family: ui-monospace, monospace;
}

/* 步骤卡片 */
.steps-card {
  padding: 20px;
}

.empty-steps {
  padding: 40px;
  text-align: center;
}

.empty-icon {
  width: 48px;
  height: 48px;
  color: var(--text-tertiary);
  margin-bottom: 12px;
}

.empty-text {
  margin: 0;
  font-size: 14px;
  color: var(--text-secondary);
}

.steps-list {
  list-style: none;
  padding: 0;
  margin: 0;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.step-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  border-bottom: 1px solid var(--border);
  font-size: 13px;
}

.step-item:last-child {
  border-bottom: none;
}

.step-item:hover {
  background: var(--hover-bg);
}

.step-index {
  width: 32px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--primary-bg);
  color: var(--primary);
  font-weight: 600;
  font-size: 12px;
  border-radius: 4px;
}

.step-action {
  width: 80px;
  color: var(--primary);
  font-weight: 500;
}

.step-selector {
  flex: 1;
  color: var(--text-secondary);
  word-break: break-all;
}

.step-value {
  color: var(--text-primary);
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* 响应式 */
@media (max-width: 768px) {
  .info-item {
    flex-wrap: wrap;
  }
  
  .url-row {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .url-input {
    width: 100%;
    max-width: none;
  }
  
  .action-buttons {
    flex-direction: column;
  }
  
  .action-buttons .el-button {
    width: 100%;
  }
}
</style>
