<template>
  <div class="page testcase-list">
    <div class="page-head">
      <div class="head-left">
        <router-link v-if="projectId" to="/projects" class="back-link">← 项目管理</router-link>
        <h1 class="page-title">{{ projectName ? projectName + ' · 用例' : '测试用例' }}</h1>
      </div>
      <div class="head-actions">
        <template v-if="list.length">
          <el-button type="primary" :loading="batchRunning" :disabled="batchRunning" @click="openBatchConfigDialog">
            全部执行
          </el-button>
        </template>
        <router-link to="/batch-runs" class="btn-ghost">全部执行记录</router-link>
        <router-link v-if="projectId" :to="`/projects/${projectId}/recording`" class="btn-ghost">脚本录制（扩展）</router-link>
        <button type="button" class="btn-primary" @click="showNewDialog">新建用例</button>
      </div>
    </div>
    <div class="card table-card">
      <el-table :data="list" class="clean-table" stripe>
        <el-table-column prop="name" label="用例名称" min-width="200" />
        <el-table-column prop="remark" label="备注" min-width="120" show-overflow-tooltip />
        <el-table-column prop="steps_count" label="步骤数" width="80" />
        <el-table-column label="操作" width="340" align="right">
          <template #default="{ row }">
            <router-link :to="executionHistoryLink(row)" class="btn-ghost">执行历史</router-link>
            <button type="button" class="btn-ghost" @click="goEdit(row)">编辑</button>
            <button type="button" class="btn-ghost primary" @click="runCase(row)">执行</button>
            <button type="button" class="btn-ghost ai-run" @click="runCaseAI(row)">AI执行</button>
            <button type="button" class="btn-ghost danger" @click="handleDelete(row)">删除</button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 批量执行抽屉：实时展示当前用例的执行过程与日志 -->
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
          策略：{{ batchStrategy === 'stop' ? '错误终止' : '跳过错误' }} · 执行类型：{{ batchExecutionMode === 'ai' ? 'AI执行' : '传统执行' }}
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
                      style="max-width: 100%; max-height: 260px; border-radius: 6px; border: 1px solid var(--border); cursor: pointer;"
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
              <router-link v-if="r.executionId" :to="`/executions/${r.executionId}`" class="result-link">详情</router-link>
            </li>
          </ul>
          <p v-else class="muted">暂无</p>
        </div>
      </div>
    </el-drawer>

    <!-- 全部执行前：选择执行策略与执行类型 -->
    <el-dialog
      v-model="batchConfigVisible"
      title="全部执行配置"
      width="420px"
      :close-on-click-modal="!batchRunning"
      @close="onBatchConfigClose"
    >
      <div class="batch-config-form">
        <div class="config-row">
          <span class="config-label">执行策略</span>
          <el-radio-group v-model="batchStrategy">
            <el-radio value="stop">错误终止</el-radio>
            <el-radio value="skip">跳过错误</el-radio>
          </el-radio-group>
        </div>
        <div class="config-row">
          <span class="config-label">执行类型</span>
          <el-radio-group v-model="batchExecutionMode">
            <el-radio value="traditional">传统执行</el-radio>
            <el-radio value="ai">AI执行</el-radio>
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

    <el-dialog v-model="newDialogVisible" title="新建用例" width="400" class="clean-dialog" align-center>
      <el-form :model="newForm" label-width="80px">
        <el-form-item v-if="!projectId" label="项目">
          <el-select v-model="newForm.project_id" placeholder="选择项目" style="width: 100%">
            <el-option v-for="p in projects" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-else label="项目">
          <el-input :model-value="projectName" disabled />
        </el-form-item>
        <el-form-item label="用例名称">
          <el-input v-model="newForm.name" placeholder="名称" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="newDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="createCase">创建并编辑</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useTestCaseStore } from '@/stores/testcase'
import { useProjectStore } from '@/stores/project'
import { getExecution, getExecutionLogs } from '@/api/executions'
import { executeTestCase, executeTestCaseAI } from '@/api/testcases'
import { createBatchRun, updateBatchRun } from '@/api/batchRuns'
import { buildReportHtml, downloadReport } from '@/utils/executionReport'
import { ElMessage, ElMessageBox } from 'element-plus'

const route = useRoute()
const router = useRouter()
const testcaseStore = useTestCaseStore()
const projectStore = useProjectStore()
const list = ref([])
const projects = ref([])
const filterProjectId = ref('')
const newDialogVisible = ref(false)
const newForm = ref({ project_id: '', name: '' })

// 全部执行
const batchStrategy = ref('stop') // stop=错误终止, skip=跳过错误
const batchExecutionMode = ref('traditional') // traditional | ai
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

const batchProcessSteps = computed(() => {
  const logList = batchLogs.value || []
  const shots = (batchCurrentRecord.value?.screenshots || []).reduce((acc, it) => {
    acc[it.seq] = it.url
    return acc
  }, {})
  return logList.map((log) => ({
    seq: log.seq,
    level: log.level,
    message: log.message,
    tool: log.tool,
    screenshotUrl: shots[log.seq] || log.detail?.screenshot_url || null,
  }))
})

function statusLabel(s) {
  const map = { passed: '通过', failed: '失败', running: '运行中', pending: '等待', cancelled: '已取消' }
  return map[s] || s
}

async function pollExecution(executionId) {
  const res = await getExecution(executionId)
  batchCurrentRecord.value = res.data?.data ?? res.data
  const logRes = await getExecutionLogs(executionId, { page: 1, per_page: 200 })
  const data = logRes.data?.data ?? logRes.data
  batchLogs.value = data?.items ?? []
  await nextTick()
  const el = batchProcessRef.value
  if (el) el.scrollTop = el.scrollHeight
  const elLog = batchLogRef.value
  if (elLog) elLog.scrollTop = elLog.scrollHeight
  return batchCurrentRecord.value?.status
}

function pollUntilFinished(executionId, maxWaitMs = 600000) {
  const step = 1500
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

function openBatchConfigDialog() {
  const cases = list.value || []
  if (!cases.length || batchRunning.value) return
  batchConfigVisible.value = true
}

function onBatchConfigClose() {
  if (!batchRunning.value) batchConfigVisible.value = false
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
  const isAiMode = batchExecutionMode.value === 'ai'
  const executeApi = isAiMode ? executeTestCaseAI : executeTestCase
  const pid = projectId.value || cases[0]?.project_id
  const pName = projectName.value || (projects.value.find((p) => String(p.id) === String(pid))?.name) || ''

  try {
    if (pid) {
      const createRes = await createBatchRun({
        project_id: pid,
        project_name: pName,
        strategy: batchStrategy.value,
        execution_mode: batchExecutionMode.value,
      })
      const batchData = createRes.data?.data ?? createRes.data
      currentBatchRunId.value = batchData?.id || null
    }

    for (let i = 0; i < cases.length; i++) {
      batchCurrentIndex.value = i + 1
      const tc = cases[i]
      batchCurrentName.value = tc.name || `用例 ${i + 1}`
      batchCurrentRecord.value = null
      batchLogs.value = []
      let executionId = null
      let status = 'failed'
      try {
        const res = await executeApi(tc.id)
        executionId = res.data?.data?.execution_id ?? res.data?.execution_id ?? res?.execution_id
        if (!executionId) {
          batchResults.value.push({ name: tc.name, testcase_id: tc.id, status: 'failed', executionId: null })
          if (stopOnError) break
          continue
        }
        await pollExecution(executionId)
        status = await pollUntilFinished(executionId)
        const rec = batchCurrentRecord.value
        batchResults.value.push({
          name: tc.name,
          testcase_id: tc.id,
          status,
          executionId,
          start_time: rec?.start_time,
          end_time: rec?.end_time,
          error_message: rec?.error_message,
        })
        if (status === 'failed' && stopOnError) {
          ElMessage.warning(`用例「${tc.name}」执行失败，已终止后续执行`)
          break
        }
      } catch (e) {
batchResults.value.push({
        name: tc.name,
        testcase_id: tc.id,
        status: 'failed',
        executionId: null,
        error_message: e?.message || String(e),
      })
      if (stopOnError) {
          ElMessage.warning('执行异常，已终止')
          break
        }
      }
    }

    if (currentBatchRunId.value) {
      const reportItems = batchResults.value.map((r) => ({
        testcase_id: r.testcase_id,
        testcase_name: r.name,
        execution_id: r.executionId,
        status: r.status,
        error_message: r.error_message,
        start_time: r.start_time,
        end_time: r.end_time,
      }))
      await updateBatchRun(currentBatchRunId.value, {
        status: 'completed',
        end_time: new Date().toISOString(),
        total_count: reportItems.length,
        passed_count: reportItems.filter((r) => r.status === 'passed').length,
        failed_count: reportItems.filter((r) => r.status === 'failed').length,
        items: reportItems,
      })
    }

    const passed = batchResults.value.filter((r) => r.status === 'passed').length
    const failed = batchResults.value.filter((r) => r.status === 'failed').length
    ElMessage.success(`批量执行结束：通过 ${passed}，失败 ${failed}，可导出报告或查看全部执行记录`)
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
  const items = batchResults.value.map((r) => ({
    testcase_name: r.name,
    status: r.status,
    execution_id: r.executionId ?? r.execution_id,
    start_time: r.start_time,
    end_time: r.end_time,
    error_message: r.error_message,
  }))
  const html = buildReportHtml({
    title: '批量执行报告',
    projectName: projectName.value,
    items,
  })
  const name = `批量执行报告_${projectName.value || '未命名项目'}_${new Date().toISOString().slice(0, 10)}.html`
  downloadReport(html, name)
  ElMessage.success('报告已下载')
}

const projectId = computed(() => route.params.projectId || '')
const projectName = computed(() => {
  if (!projectId.value) return ''
  const p = projects.value.find(x => String(x.id) === String(projectId.value))
  return p ? p.name : ''
})

onMounted(async () => {
  projects.value = await projectStore.fetchList()
  if (projectId.value) filterProjectId.value = projectId.value
  loadList()
})

function goEdit(row) {
  const pid = projectId.value || row.project_id
  if (pid) router.push(`/projects/${pid}/testcases/${row.id}/edit`)
  else router.push(`/projects/${row.project_id}/testcases/${row.id}/edit`)
}

function executionHistoryLink(row) {
  const pid = projectId.value || row.project_id
  const path = pid ? `/projects/${pid}/executions` : '/executions'
  return { path, query: { testcase_id: row.id, testcase_name: row.name || '' } }
}

watch(filterProjectId, () => loadList())

async function loadList() {
  const params = filterProjectId.value ? { project_id: filterProjectId.value } : {}
  list.value = await testcaseStore.fetchList(params)
}

function showNewDialog() {
  // 在项目用例列表页：固定使用当前 projectId；否则才允许选择项目
  newForm.value = {
    project_id: projectId.value || filterProjectId.value || (projects.value[0]?.id) || '',
    name: '',
  }
  newDialogVisible.value = true
}

async function createCase() {
  const pid = projectId.value || newForm.value.project_id
  if (!pid || !newForm.value.name) {
    ElMessage.warning((projectId.value ? '请填写名称' : '请选择项目并填写名称'))
    return
  }
  try {
    const data = await testcaseStore.create({
      project_id: pid,
      name: newForm.value.name,
      steps: [],
    })
    newDialogVisible.value = false
    if (data?.id) {
      router.push(`/projects/${pid}/testcases/${data.id}/edit`)
    }
  } catch (e) {}
}

async function runCase(row) {
  const id = row?.id
  if (!id) {
    ElMessage.warning('用例 ID 无效')
    return
  }
  try {
    const data = await testcaseStore.execute(id)
    const eid = data?.execution_id ?? data?.data?.execution_id
    if (eid) {
      ElMessage.success('已提交执行，正在跳转详情')
      await router.push({ path: `/executions/${eid}` })
    } else {
      ElMessage.warning('未返回执行 ID，请查看后端日志')
    }
  } catch (e) {
    const msg = e?.response?.data?.message || e?.message || String(e)
    ElMessage.error('执行失败：' + msg)
  }
}

async function runCaseAI(row) {
  const id = row?.id
  if (!id) {
    ElMessage.warning('用例 ID 无效')
    return
  }
  try {
    const res = await executeTestCaseAI(id)
    const data = res.data?.data ?? res.data
    const eid = data?.execution_id ?? data?.execution_id
    if (eid) {
      ElMessage.success('已提交 AI 执行，每步将根据断言文本评估后决定是否继续')
      await router.push({ path: `/executions/${eid}` })
    } else {
      ElMessage.warning('未返回执行 ID，请查看后端日志')
    }
  } catch (e) {
    const msg = e?.response?.data?.message || e?.message || String(e)
    ElMessage.error('AI 执行失败：' + msg)
  }
}

async function handleDelete(row) {
  await ElMessageBox.confirm('确定删除该用例？')
  await testcaseStore.remove(row.id)
  ElMessage.success('已删除')
  loadList()
}
</script>

<style scoped>
.head-left {
  display: flex;
  align-items: center;
  gap: 12px;
}
.back-link {
  font-size: 13px;
  color: var(--text-secondary);
  text-decoration: none;
}
.back-link:hover { color: var(--primary); }
.page-head {
  flex-wrap: wrap;
}
.head-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.project-select {
  width: 160px;
}
.btn-primary {
  padding: 8px 16px;
  font-size: 13px;
  font-weight: 500;
  color: #fff;
  background: var(--primary);
  border: none;
  border-radius: 6px;
  cursor: pointer;
}
.btn-primary:hover { background: var(--primary-hover); }
.btn-ghost {
  padding: 8px 12px;
  font-size: 13px;
  color: var(--text-secondary);
  background: none;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  text-decoration: none;
  display: inline-block;
}
.btn-ghost:hover {
  color: var(--text-primary);
  background: var(--hover-bg);
}
.btn-ghost.primary { color: var(--primary); }
.btn-ghost.ai-run { color: #7c3aed; }
.btn-ghost.ai-run:hover { background: #ede9fe; }
.btn-ghost.danger { color: var(--danger); }
.btn-ghost.danger:hover { background: #fef2f2; }
.table-card { padding: 0; }
.clean-table :deep(.el-table__header th) {
  background: #f8fafc;
  color: var(--text-secondary);
  font-size: 12px;
  font-weight: 500;
}
.clean-table :deep(.el-table__body td) { font-size: 13px; }

.batch-config-form .config-row { margin-bottom: 16px; }
.batch-config-form .config-row:last-child { margin-bottom: 0; }
.batch-config-form .config-label {
  display: block;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  margin-bottom: 8px;
}

/* 批量执行抽屉 */
.batch-drawer {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 0 4px;
}
.batch-progress {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  background: var(--bg-secondary, #f8fafc);
  border-radius: 8px;
}
.batch-progress-text { font-size: 13px; color: var(--text-primary); }
.batch-status.running { color: var(--primary); font-weight: 500; }
.batch-status.done { color: var(--text-secondary); }
.batch-strategy-tip {
  font-size: 12px;
  color: var(--text-secondary);
}
.batch-subtitle {
  margin: 0 0 8px;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}
.batch-live-section .split {
  display: flex;
  gap: 12px;
  align-items: stretch;
}
.batch-live-section .panel {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.batch-live-section .panel-head { margin-bottom: 8px; }
.batch-live-section .section-title {
  margin: 0;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}
.batch-live-section .process-container,
.batch-live-section .log-container {
  height: 320px;
  overflow-y: auto;
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 10px;
  background: #fff;
}
.batch-live-section .step-card {
  margin-bottom: 12px;
  padding: 10px;
  background: var(--bg-secondary, #f8fafc);
  border-radius: 6px;
  border: 1px solid var(--border);
}
.batch-live-section .step-card.error {
  border-color: var(--danger);
  background: #fef2f2;
}
.batch-live-section .step-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
  font-size: 12px;
}
.batch-live-section .step-seq { font-weight: 600; }
.batch-live-section .step-message { margin: 0 0 6px; font-size: 12px; }
.batch-live-section .log-row {
  display: grid;
  grid-template-columns: 40px 52px 80px 1fr;
  gap: 8px;
  padding: 6px 8px;
  border-bottom: 1px solid var(--border);
  font-size: 12px;
}
.batch-live-section .log-row:last-child { border-bottom: none; }
.batch-live-section .log-level.error { color: var(--danger); }
.waiting.muted, .batch-drawer .muted { padding: 12px; color: var(--text-secondary); font-size: 12px; }
.batch-result-list {
  border-top: 1px solid var(--border);
  padding-top: 12px;
}
.batch-result-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}
.batch-result-head .batch-subtitle {
  margin: 0;
}
.result-ul {
  margin: 0;
  padding: 0;
  list-style: none;
}
.result-li {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 10px;
  border-radius: 6px;
  font-size: 13px;
}
.result-li:nth-child(even) { background: var(--bg-secondary, #f8fafc); }
.result-li.passed .result-status { color: #16a34a; }
.result-li.failed .result-status { color: var(--danger); }
.result-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.result-status { font-weight: 500; }
.result-link { font-size: 12px; color: var(--primary); text-decoration: none; }
.result-link:hover { text-decoration: underline; }
</style>
