<template>
  <div class="page execution-detail">
    <div class="page-header">
      <div class="header-left">
        <button type="button" class="back-btn" @click="goBack">
          <span class="back-icon">←</span>
          <span>返回</span>
        </button>
        <div class="header-title">
          <h1 class="page-title">执行详情</h1>
          <span v-if="record?.testcase_name" class="page-subtitle">{{ record.testcase_name }}</span>
        </div>
      </div>
      <div class="header-right">
        <span v-if="record" :class="['status-tag', 'status-' + (record.status || '')]">
          {{ statusLabel(record.status) }}
          <span v-if="isRunning" class="status-pulse">执行中</span>
        </span>
        <span v-if="record" :class="['mode-tag', record.execution_mode === 'ai' ? 'mode-ai' : 'mode-traditional']">
          {{ executionModeLabel(record.execution_mode) }}
        </span>
      </div>
    </div>
    <div class="card detail-card">
      <p v-if="record" class="meta">
        执行类型：{{ executionModeLabel(record.execution_mode || 'traditional') }} · 开始 {{ formatDateTime(record.start_time) }} — 结束 {{ formatDateTime(record.end_time) }}
        <span v-if="record.error_message" class="error">{{ record.error_message }}</span>
      </p>

      <section v-if="record" class="video-section">
        <h3 class="section-title">执行过程录屏回放</h3>
        <!-- 执行中：展示最新步骤截图作为“当前画面”，结束后展示完整录屏 -->
        <div v-if="isRunning" class="video-wrap video-placeholder">
          <div v-if="latestStepImage" class="live-preview">
            <img :src="latestStepImage" alt="当前画面" class="playback-video" />
            <span class="recording-badge">正在录制</span>
          </div>
          <div v-else class="video-placeholder-text">
            <span class="recording-dot"></span>
            正在录制，结束后可在此回放
          </div>
        </div>
        <div v-else-if="record.video_url" class="video-wrap">
          <video
            :src="videoSrc"
            controls
            class="playback-video"
            preload="metadata"
            poster="/video-poster.svg"
          >
            您的浏览器不支持视频播放
          </video>
        </div>
        <div v-else class="video-placeholder-text muted video-poster-fallback">
          <img src="/video-poster.svg" alt="执行回放" class="video-poster-img" />
          <span>本次执行未生成录屏</span>
        </div>
      </section>

      <div class="split">
        <section class="panel">
          <div class="panel-head">
            <h3 class="section-title">执行过程（便于编写步骤）</h3>
            <button
              v-if="processNewCount > 0"
              type="button"
              class="new-btn"
              @click="jumpProcessBottom"
            >
              {{ processNewCount }} 条新消息
            </button>
          </div>
          <div
            ref="processContainer"
            class="process-container"
            @scroll.passive="onProcessScroll"
          >
            <div
              v-for="step in processSteps"
              :key="step.seq"
              :class="['step-card', step.level === 'ERROR' ? 'error' : '']"
            >
              <div class="step-header">
                <span class="step-seq">步骤 {{ formatSeq(step.seq) }}</span>
                <span class="step-time" :title="step.timestamp">{{ formatDateTime(step.timestamp) }}</span>
                <span class="step-tool">{{ step.tool || '—' }}</span>
                <span v-if="step.level === 'ERROR'" class="step-level error">失败</span>
              </div>
              <p class="step-message">{{ step.message || '执行中…' }}</p>
              <div v-if="step.screenshotUrl" class="step-screenshot">
                <el-image
                  :src="step.screenshotUrl"
                  fit="contain"
                  :preview-src-list="allScreenshotUrls"
                  :initial-index="getScreenshotIndex(step.screenshotUrl)"
                  style="max-width: 100%; max-height: 320px; border-radius: 8px; border: 1px solid var(--border); cursor: pointer;"
                />
              </div>
            </div>
            <div v-if="isRunning && processSteps.length === 0" class="waiting">
              <span class="muted">等待第一步…</span>
            </div>
            <div v-else-if="!record?.screenshots?.length && !isRunning && (record?.status === 'passed' || record?.status === 'failed')" class="muted">
              无步骤截图
            </div>
          </div>
        </section>

        <section class="panel">
          <div class="panel-head">
            <h3 class="section-title">日志列表</h3>
            <button
              v-if="logNewCount > 0"
              type="button"
              class="new-btn"
              @click="jumpLogBottom"
            >
              {{ logNewCount }} 条新消息
            </button>
          </div>
          <div ref="logContainer" class="log-container" @scroll.passive="onLogScroll">
            <div v-if="logs.length === 0" class="muted">暂无日志</div>
            <div v-for="row in logs" :key="row.id || row.seq" class="log-row">
              <span class="log-seq">{{ formatSeq(row.seq) }}</span>
              <span class="log-time" :title="row.timestamp">{{ formatDateTime(row.timestamp) }}</span>
              <span :class="['log-level', (row.level || '').toLowerCase()]">{{ row.level }}</span>
              <span class="log-tool">{{ row.tool || '—' }}</span>
              <span class="log-msg">{{ row.message }}</span>
            </div>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getExecution, getExecutionLogs } from '@/api/executions'
import { formatDateTime } from '@/utils/format'
import { useWebSocket } from '@/utils/websocket'

const route = useRoute()
const router = useRouter()
const record = ref(null)
const logs = ref([])
const processContainer = ref(null)
const logContainer = ref(null)
let timer = null

// WebSocket service
const { connect, subscribeExecution, unsubscribeExecution, on } = useWebSocket()
let wsUnsubscribe = null
let wsStepUnsubscribe = null

// IM 式滚动：用户在底部才自动滚动；否则提示“新消息”
const processAutoScroll = ref(true)
const processNewCount = ref(0)
const logAutoScroll = ref(true)
const logNewCount = ref(0)
const prevLogLen = ref(0)

const isRunning = computed(() => {
  const s = record.value?.status
  return s === 'running' || s === 'pending'
})

// 视频地址：与截图同源，相对路径由当前页同源请求
const videoSrc = computed(() => record.value?.video_url || '')

// 执行中时展示最新一步的截图作为“当前画面”
const latestStepImage = computed(() => {
  const steps = processSteps.value || []
  for (let i = steps.length - 1; i >= 0; i--) {
    if (steps[i].screenshotUrl) return steps[i].screenshotUrl
  }
  return null
})

// 所有截图 URL 列表（用于预览切换）
const allScreenshotUrls = computed(() => {
  return processSteps.value
    .filter(step => step.screenshotUrl)
    .map(step => step.screenshotUrl)
})

// 获取截图在列表中的索引
function getScreenshotIndex(url) {
  const idx = allScreenshotUrls.value.indexOf(url)
  return idx >= 0 ? idx : 0
}

// 步骤序号展示：主步 1,2,3…；AI 子步 101,102… 显示为 1.1, 1.2
function formatSeq(seq) {
  if (seq == null) return '—'
  const n = Number(seq)
  if (n >= 100) return `${Math.floor(n / 100)}.${n % 100}`
  return String(n)
}

// 合并日志与截图，按步骤展示 UI 过程（方便编写步骤时对照）
const processSteps = computed(() => {
  const logList = logs.value || []
  const shots = (record.value?.screenshots || []).reduce((acc, it) => {
    acc[it.seq] = it.url
    return acc
  }, {})
  return logList.map((log) => ({
    seq: log.seq,
    level: log.level,
    message: log.message,
    tool: log.tool,
    timestamp: log.timestamp,
    screenshotUrl: shots[log.seq] || log.detail?.screenshot_url || null,
  }))
})

function goBack() {
  const pid = record.value?.project_id
  if (pid) router.push(`/projects/${pid}/executions`)
  else router.push('/executions')
}

async function load() {
  const id = route.params.executionId || route.params.id
  if (!id) return
  const res = await getExecution(id)
  record.value = res.data?.data ?? res.data
  const logRes = await getExecutionLogs(id, { page: 1, per_page: 200 })
  const data = logRes.data?.data ?? logRes.data
  logs.value = data?.items ?? []
  await nextTick()
  if (processAutoScroll.value) scrollProcessToBottom()
  if (logAutoScroll.value) scrollLogToBottom()
}

function scrollProcessToBottom() {
  const el = processContainer.value
  if (el) el.scrollTop = el.scrollHeight
}

function scrollLogToBottom() {
  const el = logContainer.value
  if (el) el.scrollTop = el.scrollHeight
}

function nearBottom(el) {
  if (!el) return true
  const threshold = 36
  return el.scrollHeight - (el.scrollTop + el.clientHeight) <= threshold
}

function onProcessScroll() {
  const el = processContainer.value
  processAutoScroll.value = nearBottom(el)
  if (processAutoScroll.value) processNewCount.value = 0
}

function onLogScroll() {
  const el = logContainer.value
  logAutoScroll.value = nearBottom(el)
  if (logAutoScroll.value) logNewCount.value = 0
}

function jumpProcessBottom() {
  processAutoScroll.value = true
  processNewCount.value = 0
  nextTick(() => scrollProcessToBottom())
}

function jumpLogBottom() {
  logAutoScroll.value = true
  logNewCount.value = 0
  nextTick(() => scrollLogToBottom())
}

function statusLabel(s) {
  const map = { passed: '通过', failed: '失败', running: '运行中', pending: '等待', cancelled: '已取消' }
  return map[s] || s
}

function executionModeLabel(mode) {
  return mode === 'ai' ? 'AI执行' : '传统执行'
}

onMounted(() => {
  load()
  
  // Connect WebSocket for real-time updates
  connect()
  
  const executionId = route.params.executionId || route.params.id
  if (executionId) {
    subscribeExecution(executionId)
    
    // Listen for execution updates
    wsUnsubscribe = on('execution_update', (data) => {
      if (data.execution_id === executionId) {
        // Reload execution record on status change
        load()
      }
    })
    
    // Listen for step updates
    wsStepUnsubscribe = on('step_update', (data) => {
      if (data.execution_id === executionId) {
        // Reload logs on step progress
        load()
      }
    })
  }
  
  // Fallback polling for running executions (in case WebSocket fails)
  const tick = () => {
    if (isRunning.value) {
      load()
    } else {
      if (timer) clearInterval(timer)
      timer = null
    }
  }
  timer = setInterval(tick, 3000) // Reduced polling frequency since WebSocket handles real-time
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
  
  // Unsubscribe from WebSocket
  const executionId = route.params.executionId || route.params.id
  if (executionId) {
    unsubscribeExecution(executionId)
  }
  if (wsUnsubscribe) wsUnsubscribe()
  if (wsStepUnsubscribe) wsStepUnsubscribe()
})

watch(logs, (n) => {
  const newLen = (n || []).length
  const delta = Math.max(0, newLen - prevLogLen.value)
  prevLogLen.value = newLen
  if (delta === 0) return
  // 仅在执行中持续增量提示
  if (processAutoScroll.value) {
    nextTick(() => scrollProcessToBottom())
  } else {
    processNewCount.value += delta
  }
  if (logAutoScroll.value) {
    nextTick(() => scrollLogToBottom())
  } else {
    logNewCount.value += delta
  }
}, { deep: true })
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

.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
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

.status-tag.status-passed {
  background: var(--success-bg);
  color: var(--success);
}

.status-tag.status-failed {
  background: var(--danger-bg);
  color: var(--danger);
}

.status-tag.status-running {
  background: var(--warning-bg);
  color: var(--warning);
}

.status-tag.status-pending,
.status-tag.status-cancelled {
  background: var(--hover-bg);
  color: var(--text-secondary);
}

.status-pulse {
  animation: pulse 1.2s ease-in-out infinite;
}

@keyframes pulse {
  50% { opacity: 0.7; }
}

/* 执行模式标签 */
.mode-tag {
  display: inline-flex;
  align-items: center;
  padding: 6px 14px;
  font-size: 13px;
  font-weight: 500;
  border-radius: var(--radius-md);
}

.mode-traditional {
  background: var(--hover-bg);
  color: var(--text-secondary);
}

.mode-ai {
  background: #f5f3ff;
  color: #6d28d9;
}

.detail-card {
  padding: 28px;
}
.meta {
  margin: 0 0 24px;
  font-size: 13px;
  color: var(--text-secondary);
}
.meta .error {
  color: var(--danger);
  margin-left: 8px;
}
.video-section {
  margin-bottom: 28px;
}
.video-section .section-title {
  margin-bottom: 12px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}
.video-wrap {
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  overflow: hidden;
  background: #000;
  max-width: 960px;
  box-shadow: var(--shadow-sm);
}
.video-wrap.video-placeholder {
  min-height: 280px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.live-preview {
  position: relative;
  width: 100%;
  max-height: 540px;
}
.live-preview .playback-video {
  width: 100%;
  display: block;
  max-height: 540px;
  object-fit: contain;
}
.recording-badge {
  position: absolute;
  top: 12px;
  left: 12px;
  padding: 4px 10px;
  font-size: 12px;
  color: #fff;
  background: rgba(220, 38, 38, 0.9);
  border-radius: 4px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.recording-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #ef4444;
  animation: recording-blink 1s ease-in-out infinite;
}
.video-placeholder-text {
  padding: 48px 24px;
  color: var(--text-secondary);
  font-size: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.video-placeholder-text.muted {
  color: var(--text-secondary);
}
.video-poster-fallback {
  flex-direction: column;
  padding: 0;
  min-height: 200px;
}
.video-poster-fallback .video-poster-img {
  width: 100%;
  max-height: 360px;
  object-fit: contain;
  background: var(--page-bg, #f8fafc);
}
.video-poster-fallback span {
  padding: 16px;
}
@keyframes recording-blink {
  50% { opacity: 0.5; }
}
.playback-video {
  width: 100%;
  display: block;
  max-height: 540px;
}
.section-title {
  margin: 0;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.split {
  display: flex;
  gap: 16px;
  align-items: stretch;
}
.panel {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.panel:first-child { flex: 1.2; }
.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 10px;
}
.new-btn {
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 500;
  color: var(--primary);
  background: var(--primary-bg);
  border: 1px solid var(--primary-border);
  border-radius: 999px;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.15s ease;
}
.new-btn:hover { background: var(--hover-bg); }

.process-container {
  height: 560px;
  overflow-y: auto;
  padding: 12px 0;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--page-bg);
}
.step-card {
  margin: 0 12px 16px;
  padding: 14px;
  background: var(--card-bg);
  border-radius: var(--radius-md);
  border: 1px solid var(--border);
}
.step-card.error {
  border-color: var(--danger);
  background: var(--danger-bg);
}
.step-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  font-size: 12px;
}
.step-seq {
  font-weight: 600;
  color: var(--text-primary);
}
.step-time {
  color: var(--text-secondary);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  margin-left: 8px;
}
.step-tool {
  color: var(--text-secondary);
}
.step-level.error { color: var(--danger); }
.step-message {
  margin: 0 0 8px;
  font-size: 13px;
  color: var(--text-primary);
  line-height: 1.4;
}
.step-screenshot {
  margin-top: 8px;
}
.waiting, .muted {
  padding: 24px;
  text-align: center;
  color: var(--text-secondary);
  font-size: 13px;
}

.log-container {
  height: 560px;
  overflow-y: auto;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--card-bg);
}
.log-row {
  display: grid;
  grid-template-columns: 52px 160px 60px 90px 1fr;
  gap: 10px;
  padding: 8px 10px;
  border-bottom: 1px solid var(--border);
  font-size: 12px;
  align-items: baseline;
}
.log-row:last-child { border-bottom: none; }
.log-seq { color: var(--text-secondary); }
.log-time { color: var(--text-secondary); font-variant-numeric: tabular-nums; }
.log-level { font-weight: 600; color: var(--text-secondary); }
.log-level.error { color: var(--danger); }
.log-level.warn { color: var(--warning); }
.log-level.info { color: var(--text-secondary); }
.log-tool { color: var(--text-secondary); }
.log-msg { color: var(--text-primary); word-break: break-word; }

@media (max-width: 980px) {
  .split { flex-direction: column; }
  .process-container, .log-container { height: auto; max-height: 520px; }
}
</style>
