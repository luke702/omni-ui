<template>
  <div class="page testcase-list">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <router-link v-if="projectId" to="/projects" class="back-btn">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M19 12H5M12 19l-7-7 7-7"/>
          </svg>
          返回
        </router-link>
        <div class="title-section">
          <h1 class="page-title">{{ projectName || '测试用例' }}</h1>
          <span class="case-count">共 {{ list.length }} 个用例</span>
        </div>
      </div>
      <div class="header-actions">
        <button class="action-btn btn-secondary" @click="handleExport">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/>
          </svg>
          导出Excel
        </button>
        <router-link to="/batch-runs" class="action-btn btn-secondary">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
          执行记录
        </router-link>
        <router-link v-if="projectId" :to="`/projects/${projectId}/recording`" class="action-btn btn-secondary">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"/>
            <circle cx="12" cy="12" r="3" fill="currentColor"/>
          </svg>
          录制脚本
        </router-link>
        <button class="action-btn btn-primary" @click="showNewDialog">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 5v14M5 12h14"/>
          </svg>
          新建用例
        </button>
      </div>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-row">
      <div class="stat-card">
        <div class="stat-icon stat-total">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ list.length }}</span>
          <span class="stat-label">全部用例</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon stat-steps">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M4 6h16M4 12h16M4 18h7"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ totalSteps }}</span>
          <span class="stat-label">总步骤数</span>
        </div>
      </div>
      <div class="stat-card clickable" @click="runAllCases">
        <div class="stat-icon stat-run">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polygon points="5 3 19 12 5 21 5 3"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">批量执行</span>
          <span class="stat-label">点击运行全部</span>
        </div>
      </div>
    </div>

    <!-- 用例列表 -->
    <div class="card list-card">
      <div class="card-header">
        <div class="search-box">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="8"/>
            <path d="M21 21l-4.35-4.35"/>
          </svg>
          <input type="text" v-model="searchKeyword" placeholder="搜索用例名称..." class="search-input" />
        </div>
        <div class="view-toggle">
          <button :class="['toggle-btn', viewMode === 'table' ? 'active' : '']" @click="viewMode = 'table'">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <rect x="3" y="3" width="18" height="18" rx="2"/>
              <path d="M3 9h18M3 15h18M9 3v18M15 3v18"/>
            </svg>
          </button>
          <button :class="['toggle-btn', viewMode === 'card' ? 'active' : '']" @click="viewMode = 'card'">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <rect x="3" y="3" width="7" height="7"/>
              <rect x="14" y="3" width="7" height="7"/>
              <rect x="3" y="14" width="7" height="7"/>
              <rect x="14" y="14" width="7" height="7"/>
            </svg>
          </button>
        </div>
      </div>

      <!-- 表格视图 -->
      <div v-if="viewMode === 'table'" class="table-wrapper">
        <el-table :data="filteredList" class="data-table" row-key="id">
          <el-table-column prop="name" label="用例名称" min-width="240">
            <template #default="{ row }">
              <div class="case-name-cell">
                <span class="case-name">{{ row.name }}</span>
                <span v-if="row.remark" class="case-remark">{{ row.remark }}</span>
              </div>
            </template>
          </el-table-column>
          <el-table-column prop="steps_count" label="步骤" width="100" align="center">
            <template #default="{ row }">
              <span class="step-badge">{{ row.steps_count || 0 }} 步</span>
            </template>
          </el-table-column>
          <el-table-column prop="updated_at" label="最后修改" width="160">
            <template #default="{ row }">
              <span class="time-text">{{ formatDate(row.updated_at) || '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="280" fixed="right">
            <template #default="{ row }">
              <div class="action-cell">
                <button class="table-btn btn-run" @click="runCase(row)" title="执行">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                    <polygon points="5 3 19 12 5 21 5 3"/>
                  </svg>
                  执行
                </button>
                <button class="table-btn btn-ai" @click="runCaseAI(row)" title="AI执行">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M12 2a2 2 0 012 2c0 .74-.4 1.39-1 1.73V7h1a7 7 0 017 7h1a1 1 0 011 1v3a1 1 0 01-1 1h-1v1a2 2 0 01-2 2H5a2 2 0 01-2-2v-1H2a1 1 0 01-1-1v-3a1 1 0 011-1h1a7 7 0 017-7h1V5.73c-.6-.34-1-.99-1-1.73a2 2 0 012-2z"/>
                    <circle cx="8" cy="14" r="1"/>
                    <circle cx="16" cy="14" r="1"/>
                  </svg>
                  AI
                </button>
                <router-link :to="editLink(row)" class="table-btn btn-edit" title="编辑">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M11 4H4a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7"/>
                    <path d="M18.5 2.5a2.121 2.121 0 013 3L12 15l-4 1 1-4 9.5-9.5z"/>
                  </svg>
                </router-link>
                <router-link :to="executionHistoryLink(row)" class="table-btn btn-history" title="历史">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10"/>
                    <path d="M12 6v6l4 2"/>
                  </svg>
                </router-link>
                <button class="table-btn btn-delete" @click="handleDelete(row)" title="删除">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2"/>
                  </svg>
                </button>
              </div>
            </template>
          </el-table-column>
        </el-table>
        <div v-if="!filteredList.length" class="empty-state">
          <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/>
          </svg>
          <p>{{ searchKeyword ? '未找到匹配的用例' : '暂无用例，点击上方按钮创建' }}</p>
        </div>
      </div>

      <!-- 卡片视图 -->
      <div v-else class="card-grid">
        <div v-for="item in filteredList" :key="item.id" class="case-card">
          <div class="case-card-header">
            <h3 class="case-card-title">{{ item.name }}</h3>
            <span class="step-count">{{ item.steps_count || 0 }} 步</span>
          </div>
          <p v-if="item.remark" class="case-card-remark">{{ item.remark }}</p>
          <div class="case-card-meta">
            <span class="meta-item">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"/>
                <path d="M12 6v6l4 2"/>
              </svg>
              {{ formatDate(item.updated_at) || '未修改' }}
            </span>
          </div>
          <div class="case-card-actions">
            <button class="card-btn btn-primary" @click="runCase(item)">执行</button>
            <button class="card-btn btn-secondary" @click="runCaseAI(item)">AI执行</button>
            <router-link :to="editLink(item)" class="card-btn btn-outline">编辑</router-link>
            <router-link :to="executionHistoryLink(item)" class="card-btn btn-ghost">历史</router-link>
          </div>
        </div>
        <div v-if="!filteredList.length" class="empty-card">
          <p>{{ searchKeyword ? '未找到匹配的用例' : '暂无用例' }}</p>
        </div>
      </div>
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
      title="批量执行配置"
      width="640px"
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
        <div class="config-row">
          <div class="config-label-row">
            <span class="config-label">用例列表</span>
            <div class="config-actions">
              <el-checkbox v-model="batchSelectAll" @change="handleBatchSelectAll">全选</el-checkbox>
              <span class="selected-count">已选 {{ selectedBatchCases.length }} 个</span>
            </div>
          </div>
          <div class="batch-case-list">
            <div
              v-for="(item, index) in batchCaseList"
              :key="item.id"
              :class="['batch-case-item', { selected: item.selected }]"
            >
              <el-checkbox v-model="item.selected" @change="updateBatchSelectAll" />
              <span class="case-order">{{ index + 1 }}</span>
              <span class="case-name-text">{{ item.name }}</span>
              <span class="case-step-count">{{ item.steps_count || 0 }} 步</span>
              <div class="case-order-btns">
                <el-button
                  size="small"
                  :disabled="index === 0"
                  @click="moveBatchCase(index, -1)"
                  text
                >
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M18 15l-6-6-6 6"/>
                  </svg>
                </el-button>
                <el-button
                  size="small"
                  :disabled="index === batchCaseList.length - 1"
                  @click="moveBatchCase(index, 1)"
                  text
                >
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M6 9l6 6 6-6"/>
                  </svg>
                </el-button>
              </div>
            </div>
            <div v-if="!batchCaseList.length" class="empty-cases">
              暂无用例
            </div>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button @click="batchConfigVisible = false">取消</el-button>
        <el-button type="primary" :loading="batchRunning" :disabled="selectedBatchCases.length === 0" @click="confirmBatchAndRun">
          开始执行 ({{ selectedBatchCases.length }} 个用例)
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="newDialogVisible" title="新建用例" width="420" align-center class="form-dialog">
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
import { exportTestCases } from '@/api/import'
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
const searchKeyword = ref('')
const viewMode = ref('table') // table | card

// 计算属性
const filteredList = computed(() => {
  if (!searchKeyword.value) return list.value
  const keyword = searchKeyword.value.toLowerCase()
  return list.value.filter(item => 
    (item.name || '').toLowerCase().includes(keyword) ||
    (item.remark || '').toLowerCase().includes(keyword)
  )
})

const totalSteps = computed(() => {
  return list.value.reduce((sum, item) => sum + (item.steps_count || 0), 0)
})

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

// 批量执行用例列表
const batchCaseList = ref([])
const batchSelectAll = ref(true)

// 已选中的用例
const selectedBatchCases = computed(() => {
  return batchCaseList.value.filter(item => item.selected)
})

// 移动用例顺序
function moveBatchCase(index, direction) {
  const newIndex = index + direction
  if (newIndex < 0 || newIndex >= batchCaseList.value.length) return
  const list = [...batchCaseList.value]
  const temp = list[index]
  list[index] = list[newIndex]
  list[newIndex] = temp
  batchCaseList.value = list
}

// 全选/取消全选
function handleBatchSelectAll(val) {
  batchCaseList.value.forEach(item => {
    item.selected = val
  })
}

// 更新全选状态
function updateBatchSelectAll() {
  const all = batchCaseList.value.every(item => item.selected)
  batchSelectAll.value = all
}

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
  // 初始化用例列表，全部默认选中
  batchCaseList.value = cases.map(item => ({
    ...item,
    selected: true
  }))
  batchSelectAll.value = true
  batchConfigVisible.value = true
}

function onBatchConfigClose() {
  if (!batchRunning.value) batchConfigVisible.value = false
}

async function confirmBatchAndRun() {
  const cases = selectedBatchCases.value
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

function editLink(row) {
  const pid = projectId.value || row.project_id
  return `/projects/${pid}/testcases/${row.id}/edit`
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

function runAllCases() {
  if (!list.value.length) return
  openBatchConfigDialog()
}

async function handleExport() {
  if (!list.value.length) {
    ElMessage.warning('没有可导出的用例')
    return
  }
  
  try {
    ElMessage.info('正在导出...')
    await exportTestCases(projectId.value || null)
    ElMessage.success('导出成功')
  } catch (e) {
    console.error('Export failed:', e)
    ElMessage.error(e.message || '导出失败')
  }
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
/* 页面布局 */
.testcase-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 页面头部 */
.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.header-left {
  display: flex;
  align-items: flex-start;
  gap: 16px;
}

.back-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  font-size: 13px;
  color: var(--text-secondary);
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s ease;
  text-decoration: none;
}

.back-btn:hover {
  color: var(--primary);
  border-color: var(--primary);
  background: var(--primary-bg);
}

.title-section {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.page-title {
  font-size: 22px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
}

.case-count {
  font-size: 13px;
  color: var(--text-secondary);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.action-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  font-size: 13px;
  font-weight: 500;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s ease;
  text-decoration: none;
  border: 1px solid transparent;
}

.action-btn.btn-primary {
  color: #fff;
  background: var(--primary);
  border-color: var(--primary);
}



.action-btn.btn-secondary {
  color: var(--text-primary);
  background: var(--card-bg);
  border-color: var(--border);
}

.action-btn.btn-secondary:hover {
  color: var(--primary);
  border-color: var(--primary);
  background: var(--primary-bg);
}

/* 统计卡片 */
.stats-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 20px;
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: 12px;
}

.stat-card.clickable {
  cursor: pointer;
  transition: all 0.15s ease;
}

.stat-card.clickable:hover {
  border-color: var(--primary);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.stat-icon {
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
}

.stat-icon.stat-total {
  background: var(--primary-bg);
  color: var(--primary);
}

.stat-icon.stat-steps {
  background: #fef3c7;
  color: #d97706;
}

.stat-icon.stat-run {
  background: #dcfce7;
  color: #16a34a;
}

.stat-content {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  color: var(--text-primary);
}

.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
}

/* 列表卡片 */
.list-card {
  padding: 0;
  overflow: hidden;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
}

.search-box {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 14px;
  background: var(--page-bg);
  border: 1px solid var(--border);
  border-radius: 8px;
  width: 280px;
}

.search-box svg {
  color: var(--text-secondary);
  flex-shrink: 0;
}

.search-input {
  border: none;
  background: none;
  outline: none;
  font-size: 13px;
  color: var(--text-primary);
  width: 100%;
}

.search-input::placeholder {
  color: var(--text-secondary);
}

.view-toggle {
  display: flex;
  border: 1px solid var(--border);
  border-radius: 6px;
  overflow: hidden;
}

.toggle-btn {
  padding: 6px 10px;
  background: var(--card-bg);
  border: none;
  cursor: pointer;
  color: var(--text-secondary);
  transition: all 0.15s ease;
}

.toggle-btn:hover {
  background: var(--page-bg);
}

.toggle-btn.active {
  background: var(--primary);
  color: #fff;
}

/* 表格样式 */
.table-wrapper {
  min-height: 200px;
}

.data-table {
  --el-table-border-color: var(--border);
  --el-table-header-bg-color: var(--page-bg);
}

.data-table :deep(.el-table__header th) {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  padding: 14px 0;
}

.data-table :deep(.el-table__body td) {
  padding: 14px 0;
}

.data-table :deep(.el-table__row:hover > td) {
  background: var(--hover-bg) !important;
}

.case-name-cell {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.case-name {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
}

.case-remark {
  font-size: 12px;
  color: var(--text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 300px;
}

.step-badge {
  display: inline-block;
  padding: 4px 10px;
  font-size: 12px;
  font-weight: 500;
  color: var(--primary);
  background: var(--primary-bg);
  border-radius: 999px;
}

.time-text {
  font-size: 13px;
  color: var(--text-secondary);
  font-variant-numeric: tabular-nums;
}

/* 操作按钮 */
.action-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.table-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  padding: 6px 10px;
  font-size: 12px;
  font-weight: 500;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
  text-decoration: none;
  border: 1px solid transparent;
}

.table-btn.btn-run {
  color: #fff;
  background: var(--primary);
}

.table-btn.btn-ai {
  color: #7c3aed;
  background: #f5f3ff;
  border-color: #ddd6fe;
}

.table-btn.btn-ai:hover {
  background: #ede9fe;
}

.table-btn.btn-edit,
.table-btn.btn-history {
  color: var(--text-secondary);
  background: var(--page-bg);
  border-color: var(--border);
}

.table-btn.btn-edit:hover,
.table-btn.btn-history:hover {
  color: var(--primary);
  border-color: var(--primary);
}

.table-btn.btn-delete {
  color: var(--danger);
  background: transparent;
}

.table-btn.btn-delete:hover {
  background: var(--danger-bg);
}

/* 空状态 */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  color: var(--text-secondary);
}

.empty-state svg {
  margin-bottom: 16px;
  opacity: 0.5;
}

.empty-state p {
  font-size: 14px;
}

/* 卡片视图 */
.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 16px;
  padding: 20px;
}

.case-card {
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 16px;
  transition: all 0.15s ease;
}

.case-card:hover {
  border-color: var(--primary);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
}

.case-card-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 8px;
}

.case-card-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
}

.case-card-remark {
  font-size: 12px;
  color: var(--text-secondary);
  margin: 0 0 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.case-card-meta {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 14px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--text-secondary);
}

.case-card-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.card-btn {
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 500;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
  text-decoration: none;
  border: 1px solid transparent;
}

.card-btn.btn-primary {
  color: #fff;
  background: var(--primary);
}

.card-btn.btn-secondary {
  color: #7c3aed;
  background: #f5f3ff;
  border-color: #ddd6fe;
}

.card-btn.btn-outline {
  color: var(--text-primary);
  background: var(--card-bg);
  border-color: var(--border);
}

.card-btn.btn-ghost {
  color: var(--text-secondary);
  background: transparent;
}

.empty-card {
  grid-column: 1 / -1;
  padding: 60px;
  text-align: center;
  color: var(--text-secondary);
}

/* 响应式 */
@media (max-width: 900px) {
  .stats-row {
    grid-template-columns: 1fr;
  }
  
  .header-actions {
    width: 100%;
    justify-content: flex-end;
  }
  
  .card-header {
    flex-direction: column;
    gap: 12px;
  }
  
  .search-box {
    width: 100%;
  }
}

/* 批量执行配置 */
.batch-config-form .config-row { margin-bottom: 18px; }
.batch-config-form .config-row:last-child { margin-bottom: 0; }
.batch-config-form .config-label {
  display: block;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  margin-bottom: 8px;
}
.batch-config-form .config-label-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}
.batch-config-form .config-label-row .config-label {
  margin-bottom: 0;
}
.batch-config-form .config-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}
.batch-config-form .selected-count {
  font-size: 12px;
  color: var(--text-secondary);
}
.batch-case-list {
  max-height: 320px;
  overflow-y: auto;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--page-bg);
}
.batch-case-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
  background: var(--card-bg);
  transition: background 0.15s ease;
}
.batch-case-item:last-child {
  border-bottom: none;
}
.batch-case-item.selected {
  background: var(--primary-bg);
}
.batch-case-item:hover {
  background: var(--hover-bg);
}
.batch-case-item .case-order {
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  background: var(--page-bg);
  border-radius: 4px;
}
.batch-case-item .case-name-text {
  flex: 1;
  font-size: 13px;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.batch-case-item .case-step-count {
  font-size: 12px;
  color: var(--text-secondary);
}
.batch-case-item .case-order-btns {
  display: flex;
  gap: 2px;
  opacity: 0;
  transition: opacity 0.15s ease;
}
.batch-case-item:hover .case-order-btns {
  opacity: 1;
}
.empty-cases {
  padding: 24px;
  text-align: center;
  font-size: 13px;
  color: var(--text-secondary);
}

.batch-drawer {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: 0 4px;
}
.batch-progress {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  background: var(--page-bg);
  border-radius: var(--radius-md);
  border: 1px solid var(--border);
}
.batch-progress-text { font-size: 13px; color: var(--text-primary); }
.batch-status.running { color: var(--primary); font-weight: 600; }
.batch-status.done { color: var(--text-secondary); }
.batch-strategy-tip { font-size: 12px; color: var(--text-secondary); }
.batch-subtitle {
  margin: 0 0 10px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}
.batch-live-section .split {
  display: flex;
  gap: 14px;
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
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
}
.batch-live-section .process-container,
.batch-live-section .log-container {
  height: 320px;
  overflow-y: auto;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 12px;
  background: var(--card-bg);
}
.batch-live-section .step-card {
  margin-bottom: 12px;
  padding: 10px 12px;
  background: var(--page-bg);
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
}
.batch-live-section .step-card.error {
  border-color: var(--danger);
  background: var(--danger-bg);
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
  padding-top: 14px;
}
.batch-result-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}
.batch-result-head .batch-subtitle { margin: 0; }
.result-ul { margin: 0; padding: 0; list-style: none; }
.result-li {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  font-size: 13px;
}
.result-li:nth-child(even) { background: var(--page-bg); }
.result-li.passed .result-status { color: var(--success); }
.result-li.failed .result-status { color: var(--danger); }
.result-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.result-status { font-weight: 500; }
.result-link { font-size: 13px; color: var(--primary); text-decoration: none; }
.result-link:hover { text-decoration: underline; }
</style>
