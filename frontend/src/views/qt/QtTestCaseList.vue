<template>
  <div class="page qt-testcase-list">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">← 返回</button>
      <h1 class="page-title">{{ projectName ? projectName + ' · 用例' : 'Qt 用例' }}</h1>
      <div class="head-actions">
        <template v-if="list.length">
          <el-button type="primary" :loading="batchRunning" :disabled="batchRunning" @click="openBatchConfigDialog">
            执行全部用例
          </el-button>
        </template>
        <router-link :to="batchRunsLink" class="btn-ghost">全部执行记录</router-link>
        <router-link :to="`/qt/projects/${projectId}/recording`" class="btn-ghost">录制</router-link>
      </div>
    </div>

    <div class="card table-card">
      <el-table :data="list" class="data-table" stripe>
        <el-table-column prop="name" label="用例名称" min-width="180" />
        <el-table-column prop="steps_count" label="步骤数" width="88" align="center" />
        <el-table-column label="操作" width="360" align="right">
          <template #default="{ row }">
            <div class="action-btns">
              <router-link :to="executionHistoryLink(row)" class="link link-muted">执行历史</router-link>
              <router-link :to="editLink(row)" class="link">编辑</router-link>
              <el-button type="primary" link size="small" @click="runCase(row)">执行</el-button>
              <el-button link size="small" @click="runCaseAI(row)">AI 执行</el-button>
              <el-button type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 批量执行抽屉 -->
    <el-drawer
      v-model="batchDrawerVisible"
      title="批量执行"
      direction="rtl"
      size="75%"
      :close-on-press-escape="!batchRunning"
      destroy-on-close
    >
      <div class="batch-drawer">
        <div class="batch-progress">
          <span class="batch-progress-text">
            进度：{{ batchCurrentIndex }}/{{ batchTotal }}
            <template v-if="batchCurrentName"> · 当前：{{ batchCurrentName }}</template>
          </span>
          <span :class="['batch-status', batchRunning ? 'running' : 'done']">
            {{ batchRunning ? '执行中' : '已结束' }}
          </span>
        </div>
        <div class="batch-strategy-tip">
          策略：{{ batchStrategy === 'stop' ? '错误终止' : '跳过错误' }}
        </div>
        <div class="batch-live-section">
          <h4 class="batch-subtitle">当前用例执行过程</h4>
          <div class="split">
            <section class="panel">
              <div class="panel-head">
                <h3 class="section-title">执行过程</h3>
              </div>
              <div ref="batchProcessRef" class="process-container">
                <div
                  v-for="step in batchProcessSteps"
                  :key="step.seq"
                  :class="['step-card', step.level === 'ERROR' ? 'error' : '']"
                >
                  <div class="step-header">
                    <span class="step-seq">步骤 {{ step.seq }}</span>
                    <span class="step-tool">{{ step.tool || '—' }}</span>
                    <span v-if="step.level === 'ERROR'" class="step-level error">失败</span>
                  </div>
                  <p class="step-message">{{ step.message || '执行中…' }}</p>
                  <div v-if="step.screenshotUrl" class="step-screenshot">
                    <el-image
                      :src="step.screenshotUrl"
                      fit="contain"
                      :preview-src-list="[step.screenshotUrl]"
                      style="max-width: 100%; max-height: 200px; border-radius: 6px; cursor: pointer;"
                    />
                  </div>
                </div>
                <div v-if="batchRunning && batchProcessSteps.length === 0" class="waiting muted">等待第一步…</div>
                <div v-else-if="!batchCurrentRecord && !batchRunning" class="muted">暂无执行数据</div>
              </div>
            </section>
            <section class="panel">
              <div class="panel-head">
                <h3 class="section-title">日志</h3>
              </div>
              <div ref="batchLogRef" class="log-container">
                <div v-if="batchLogs.length === 0" class="muted">暂无日志</div>
                <div v-for="row in batchLogs" :key="row.seq" class="log-row">
                  <span class="log-seq">{{ row.seq }}</span>
                  <span :class="['log-level', (row.level || '').toLowerCase()]">{{ row.level }}</span>
                  <span class="log-tool">{{ row.tool || '—' }}</span>
                  <span class="log-msg">{{ row.message }}</span>
                </div>
              </div>
            </section>
          </div>
        </div>
        <div class="batch-result-list">
          <div class="batch-result-head">
            <h4 class="batch-subtitle">已执行用例</h4>
            <el-button
              v-if="batchResults.length && !batchRunning"
              type="success"
              size="small"
              plain
              @click="exportBatchReport"
            >
              导出报告
            </el-button>
          </div>
          <ul v-if="batchResults.length" class="result-ul">
            <li v-for="(r, i) in batchResults" :key="i" :class="['result-li', r.status]">
              <span class="result-name">{{ r.name }}</span>
              <span class="result-status">{{ statusLabel(r.status) }}</span>
              <router-link v-if="r.executionId" :to="`/qt/executions/${r.executionId}`" class="result-link">详情</router-link>
            </li>
          </ul>
          <p v-else class="muted">暂无</p>
        </div>
      </div>
    </el-drawer>

    <!-- 批量执行配置对话框 -->
    <el-dialog
      v-model="batchConfigVisible"
      title="全部执行配置"
      width="400px"
      :close-on-click-modal="!batchRunning"
    >
      <div class="batch-config-form">
        <div class="config-row">
          <span class="config-label">执行类型</span>
          <el-radio-group v-model="batchExecutionMode">
            <el-radio value="traditional">传统执行</el-radio>
            <el-radio value="ai">AI执行</el-radio>
          </el-radio-group>
        </div>
        <div class="config-row">
          <span class="config-label">执行策略</span>
          <el-radio-group v-model="batchStrategy">
            <el-radio value="stop">错误终止</el-radio>
            <el-radio value="skip">跳过错误</el-radio>
          </el-radio-group>
        </div>
      </div>
      <template #footer>
        <el-button @click="batchConfigVisible = false">取消</el-button>
        <el-button type="primary" :loading="batchRunning" @click="confirmBatchAndRun">
          开始执行
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="newDialogVisible" title="新建用例" width="420" align-center class="form-dialog">
      <el-form :model="newForm" label-width="100px">
        <el-form-item label="用例名称">
          <el-input v-model="newForm.name" placeholder="名称" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="newDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="createCase">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getQtTestCases, createQtTestCase, deleteQtTestCase, executeQtTestCase, executeQtTestCaseAI, ensureQtRunner, getQtExecution, getQtExecutionLogs, createQtBatchRun, updateQtBatchRun } from '@/api/qt'
import { getQtProject } from '@/api/qt'
import { buildQtReportHtml, downloadReport } from '@/utils/executionReport'
import { ElMessage, ElMessageBox } from 'element-plus'

const route = useRoute()
const router = useRouter()
const projectId = computed(() => route.params.projectId || '')
const projectName = ref('')
const list = ref([])
const newDialogVisible = ref(false)
const newForm = ref({ name: '' })

// 批量执行状态
const batchStrategy = ref('stop')
const batchExecutionMode = ref('traditional')
const batchConfigVisible = ref(false)
const batchDrawerVisible = ref(false)
const currentBatchRunId = ref(null)
const batchRunning = ref(false)
const batchCurrentIndex = ref(0)
const batchTotal = ref(0)
const batchCurrentName = ref('')
const batchCurrentRecord = ref(null)
const batchLogs = ref([])
const batchResults = ref([])
const batchProcessRef = ref(null)
const batchLogRef = ref(null)
let batchPollTimer = null

const batchRunsLink = computed(() => `/qt/projects/${projectId.value}/batch-runs`)

const batchProcessSteps = computed(() => {
  const logList = batchLogs.value || []
  const shots = (batchCurrentRecord.value?.screenshots || []).reduce((acc, it) => {
    acc[it.seq] = it.file_path
    return acc
  }, {})
  return logList.map((log) => ({
    seq: log.seq,
    level: log.level,
    message: log.message,
    tool: log.tool,
    screenshotUrl: shots[log.seq] || null,
  }))
})

function statusLabel(s) {
  const map = { passed: '通过', failed: '失败', running: '运行中', pending: '等待', cancelled: '已取消' }
  return map[s] || s
}

onMounted(async () => {
  if (projectId.value) {
    try {
      const r = await getQtProject(projectId.value)
      projectName.value = (r.data?.data ?? r.data)?.name ?? ''
    } catch (_) {}
  }
  const res = await getQtTestCases({ qt_project_id: projectId.value })
  list.value = res.data?.data ?? res.data ?? []
})

function goBack() {
  router.back()
}

function editLink(row) {
  return { path: `/qt/projects/${projectId.value}/testcases/${row.id}/edit` }
}

function executionHistoryLink(row) {
  return { path: '/qt/executions', query: { qt_testcase_id: row.id, testcase_name: row.name } }
}

function showNewDialog() {
  newForm.value = { name: '' }
  newDialogVisible.value = true
}

async function createCase() {
  if (!newForm.value.name?.trim()) {
    ElMessage.warning('请填写用例名称')
    return
  }
  await createQtTestCase({ qt_project_id: projectId.value, name: newForm.value.name.trim() })
  newDialogVisible.value = false
  ElMessage.success('已创建')
  const res = await getQtTestCases({ qt_project_id: projectId.value })
  list.value = res.data?.data ?? res.data ?? []
}

async function runCase(row) {
  try {
    const res = await executeQtTestCase(row.id)
    const data = res.data?.data ?? res.data
    const eid = data?.execution_id
    if (eid) {
      try {
        await ensureQtRunner()
      } catch (_) {}
      ElMessage.success('已提交执行，Runner 将拉取任务')
      router.push(`/qt/executions/${eid}`)
    }
  } catch (e) {
    ElMessage.error(e?.response?.data?.message || e?.message || '执行失败')
  }
}

async function runCaseAI(row) {
  try {
    const res = await executeQtTestCaseAI(row.id)
    const data = res.data?.data ?? res.data
    const eid = data?.execution_id
    if (eid) {
      try {
        await ensureQtRunner()
      } catch (_) {}
      ElMessage.success('已提交 AI 执行，每步将根据 AI 断言评估后决定是否继续')
      router.push(`/qt/executions/${eid}`)
    }
  } catch (e) {
    ElMessage.error(e?.response?.data?.message || e?.message || 'AI 执行失败')
  }
}

async function handleDelete(row) {
  try {
    // 先获取关联数据统计
    const res = await deleteQtTestCase(row.id)
    const data = res.data?.data ?? res.data
    
    if (data.require_confirm) {
      // 需要确认
      await ElMessageBox.confirm(
        data.message,
        '确认删除',
        { confirmButtonText: '确认删除', cancelButtonText: '取消', type: 'warning' }
      )
      // 用户确认后，执行真正删除
      await deleteQtTestCase(row.id, true)
      ElMessage.success('已删除')
    } else if (data.deleted) {
      ElMessage.success('已删除')
    }
    // 刷新列表
    const listRes = await getQtTestCases({ qt_project_id: projectId.value })
    list.value = listRes.data?.data ?? listRes.data ?? []
  } catch (e) {
    if (e !== 'cancel' && e !== 'close') {
      ElMessage.error(e?.response?.data?.message || e?.message || '删除失败')
    }
  }
}

// 批量执行
function openBatchConfigDialog() {
  if (!list.value.length || batchRunning.value) return
  batchConfigVisible.value = true
}

async function pollExecution(executionId) {
  const res = await getQtExecution(executionId)
  const rec = res.data?.data ?? res.data
  batchCurrentRecord.value = rec
  const logRes = await getQtExecutionLogs(executionId)
  const logData = logRes.data?.data ?? logRes.data
  batchLogs.value = logData?.items ?? []
  await nextTick()
  if (batchProcessRef.value) batchProcessRef.value.scrollTop = batchProcessRef.value.scrollHeight
  if (batchLogRef.value) batchLogRef.value.scrollTop = batchLogRef.value.scrollHeight
  return rec?.status
}

function pollUntilFinished(executionId, maxWaitMs = 600000) {
  const step = 2000
  const start = Date.now()
  return new Promise((resolve, reject) => {
    const tick = async () => {
      if (Date.now() - start > maxWaitMs) {
        resolve('timeout')
        return
      }
      try {
        const status = await pollExecution(executionId)
        if (status === 'passed' || status === 'failed' || status === 'cancelled') {
          resolve(status)
          return
        }
        batchPollTimer = setTimeout(tick, step)
      } catch (e) {
        reject(e)
      }
    }
    tick()
  })
}

async function confirmBatchAndRun() {
  const cases = list.value || []
  if (!cases.length || batchRunning.value) return
  
  batchConfigVisible.value = false
  batchDrawerVisible.value = true
  batchRunning.value = true
  batchResults.value = []
  batchTotal.value = cases.length
  batchCurrentIndex.value = 0
  batchCurrentName.value = ''
  batchCurrentRecord.value = null
  batchLogs.value = []
  currentBatchRunId.value = null

  const stopOnError = batchStrategy.value === 'stop'
  const isAIMode = batchExecutionMode.value === 'ai'

  try {
    // 创建批量执行记录
    const createRes = await createQtBatchRun({
      qt_project_id: projectId.value,
      project_name: projectName.value,
      strategy: batchStrategy.value,
      execution_mode: batchExecutionMode.value,
    })
    const batchData = createRes.data?.data ?? createRes.data
    currentBatchRunId.value = batchData?.id || null

    // 确保Runner运行
    try { await ensureQtRunner() } catch (_) {}

    for (let i = 0; i < cases.length; i++) {
      batchCurrentIndex.value = i + 1
      const tc = cases[i]
      batchCurrentName.value = tc.name || `用例 ${i + 1}`
      batchCurrentRecord.value = null
      batchLogs.value = []
      let executionId = null
      let status = 'failed'
      
      try {
        // 根据执行类型选择不同的API
        const res = isAIMode 
          ? await executeQtTestCaseAI(tc.id)
          : await executeQtTestCase(tc.id)
        executionId = res.data?.data?.execution_id ?? res.data?.execution_id
        
        if (!executionId) {
          batchResults.value.push({ name: tc.name, testcase_id: tc.id, status: 'failed', executionId: null })
          if (stopOnError) break
          continue
        }
        
        status = await pollUntilFinished(executionId)
        batchResults.value.push({
          name: tc.name,
          testcase_id: tc.id,
          status,
          executionId,
        })
        
        if (status === 'failed' && stopOnError) {
          ElMessage.warning(`用例「${tc.name}」执行失败，已终止后续执行`)
          break
        }
      } catch (e) {
        batchResults.value.push({ name: tc.name, testcase_id: tc.id, status: 'failed', executionId: null, error_message: e?.message })
        if (stopOnError) {
          ElMessage.warning('执行异常，已终止')
          break
        }
      }
    }

    // 更新批量执行记录
    if (currentBatchRunId.value) {
      await updateQtBatchRun(currentBatchRunId.value, {
        status: 'completed',
        end_time: new Date().toISOString(),
        total_count: batchResults.value.length,
        passed_count: batchResults.value.filter(r => r.status === 'passed').length,
        failed_count: batchResults.value.filter(r => r.status === 'failed').length,
        items: batchResults.value.map(r => ({
          testcase_id: r.testcase_id,
          testcase_name: r.name,
          execution_id: r.executionId,
          status: r.status,
          error_message: r.error_message,
        })),
      })
    }

    const passed = batchResults.value.filter(r => r.status === 'passed').length
    const failed = batchResults.value.filter(r => r.status === 'failed').length
    ElMessage.success(`批量执行结束：通过 ${passed}，失败 ${failed}`)
  } finally {
    batchRunning.value = false
    batchCurrentName.value = ''
    currentBatchRunId.value = null
    if (batchPollTimer) {
      clearTimeout(batchPollTimer)
      batchPollTimer = null
    }
  }
}

function exportBatchReport() {
  const items = batchResults.value.map(r => ({
    testcase_name: r.name,
    status: r.status,
    execution_id: r.executionId,
    start_time: r.start_time,
    end_time: r.end_time,
    error_message: r.error_message,
  }))
  
  const html = buildQtReportHtml({
    title: 'Qt批量执行报告',
    projectName: projectName.value,
    executionMode: batchExecutionMode.value,
    items,
  })
  
  const filename = `Qt批量执行报告_${projectName.value}_${new Date().toISOString().slice(0, 10)}.html`
  downloadReport(html, filename)
  ElMessage.success('报告已下载')
}
</script>

<style scoped>
.page-head { align-items: center; gap: 12px; flex-wrap: wrap; }
.head-actions { display: flex; align-items: center; gap: 10px; }
.table-card { padding: 0; }
.data-table :deep(.el-table__header th) { font-size: 12px; font-weight: 600; color: var(--text-secondary); }
.data-table :deep(.el-table__body td) { font-size: 13px; }
.action-btns { display: flex; align-items: center; justify-content: flex-end; gap: 16px; }
.action-btns .link { color: var(--el-color-primary); text-decoration: none; }
.link-muted { color: var(--text-secondary); }
.link-muted:hover { color: var(--el-color-primary); }

/* 批量执行样式 */
.batch-config-form .config-row { margin-bottom: 16px; }
.batch-config-form .config-label { display: block; font-size: 13px; font-weight: 500; margin-bottom: 8px; }

.batch-drawer { display: flex; flex-direction: column; gap: 16px; }
.batch-progress { display: flex; align-items: center; justify-content: space-between; padding: 12px 16px; background: var(--el-fill-color-light); border-radius: 6px; }
.batch-progress-text { font-size: 13px; }
.batch-status.running { color: var(--el-color-primary); font-weight: 600; }
.batch-status.done { color: var(--el-text-color-secondary); }
.batch-strategy-tip { font-size: 12px; color: var(--el-text-color-secondary); }
.batch-subtitle { margin: 0 0 10px; font-size: 14px; font-weight: 600; }

.batch-live-section .split { display: flex; gap: 14px; align-items: stretch; }
.batch-live-section .panel { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.batch-live-section .panel-head { margin-bottom: 8px; }
.batch-live-section .section-title { margin: 0; font-size: 13px; font-weight: 600; color: var(--el-text-color-secondary); }
.batch-live-section .process-container,
.batch-live-section .log-container { height: 280px; overflow-y: auto; border: 1px solid var(--el-border-color-lighter); border-radius: 6px; padding: 12px; background: var(--el-fill-color-blank); }
.batch-live-section .step-card { margin-bottom: 12px; padding: 10px 12px; background: var(--el-fill-color-light); border-radius: 6px; border: 1px solid var(--el-border-color-lighter); }
.batch-live-section .step-card.error { border-color: var(--el-color-danger); background: var(--el-color-danger-light-9); }
.batch-live-section .step-header { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; font-size: 12px; }
.batch-live-section .step-seq { font-weight: 600; }
.batch-live-section .step-message { margin: 0 0 6px; font-size: 12px; }
.batch-live-section .step-level.error { color: var(--el-color-danger); font-weight: 500; }
.batch-live-section .step-screenshot { margin-top: 8px; }
.batch-live-section .waiting.muted { padding: 12px; }

.log-row { display: grid; grid-template-columns: 40px 52px 60px 1fr; gap: 8px; padding: 6px 0; border-bottom: 1px solid var(--el-border-color-lighter); font-size: 12px; }
.log-row:last-child { border-bottom: none; }
.log-level.error { color: var(--el-color-danger); }
.log-level.warn { color: var(--el-color-warning); }

.batch-result-list { border-top: 1px solid var(--el-border-color-lighter); padding-top: 14px; }
.batch-result-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; }
.result-ul { margin: 0; padding: 0; list-style: none; }
.result-li { display: flex; align-items: center; gap: 12px; padding: 10px 12px; border-radius: 4px; font-size: 13px; }
.result-li:nth-child(even) { background: var(--el-fill-color-light); }
.result-li.passed .result-status { color: var(--el-color-success); }
.result-li.failed .result-status { color: var(--el-color-danger); }
.result-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.result-status { font-weight: 500; }
.result-link { font-size: 13px; color: var(--el-color-primary); text-decoration: none; }
.result-link:hover { text-decoration: underline; }
.muted { color: var(--el-text-color-secondary); font-size: 13px; }
</style>
