<template>
  <div class="page qt-recording">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <button type="button" class="back-btn" @click="goBack">
          <span class="back-icon">←</span>
          <span>返回</span>
        </button>
        <div class="header-title">
          <h1 class="page-title">Qt 录制</h1>
          <span class="page-subtitle">使用 Win32 录制器录制目标应用操作</span>
        </div>
      </div>
      <div class="header-right">
        <span v-if="sessionId" :class="['status-tag', status]">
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
          
          <div v-if="sessionId" class="info-row">
            <div class="info-item">
              <span class="info-label">会话 ID</span>
              <span class="info-value mono">{{ sessionId }}</span>
              <el-button type="primary" link size="small" @click="copy(sessionId)">复制</el-button>
            </div>
          </div>
          
          <div v-if="appPath" class="info-row">
            <div class="info-item">
              <span class="info-label">目标 exe</span>
              <span class="info-value mono truncate">{{ appPath }}</span>
              <el-button type="primary" link size="small" @click="copy(appPath)">复制</el-button>
            </div>
          </div>
          
          <div class="action-buttons">
            <el-button v-if="!sessionId || status !== 'recording'" type="primary" @click="startRecording">
              <svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"/>
                <circle cx="12" cy="12" r="4" fill="currentColor"/>
              </svg>
              开始录制
            </el-button>
            <el-button v-else type="danger" @click="stopRecording">
              <svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="6" y="6" width="12" height="12" rx="1"/>
              </svg>
              停止录制
            </el-button>
          </div>
        </div>
      </div>

      <!-- Win32 录制器 -->
      <div v-if="sessionId && status === 'recording'" class="card recorder-card">
        <div class="section-header">
          <h3 class="section-title">Win32 录制器</h3>
        </div>
        <p v-if="win32RecorderMessage" class="recorder-message">{{ win32RecorderMessage }}</p>
        <p v-else class="recorder-hint">在目标窗口内左键点击即可录制步骤</p>
        
        <div class="recorder-actions">
          <el-button type="success" size="small" :loading="win32Starting" @click="launchWin32Recorder">
            {{ win32RecorderCommand ? '再次启动' : '启动录制器' }}
          </el-button>
        </div>
        
        <div v-if="win32RecorderCommand" class="command-section">
          <div class="command-label">本机执行命令</div>
          <div class="command-box">
            <code class="command-text">{{ win32RecorderCommand }}</code>
            <el-button type="primary" link size="small" @click="copy(win32RecorderCommand)">复制</el-button>
          </div>
          <p class="command-hint">
            在项目根目录打开终端执行。将 &lt;你的Token&gt; 替换为当前登录 Token。
            <el-button type="primary" link size="small" @click="copyTokenThenHint">复制 Token</el-button>
          </p>
        </div>
      </div>

      <!-- 生成用例 -->
      <div v-if="sessionId && status === 'stopped'" class="card convert-card">
        <div class="convert-section">
          <el-input v-model="caseName" placeholder="输入用例名称" class="case-name-input" />
          <el-button type="primary" :disabled="!caseName.trim()" @click="convert">转为用例</el-button>
        </div>
      </div>

      <!-- 使用说明 -->
      <div class="card tips-card">
        <h3 class="section-title">使用步骤</h3>
        <ol class="tips-list">
          <li>确保本机已安装依赖：<code>pip install pywin32 pynput requests</code></li>
          <li>点击「开始录制」会尝试启动目标程序和 Win32 录制器</li>
          <li>在目标应用窗口内左键点击需要录制的控件</li>
          <li>录制完成后点击「停止录制」→ 输入用例名称 →「转为用例」</li>
        </ol>
      </div>

      <!-- 步骤列表 -->
      <div v-if="steps.length" class="card steps-card">
        <div class="section-header">
          <h3 class="section-title">已录步骤</h3>
          <span class="step-count">{{ steps.length }} 条</span>
        </div>
        
        <ul class="steps-list">
          <li v-for="(s, i) in steps" :key="i" class="step-item">
            <div class="step-main">
              <span class="step-index">{{ i + 1 }}</span>
              <span class="step-action">{{ actionLabel(s.action) }}</span>
              <span class="step-content">{{ stepContent(s) }}</span>
              <span v-if="s.timestamp" class="step-time">{{ formatTs(s.timestamp) }}</span>
            </div>
            <div v-if="showFullJson[i]" class="step-json">
              <pre>{{ JSON.stringify(s, null, 2) }}</pre>
            </div>
            <button type="button" class="toggle-btn" @click="toggleJson(i)">
              {{ showFullJson[i] ? '收起' : '展开' }}详情
            </button>
          </li>
        </ul>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  createQtRecordingSession,
  getQtRecordingSession,
  stopQtRecording,
  convertQtRecording,
  startWin32Recorder,
} from '@/api/qt'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const projectId = ref(route.params.projectId || '')
const loading = ref(false)
const sessionId = ref('')
const appPath = ref('')
const status = ref('')
const steps = ref([])
const caseName = ref('')
const showFullJson = ref({})
const win32Starting = ref(false)
const win32RecorderMessage = ref('')
const win32RecorderCommand = ref('')
let timer = null

function goBack() {
  router.back()
}

function statusLabel(s) {
  const map = { recording: '录制中', stopped: '已停止' }
  return map[s] || s
}

function actionLabel(action) {
  const map = { click: '点击', fill: '输入', assert_visible: '断言-存在', assert_text: '断言-文本', navigate: '导航', get_text: '取文本', wait_for_selector: '等待', screenshot: '截图' }
  return map[action] || action
}

function stepContent(s) {
  const c = s.content ?? s.content_value ?? ''
  if (typeof c === 'string' && c.trim()) return c.trim()
  if (s.action === 'fill' && (s.value != null && String(s.value).trim())) return String(s.value).trim()
  return '—'
}

function formatTs(ts) {
  if (ts == null) return '—'
  const t = typeof ts === 'number' ? ts : parseInt(ts, 10)
  if (Number.isNaN(t)) return String(ts)
  const d = new Date(t)
  return d.toLocaleString()
}

function toggleJson(i) {
  showFullJson.value = { ...showFullJson.value, [i]: !showFullJson.value[i] }
}

async function startRecording() {
  if (!projectId.value) return
  loading.value = true
  win32RecorderMessage.value = ''
  win32RecorderCommand.value = ''
  try {
    const res = await createQtRecordingSession(projectId.value)
    const data = res.data?.data ?? res.data
    sessionId.value = data?.session_id ?? ''
    appPath.value = data?.app_path ?? ''
    status.value = data?.status ?? 'recording'
    steps.value = []
    caseName.value = ''
    loading.value = false
    if (data?.app_started) {
      ElMessage.success('目标程序已启动')
    } else if (data?.app_start_error) {
      ElMessage.warning('目标程序未启动: ' + data.app_start_error)
    }
    if (sessionId.value) {
      await launchWin32Recorder()
    }
  } catch (e) {
    ElMessage.error(e?.response?.data?.message || e?.message || '创建会话失败')
  } finally {
    loading.value = false
  }
}

async function launchWin32Recorder() {
  if (!sessionId.value) return
  win32Starting.value = true
  win32RecorderMessage.value = ''
  win32RecorderCommand.value = ''
  try {
    const token = localStorage.getItem('token') || ''
    const targetExe = appPath.value ? appPath.value.replace(/^.*[/\\]/, '') : ''
    const baseUrl = typeof window !== 'undefined' ? window.location.origin : ''
    const res = await startWin32Recorder(sessionId.value, {
      token,
      target_exe: targetExe,
      base_url: baseUrl,
    })
    const data = res.data?.data ?? res.data
    win32RecorderMessage.value = data?.message ?? ''
    win32RecorderCommand.value = data?.command ?? ''
    if (data?.started) ElMessage.success('Win32 录制器已启动')
    else if (data?.command) ElMessage.info('请复制下方命令在本机终端执行')
  } catch (e) {
    ElMessage.error(e?.response?.data?.message || e?.message || '请求失败')
  } finally {
    win32Starting.value = false
  }
}

async function stopRecording() {
  if (!sessionId.value) return
  await stopQtRecording(sessionId.value)
  const res = await getQtRecordingSession(sessionId.value)
  const data = res.data?.data ?? res.data
  appPath.value = data?.app_path ?? appPath.value
  status.value = data?.status ?? 'stopped'
  steps.value = normalizeStepsFromResponse(data)
}

async function convert() {
  if (!sessionId.value || !caseName.value?.trim()) return
  try {
    const res = await convertQtRecording(sessionId.value, caseName.value.trim())
    const data = res.data?.data ?? res.data
    const tcId = data?.testcase_id
    ElMessage.success('已转为用例')
    if (tcId) router.push(`/qt/projects/${projectId.value}/testcases`)
  } catch (e) {
    ElMessage.error(e?.response?.data?.message || e?.message || '转换失败')
  }
}

function normalizeStepsFromResponse(data) {
  if (!data) return []
  const raw = data.steps ?? data.data?.steps
  return Array.isArray(raw) ? raw : []
}

async function refresh() {
  if (!sessionId.value) return
  const res = await getQtRecordingSession(sessionId.value)
  const data = res.data?.data ?? res.data
  status.value = data?.status ?? status.value
  appPath.value = data?.app_path ?? appPath.value
  const nextSteps = normalizeStepsFromResponse(data)
  steps.value = nextSteps.length > 0 ? nextSteps : steps.value
}

async function copy(text) {
  try {
    await navigator.clipboard.writeText(String(text))
    ElMessage.success('已复制')
  } catch {
    ElMessage.warning('复制失败')
  }
}

function copyTokenThenHint() {
  try {
    const t = localStorage.getItem('token')
    if (!t) { ElMessage.warning('未登录或 Token 为空'); return }
    navigator.clipboard.writeText(t)
    ElMessage.success('Token 已复制，请粘贴到命令中替换 <你的Token>')
  } catch {
    ElMessage.warning('复制失败')
  }
}

onMounted(() => {
  timer = setInterval(refresh, 2000)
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
  margin-bottom: 12px;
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

.truncate {
  max-width: 300px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.action-buttons {
  display: flex;
  gap: 12px;
}

.btn-icon {
  width: 16px;
  height: 16px;
  margin-right: 6px;
}

/* 录制器卡片 */
.recorder-card {
  padding: 20px;
}

.recorder-message,
.recorder-hint {
  margin: 0 0 12px;
  font-size: 13px;
  color: var(--text-secondary);
}

.recorder-actions {
  margin-bottom: 12px;
}

.command-section {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
}

.command-label {
  font-size: 13px;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.command-box {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: var(--page-bg);
  border-radius: var(--radius-md);
}

.command-text {
  flex: 1;
  font-family: ui-monospace, monospace;
  font-size: 12px;
  color: var(--text-primary);
  word-break: break-all;
}

.command-hint {
  margin: 8px 0 0;
  font-size: 12px;
  color: var(--text-secondary);
}

/* 转换卡片 */
.convert-card {
  padding: 20px;
}

.convert-section {
  display: flex;
  gap: 12px;
  align-items: center;
}

.case-name-input {
  max-width: 300px;
}

/* 提示卡片 */
.tips-card {
  padding: 20px;
}

.tips-list {
  margin: 12px 0 0;
  padding-left: 20px;
  color: var(--text-secondary);
  font-size: 13px;
  line-height: 1.8;
}

.tips-list code {
  padding: 2px 6px;
  background: var(--hover-bg);
  border-radius: 4px;
  font-family: ui-monospace, monospace;
  font-size: 12px;
}

/* 步骤卡片 */
.steps-card {
  padding: 20px;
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
  padding: 14px 16px;
  border-bottom: 1px solid var(--border);
}

.step-item:last-child {
  border-bottom: none;
}

.step-main {
  display: flex;
  align-items: center;
  gap: 12px;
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
  width: 72px;
  font-weight: 500;
  color: var(--primary);
}

.step-content {
  flex: 1;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.step-time {
  font-size: 12px;
  color: var(--text-tertiary);
}

.step-json {
  margin-top: 12px;
  padding: 12px;
  background: var(--page-bg);
  border-radius: var(--radius-sm);
  overflow: auto;
  max-height: 300px;
}

.step-json pre {
  margin: 0;
  font-size: 11px;
  font-family: ui-monospace, monospace;
  white-space: pre-wrap;
  word-break: break-all;
}

.toggle-btn {
  margin-top: 8px;
  padding: 4px 10px;
  font-size: 12px;
  color: var(--text-secondary);
  background: var(--page-bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all 0.15s ease;
}

.toggle-btn:hover {
  background: var(--hover-bg);
  color: var(--primary);
}

/* 响应式 */
@media (max-width: 768px) {
  .info-item {
    flex-wrap: wrap;
  }
  
  .convert-section {
    flex-direction: column;
    align-items: stretch;
  }
  
  .case-name-input {
    max-width: none;
  }
}
</style>
