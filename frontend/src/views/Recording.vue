<template>
  <div class="page recording-page">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">← 返回</button>
      <div class="title-row">
        <h1 class="page-title">脚本录制</h1>
        <span class="muted">真实页面操作会被记录并可复刻执行</span>
      </div>
    </div>

    <div class="card content-card">
      <div v-if="loading" class="loading-state muted">正在创建录制会话…</div>

      <div v-else>
        <div class="tips">
          <div class="tip-title-row">
            <span class="tip-title">使用方法（需安装录制扩展）</span>
            <el-button type="primary" link @click="downloadExt">下载扩展</el-button>
          </div>
          <ol>
            <li>安装并启用扩展（Chrome/Edge）。chrome://extensions/ 或 edge://extensions/ 打开扩展管理页。</li>
            <li>点击下方「打开并开始录制」，在目标系统页面正常操作（点击、输入、跳转）。</li>
            <li>扩展会把操作实时上报并转换为步骤，下面会实时显示。</li>
            <li>完成后点击「停止录制」→ 「生成测试用例」。</li>
          </ol>
          <div class="warn">注意：为保证可复刻执行，推荐被测系统提供稳定定位（如 <span class="mono">data-testid</span>）。</div>
        </div>

        <div class="row">
          <span class="label">会话 ID</span>
          <span class="mono">{{ sessionId }}</span>
          <el-button type="primary" link size="small" @click="copy(sessionId)">复制</el-button>
        </div>
        <div class="row row-url">
          <span class="label">开始录制 URL</span>
          <el-input
            v-model="startUrl"
            placeholder="输入要录制页面的地址，如 https://example.com/login"
            class="url-input"
            clearable
          />
        </div>

        <div class="actions">
          <el-button type="primary" size="default" @click="openStartUrl">打开并开始录制</el-button>
          <el-button @click="refresh">手动刷新</el-button>
          <el-button type="danger" :disabled="status !== 'recording'" @click="stop">停止录制</el-button>
          <el-button type="primary" :disabled="steps.length === 0" @click="convert">生成测试用例</el-button>
        </div>

        <div class="row">
          <span class="label">状态</span>
          <span :class="['badge', status]">{{ statusLabel(status) }}</span>
          <span class="muted">步骤数：{{ steps.length }}</span>
        </div>

        <div class="steps">
          <div class="steps-title">已录步骤（实时）</div>
          <div v-if="steps.length === 0" class="muted">暂无步骤，请在目标系统页面操作。</div>
          <ul v-else class="steps-list">
            <li v-for="(s, i) in steps" :key="i" class="step-item">
              <span class="idx">{{ i + 1 }}</span>
              <span class="act">{{ s.action }}</span>
              <span class="sel">{{ s.selector || '' }}</span>
              <span v-if="s.value" class="val">"{{ s.value }}"</span>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createRecordingSession, getRecordingSession, stopRecordingSession, convertRecordingToTestCase, downloadExtension } from '@/api/recording'
import { ElMessage, ElMessageBox } from 'element-plus'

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
  if (!startUrl.value) return
  window.open(startUrl.value, '_blank')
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
.page-head {
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.title-row {
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex-wrap: wrap;
}
.content-card {
  padding: 24px;
}
.loading-state {
  padding: 24px;
  font-size: 14px;
}
.row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 12px 0;
  flex-wrap: wrap;
}
.row-url { align-items: center; }
.row-url .url-input { flex: 1; min-width: 220px; }
.label {
  min-width: 88px;
  color: var(--text-secondary);
  font-size: 13px;
  font-weight: 500;
}
.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 13px;
  color: var(--text-primary);
}
.tips {
  margin: 16px 0 20px;
  padding: 16px 18px;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--page-bg);
}
.tip-title-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
  flex-wrap: wrap;
}
.tip-title {
  font-weight: 600;
  font-size: 14px;
  color: var(--text-primary);
}
.warn {
  margin-top: 10px;
  font-size: 12px;
  color: var(--text-secondary);
}
.actions {
  display: flex;
  gap: 12px;
  margin: 18px 0;
  flex-wrap: wrap;
}
.badge {
  padding: 4px 10px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}
.badge.recording { background: var(--warning-bg); color: var(--warning); }
.badge.stopped { background: var(--hover-bg); color: var(--text-secondary); }
.badge.converted { background: var(--success-bg); color: var(--success); }
.steps { margin-top: 16px; }
.steps-title {
  font-weight: 600;
  font-size: 14px;
  margin: 8px 0 12px;
  color: var(--text-primary);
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
  gap: 12px;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
  font-size: 13px;
}
.step-item:last-child { border-bottom: none; }
.idx { width: 28px; color: var(--text-secondary); font-variant-numeric: tabular-nums; }
.act { width: 96px; color: var(--primary); font-weight: 600; }
.sel { flex: 1; color: var(--text-secondary); word-break: break-all; }
.val { color: var(--text-primary); word-break: break-all; }
</style>

