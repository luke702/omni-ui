<template>
  <div class="page qt-recording">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">← 返回</button>
      <h1 class="page-title">Qt 录制</h1>
      <span class="muted">使用 Win32 录制器（pywinauto）录制目标应用操作，生成用例步骤（不依赖 UIA）</span>
    </div>

    <div class="card content-card">
      <div v-if="loading" class="muted">正在创建录制会话…</div>
      <template v-else>
        <div class="tips">
          <p class="tip-title">使用步骤</p>
          <ol>
            <li>确保本机已安装依赖：<code>pip install pywin32 pynput requests</code>（或在项目下执行 <code>pip install -r backend/scripts/requirements-qt-runner.txt</code>）。</li>
            <li>点击「开始录制」会同时尝试<strong>在后端所在机器上</strong>启动目标程序；若您通过浏览器远程访问，请在本机先手动打开目标程序。并自动尝试启动 Win32 录制器；若未启动，请复制下方命令到<strong>项目根目录</strong>下的终端执行。</li>
            <li>在<strong>目标应用窗口内</strong>左键点击需要录制的控件；<strong>输入框</strong>：先点击输入框、输入内容后，再点击其它控件（如按钮）即可录下输入内容，步骤会每 2 秒刷新。</li>
            <li>录制完成后点击「停止录制」→ 输入用例名称 →「转为用例」。</li>
          </ol>
        </div>
        <div class="row" v-if="sessionId">
          <span class="label">会话 ID</span>
          <span class="mono">{{ sessionId }}</span>
          <el-button type="primary" link size="small" @click="copy(sessionId)">复制</el-button>
        </div>
        <div class="row" v-if="appPath">
          <span class="label">目标 exe</span>
          <span class="mono truncate flex-1">{{ appPath }}</span>
          <el-button type="primary" link size="small" @click="copy(appPath)">复制</el-button>
        </div>
        <div class="actions">
          <el-button v-if="!sessionId || status !== 'recording'" type="primary" @click="startRecording">开始录制</el-button>
          <el-button v-else type="danger" @click="stopRecording">停止录制</el-button>
        </div>
        <div v-if="sessionId && status === 'recording'" class="win32-recorder-section">
          <p class="tip-title">Win32 录制器（pywinauto，不加载 UIA）</p>
          <p v-if="win32RecorderMessage" class="muted hint">{{ win32RecorderMessage }}</p>
          <p v-else class="muted hint">在目标窗口内左键点击即可录制步骤。若录制器未自动启动，请点击下方「再次启动」或复制命令到本机终端执行。</p>
          <div class="row">
            <el-button type="success" size="small" :loading="win32Starting" @click="launchWin32Recorder">{{ win32RecorderCommand ? '再次启动' : '启动录制器' }}</el-button>
          </div>
          <div v-if="win32RecorderCommand" class="row">
            <span class="label">本机执行</span>
            <span class="mono truncate flex-1">{{ win32RecorderCommand }}</span>
            <el-button type="primary" link size="small" @click="copy(win32RecorderCommand)">复制</el-button>
          </div>
          <p v-if="win32RecorderCommand" class="muted hint">在<strong>项目根目录</strong>打开终端，复制下方命令，将 &lt;你的Token&gt; 替换为当前登录 Token 后执行。<el-button type="primary" link size="small" @click="copyTokenThenHint">复制 Token</el-button></p>
          <p v-if="sessionId && status === 'recording'" class="muted hint">若点击目标窗口后步骤未出现，请确认：1) 目标 exe 与当前项目配置一致；2) 录制器已启动且无报错；3) 本机网络可访问当前页面对应的后端地址。</p>
        </div>
        <div v-if="sessionId && status === 'stopped'" class="actions">
          <el-input v-model="caseName" placeholder="输入用例名称" style="width: 240px; margin-right: 8px" />
          <el-button type="primary" :disabled="!caseName.trim()" @click="convert">转为用例</el-button>
        </div>
        <div v-if="steps.length" class="steps-section">
          <p class="steps-title">已录步骤（{{ steps.length }} 条）</p>
          <p class="muted step-tip">展示每条步骤的完整内容（操作类型、内容/输入值、选择器与坐标等）。若只有点击没有「输入」步骤，请先点击输入框再输入内容，或录制后在用例详情中为输入框补填内容。</p>
          <ul class="steps-list">
            <li v-for="(s, i) in steps" :key="i" class="step-item">
              <div class="step-header">
                <span class="idx">{{ i + 1 }}</span>
                <span class="act">{{ actionLabel(s.action) }}</span>
                <span class="content-col">{{ stepContent(s) }}</span>
                <span v-if="s.timestamp" class="ts">{{ formatTs(s.timestamp) }}</span>
              </div>
              <div class="step-detail">
                <template v-if="s.action === 'fill' && (s.value != null && String(s.value) !== '')">
                  <div class="detail-row"><span class="detail-label">输入值</span><span class="detail-val">{{ s.value }}</span></div>
                </template>
                <template v-if="s.selector_qt">
                  <div class="detail-row"><span class="detail-label">strategy</span><span class="detail-val mono">{{ s.selector_qt.strategy || '—' }}</span></div>
                  <template v-if="s.selector_qt.value && typeof s.selector_qt.value === 'object'">
                    <div v-for="(val, key) in s.selector_qt.value" :key="key" class="detail-row">
                      <span class="detail-label">{{ key }}</span>
                      <span class="detail-val mono">{{ formatSelectorVal(val) }}</span>
                    </div>
                  </template>
                </template>
                <template v-if="s.delay_before_ms != null">
                  <div class="detail-row"><span class="detail-label">delay_before_ms</span><span class="detail-val">{{ s.delay_before_ms }}</span></div>
                </template>
              </div>
              <div v-if="showFullJson[i]" class="step-json">
                <pre>{{ JSON.stringify(s, null, 2) }}</pre>
              </div>
              <button type="button" class="toggle-json" @click="toggleJson(i)">{{ showFullJson[i] ? '收起 JSON' : '展开完整 JSON' }}</button>
            </li>
          </ul>
        </div>
      </template>
    </div>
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

function selectorSummary(s) {
  const q = s.selector_qt
  if (!q || typeof q !== 'object') return '—'
  const v = q.value
  if (typeof v === 'object' && v !== null) {
    // 支持 UIA (Name/AutomationId) 和 win32 (title/class_name) 两种策略
    return v.Name || v.title || v.AutomationId || v.class_name || v.path || JSON.stringify(v).slice(0, 40)
  }
  return String(v).slice(0, 40) || '—'
}

function formatTs(ts) {
  if (ts == null) return '—'
  const t = typeof ts === 'number' ? ts : parseInt(ts, 10)
  if (Number.isNaN(t)) return String(ts)
  const d = new Date(t)
  return d.toLocaleString()
}

function formatSelectorVal(val) {
  if (val == null) return '—'
  if (Array.isArray(val)) return val.join(', ')
  if (typeof val === 'object') return JSON.stringify(val)
  return String(val)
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
    ElMessage.success('Token 已复制，请粘贴到命令中替换 <你的Token> 后执行')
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
.page-head { align-items: center; gap: 12px; flex-wrap: wrap; }
.content-card { padding: 24px; }
.tips { margin-bottom: 20px; padding: 16px; background: var(--page-bg); border-radius: var(--radius-md); border: 1px solid var(--border); }
.tip-title { margin: 0 0 10px; font-weight: 600; font-size: 14px; }
.tips ol { margin: 0; padding-left: 20px; }
.tips li { margin: 6px 0; }
.tips code { padding: 2px 6px; background: var(--border); border-radius: 4px; font-size: 12px; }
.row { display: flex; align-items: center; gap: 12px; margin: 12px 0; }
.label { min-width: 72px; color: var(--text-secondary); font-size: 13px; }
.mono { font-family: ui-monospace, monospace; font-size: 13px; }
.truncate { max-width: 240px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.flex-1 { flex: 1; min-width: 0; }
.flex-input { flex: 1; min-width: 0; max-width: 400px; }
.hint { margin: 8px 0 16px; font-size: 12px; color: var(--text-secondary); }
.actions { margin: 16px 0; display: flex; align-items: center; gap: 10px; }
.steps-section { margin-top: 24px; }
.steps-title { margin: 0 0 6px; font-weight: 600; font-size: 14px; }
.step-tip { margin: 0 0 10px; font-size: 12px; }
.steps-list { margin: 0; padding: 0; list-style: none; border: 1px solid var(--border); border-radius: var(--radius-md); overflow: hidden; }
.step-item { padding: 12px 14px; border-bottom: 1px solid var(--border); font-size: 13px; }
.step-item:last-child { border-bottom: none; }
.step-header { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 8px; }
.step-detail { margin-top: 8px; padding: 10px 12px; background: var(--page-bg); border-radius: var(--radius-sm); border: 1px solid var(--border); }
.detail-row { display: flex; gap: 10px; padding: 4px 0; font-size: 12px; }
.detail-label { min-width: 140px; color: var(--text-secondary); flex-shrink: 0; }
.detail-val { word-break: break-all; }
.step-json { margin-top: 8px; padding: 10px; background: var(--page-bg); border: 1px solid var(--border); border-radius: var(--radius-sm); overflow: auto; max-height: 320px; }
.step-json pre { margin: 0; font-size: 11px; white-space: pre-wrap; word-break: break-all; }
.toggle-json { margin-top: 6px; padding: 4px 10px; font-size: 12px; border: 1px solid var(--border); border-radius: var(--radius-sm); background: var(--page-bg); cursor: pointer; }
.toggle-json:hover { background: var(--hover-bg); }
.ts { font-size: 12px; color: var(--text-secondary); margin-left: auto; }
.win32-recorder-section { margin-top: 20px; padding: 14px; background: var(--page-bg); border: 1px solid var(--border); border-radius: var(--radius-md); }
.win32-recorder-section .tip-title { margin: 0 0 8px; font-weight: 600; font-size: 14px; }
.idx { width: 28px; color: var(--text-secondary); }
.act { width: 72px; font-weight: 600; color: var(--primary); }
.content-col { min-width: 80px; max-width: 240px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--el-text-color-regular); }
</style>
