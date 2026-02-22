<template>
  <div class="page execution-detail">
    <div class="page-header">
      <div class="header-left">
        <button type="button" class="back-btn" @click="goBack">
          <span class="back-icon">←</span>
          <span>返回</span>
        </button>
        <div class="header-title">
          <h1 class="page-title">Qt 执行详情</h1>
          <span v-if="record?.testcase_name" class="page-subtitle">{{ record.testcase_name }}</span>
        </div>
      </div>
      <div class="header-right">
        <span v-if="record" :class="['status-tag', 'status-' + (record.status || '')]">
          {{ statusLabel(record.status) }}
          <span v-if="isRunning" class="status-pulse">执行中</span>
        </span>
        <span v-if="record?.execution_mode === 'ai'" class="mode-tag mode-ai">AI执行</span>
      </div>
    </div>
    <div class="card detail-card">
      <p v-if="record" class="meta">
        开始 {{ formatDateTime(record.start_time) }} — 结束 {{ formatDateTime(record.end_time) }}
        <span v-if="record.runner_id" class="muted"> · Runner: {{ record.runner_id }}</span>
        <span v-if="record.error_message" class="error">{{ record.error_message }}</span>
      </p>

      <section v-if="record" class="video-section">
        <h3 class="section-title">执行过程回放</h3>
        <!-- 执行中：展示最新步骤截图作为"当前画面" -->
        <div v-if="isRunning" class="video-wrap video-placeholder">
          <div v-if="latestStepImage" class="live-preview">
            <img :src="latestStepImage" alt="当前画面" class="playback-video" />
            <span class="recording-badge">正在执行</span>
          </div>
          <div v-else class="video-placeholder-text">
            <span class="recording-dot"></span>
            正在执行，结束后可在此回放
          </div>
        </div>
        <!-- 结束后：优先展示录像 -->
        <div v-else-if="record.video_url" class="video-wrap">
          <video
            :src="record.video_url"
            controls
            class="playback-video"
            preload="metadata"
            poster="/video-poster.svg"
          >
            您的浏览器不支持视频播放
          </video>
        </div>
        <!-- 无录像：展示截图轮播 -->
        <div v-else-if="sortedScreenshots.length" class="video-wrap">
          <div class="replay-container">
            <img
              :src="screenshotUrl(sortedScreenshots[replayIndex])"
              :alt="'步骤 ' + (sortedScreenshots[replayIndex]?.seq)"
              class="playback-video"
            />
            <div class="replay-controls">
              <button type="button" class="replay-btn" @click="replayPlaying = !replayPlaying">
                {{ replayPlaying ? '暂停' : '播放' }}
              </button>
              <button type="button" class="replay-btn" @click="replayPrev">上一步</button>
              <button type="button" class="replay-btn" @click="replayNext">下一步</button>
              <span class="replay-step">步骤 {{ sortedScreenshots[replayIndex]?.seq || 0 }} / {{ sortedScreenshots.length }}</span>
            </div>
          </div>
        </div>
        <div v-else class="video-placeholder-text muted video-poster-fallback">
          <span>本次执行未生成截图</span>
        </div>
      </section>

      <div class="split">
        <section class="panel">
          <div class="panel-head">
            <h3 class="section-title">执行过程</h3>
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
                <span class="step-seq">步骤 {{ step.seq }}</span>
                <span class="step-time">{{ formatDateTime(step.timestamp) }}</span>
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
            <div v-else-if="!record?.screenshots?.length && !isRunning" class="muted">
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
              <span class="log-seq">{{ row.seq }}</span>
              <span class="log-time">{{ formatDateTime(row.timestamp) }}</span>
              <span :class="['log-level', (row.level || '').toLowerCase()]">{{ row.level }}</span>
              <span class="log-msg">{{ row.message }}</span>
            </div>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getQtExecution, getQtExecutionLogs } from '@/api/qt'
import { formatDateTime } from '@/utils/format'
import { useWebSocket } from '@/utils/websocket'

const route = useRoute()
const router = useRouter()
const record = ref(null)
const logs = ref([])
const processContainer = ref(null)
const logContainer = ref(null)
const replayIndex = ref(0)
const replayPlaying = ref(false)
let pollTimer = null
let replayTimer = null

// WebSocket
const { connect, subscribeExecution, unsubscribeExecution, on } = useWebSocket()
let wsUnsubscribe = null
let wsStepUnsubscribe = null

// IM式滚动
const processAutoScroll = ref(true)
const processNewCount = ref(0)
const logAutoScroll = ref(true)
const logNewCount = ref(0)
const prevLogLen = ref(0)

const isRunning = computed(() => {
  const s = record.value?.status
  return s === 'running' || s === 'pending'
})

const sortedScreenshots = computed(() => {
  const list = record.value?.screenshots || []
  return [...list].sort((a, b) => (a.seq ?? 0) - (b.seq ?? 0))
})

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

// 合并日志与截图，按步骤展示
const processSteps = computed(() => {
  const logList = logs.value || []
  const shots = (record.value?.screenshots || []).reduce((acc, it) => {
    acc[it.seq] = screenshotUrl(it)
    return acc
  }, {})
  return logList.map((log) => ({
    seq: log.seq,
    level: log.level,
    message: log.message,
    timestamp: log.timestamp,
    screenshotUrl: shots[log.seq] || null,
  }))
})

function screenshotUrl(s) {
  if (!s?.file_path) return ''
  if (s.file_path.startsWith('http')) return s.file_path
  return `/static/qt_executions/${s.file_path}`
}

function replayPrev() {
  const list = sortedScreenshots.value
  if (!list.length) return
  replayIndex.value = (replayIndex.value - 1 + list.length) % list.length
}

function replayNext() {
  const list = sortedScreenshots.value
  if (!list.length) return
  replayIndex.value = (replayIndex.value + 1) % list.length
}

watch(replayPlaying, (playing) => {
  if (replayTimer) {
    clearInterval(replayTimer)
    replayTimer = null
  }
  if (!playing || !sortedScreenshots.value.length) return
  replayTimer = setInterval(() => {
    replayNext()
  }, 2500)
})

watch(sortedScreenshots, (list) => {
  if (replayIndex.value >= list.length) replayIndex.value = Math.max(0, list.length - 1)
}, { immediate: true })

async function fetchDetail() {
  const id = route.params.executionId
  if (!id) return
  try {
    const res = await getQtExecution(id)
    record.value = res.data?.data ?? res.data
    const logRes = await getQtExecutionLogs(id)
    const data = logRes.data?.data ?? logRes.data
    logs.value = data?.items ?? []
    await nextTick()
    if (processAutoScroll.value) scrollProcessToBottom()
    if (logAutoScroll.value) scrollLogToBottom()
    if (record.value?.status === 'pending' || record.value?.status === 'running') {
      if (!pollTimer) pollTimer = setInterval(fetchDetail, 2000)
    } else if (pollTimer) {
      clearInterval(pollTimer)
      pollTimer = null
    }
  } catch (_) {
    record.value = null
  }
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

function goBack() {
  router.back()
}

function statusLabel(s) {
  const map = { passed: '通过', failed: '失败', running: '运行中', pending: '等待', cancelled: '已取消' }
  return map[s] || s
}

onMounted(() => {
  fetchDetail()
  
  // Connect WebSocket for real-time updates
  connect()
  
  const executionId = route.params.executionId || route.params.id
  if (executionId) {
    subscribeExecution(executionId)
    
    // Listen for execution updates
    wsUnsubscribe = on('execution_update', (data) => {
      if (data.execution_id === executionId) {
        fetchDetail()
      }
    })
    
    // Listen for step updates
    wsStepUnsubscribe = on('step_update', (data) => {
      if (data.execution_id === executionId) {
        // Reload logs on step progress
        fetchDetail()
      }
    })
  }
})

onUnmounted(() => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
  if (replayTimer) {
    clearInterval(replayTimer)
    replayTimer = null
  }
  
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
  width: 100%;
  max-width: 960px;
  box-shadow: var(--shadow-sm);
  /* 使用 16:9 宽高比 */
  aspect-ratio: 16 / 9;
}
.video-wrap video.playback-video {
  width: 100%;
  height: 100%;
  display: block;
  object-fit: contain;
  background: #000;
}
.video-wrap.video-placeholder {
  aspect-ratio: auto;
  min-height: 280px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--page-bg);
}
.live-preview {
  position: relative;
  width: 100%;
}
.live-preview .playback-video {
  width: 100%;
  height: auto;
  display: block;
  max-height: 540px;
  object-fit: contain;
}
.replay-container .playback-video {
  width: 100%;
  height: auto;
  display: block;
  max-height: 540px;
  object-fit: contain;
}
.recording-badge {
  position: absolute;
  top: 12px;
  right: 12px;
  background: var(--danger);
  color: #fff;
  font-size: 12px;
  font-weight: 500;
  padding: 4px 10px;
  border-radius: 4px;
}
.video-placeholder-text {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-secondary);
  font-size: 14px;
}
.video-poster-fallback {
  padding: 64px 24px;
  justify-content: center;
}
.recording-dot {
  width: 8px;
  height: 8px;
  background: var(--danger);
  border-radius: 50%;
  animation: blink 1s ease-in-out infinite;
}
@keyframes blink { 50% { opacity: 0.4; } }
.replay-container {
  background: #000;
}
.replay-controls {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: var(--page-bg);
  border-top: 1px solid var(--border);
}
.replay-btn {
  padding: 6px 14px;
  font-size: 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: #fff;
  cursor: pointer;
}
.replay-btn:hover {
  background: var(--hover-bg);
}
.replay-step {
  font-size: 12px;
  color: var(--text-secondary);
  margin-left: auto;
}

.split {
  display: flex;
  gap: 20px;
  margin-top: 24px;
}
.panel {
  flex: 1;
  min-width: 0;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: #fff;
  display: flex;
  flex-direction: column;
}
.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-bottom: 1px solid var(--border);
}
.panel-head .section-title {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
}
.new-btn {
  padding: 4px 10px;
  font-size: 12px;
  color: var(--primary);
  background: var(--primary-bg);
  border: none;
  border-radius: 4px;
  cursor: pointer;
}
.new-btn:hover {
  background: var(--primary-bg);
}
.process-container,
.log-container {
  flex: 1;
  min-height: 320px;
  max-height: 520px;
  overflow-y: auto;
  padding: 12px;
}
.step-card {
  padding: 12px 0;
  border-bottom: 1px solid var(--border);
}
.step-card:last-child {
  border-bottom: none;
}
.step-card.error {
  background: var(--danger-bg);
  margin: 0 -12px;
  padding-left: 12px;
  padding-right: 12px;
}
.step-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 6px;
}
.step-seq {
  font-size: 12px;
  font-weight: 600;
  color: var(--primary);
  background: var(--primary-bg);
  padding: 2px 8px;
  border-radius: 4px;
}
.step-time {
  font-size: 11px;
  color: var(--text-secondary);
}
.step-level.error {
  font-size: 11px;
  font-weight: 500;
  color: var(--danger);
  background: var(--danger-bg);
  padding: 2px 8px;
  border-radius: 4px;
}
.step-message {
  margin: 0;
  font-size: 13px;
  color: var(--text-primary);
  word-break: break-word;
}
.step-screenshot {
  margin-top: 10px;
}
.waiting {
  padding: 24px;
  text-align: center;
}
.log-row {
  display: flex;
  gap: 12px;
  padding: 6px 0;
  font-size: 12px;
  border-bottom: 1px solid var(--border);
}
.log-row:last-child {
  border-bottom: none;
}
.log-seq {
  width: 40px;
  color: var(--text-secondary);
}
.log-time {
  width: 150px;
  color: var(--text-secondary);
}
.log-level {
  width: 50px;
  font-weight: 600;
}
.log-level.info { color: var(--primary); }
.log-level.debug { color: var(--text-secondary); }
.log-level.warn, .log-level.warning { color: var(--warning); }
.log-level.error { color: var(--danger); }
.log-msg {
  flex: 1;
  word-break: break-word;
}
.muted {
  color: var(--text-secondary);
  font-size: 13px;
}

@media (max-width: 900px) {
  .split {
    flex-direction: column;
  }
  .panel {
    min-height: 280px;
  }
}
</style>
