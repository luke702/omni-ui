<template>
  <div class="page batch-run-detail">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <button type="button" class="back-btn" @click="goBack">
          <span class="back-icon">←</span>
          <span>返回</span>
        </button>
        <div class="header-title">
          <h1 class="page-title">全部执行报告</h1>
          <span v-if="record" class="page-subtitle">
            {{ record.project_name }} · {{ strategyLabel(record.strategy) }} · {{ executionModeLabel(record.execution_mode) }}
          </span>
        </div>
      </div>
      <div v-if="record" class="header-right">
        <el-button type="primary" plain @click="exportReport">
          <svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/>
          </svg>
          导出报告
        </el-button>
      </div>
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-state">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>加载中...</span>
    </div>

    <!-- 报告内容 -->
    <template v-else-if="record">
      <!-- 摘要卡片 -->
      <div class="summary-card">
        <div class="summary-header">
          <div class="summary-item">
            <span class="summary-label">项目</span>
            <span class="summary-value">{{ record.project_name || '—' }}</span>
          </div>
          <div class="summary-item">
            <span class="summary-label">执行策略</span>
            <span :class="['strategy-badge', record.strategy === 'skip' ? 'strategy-skip' : 'strategy-stop']">
              {{ strategyLabel(record.strategy) }}
            </span>
          </div>
          <div class="summary-item">
            <span class="summary-label">执行类型</span>
            <span :class="['mode-badge', record.execution_mode === 'ai' ? 'mode-ai' : 'mode-traditional']">
              {{ executionModeLabel(record.execution_mode) }}
            </span>
          </div>
          <div class="summary-item">
            <span class="summary-label">执行时间</span>
            <span class="summary-value time">{{ formatDateTime(record.start_time) }} — {{ formatDateTime(record.end_time) }}</span>
          </div>
        </div>
        <div class="summary-stats">
          <div class="stat-block total">
            <span class="stat-num">{{ record.total_count }}</span>
            <span class="stat-label">总用例数</span>
          </div>
          <div class="stat-block passed">
            <span class="stat-num">{{ record.passed_count }}</span>
            <span class="stat-label">通过</span>
          </div>
          <div class="stat-block failed">
            <span class="stat-num">{{ record.failed_count }}</span>
            <span class="stat-label">失败</span>
          </div>
          <div class="stat-block rate">
            <span class="stat-num">{{ passRate }}%</span>
            <span class="stat-label">通过率</span>
          </div>
        </div>
      </div>

      <!-- 执行明细表格 -->
      <div class="card detail-card">
        <div class="card-header">
          <h3 class="card-title">执行明细</h3>
          <span class="card-count">共 {{ record.items?.length || 0 }} 条记录</span>
        </div>
        <div class="table-wrap">
          <table class="detail-table">
            <thead>
              <tr>
                <th class="col-index">#</th>
                <th class="col-name">用例名称</th>
                <th class="col-status">状态</th>
                <th class="col-time">开始时间</th>
                <th class="col-time">结束时间</th>
                <th class="col-error">错误信息</th>
                <th class="col-action">操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(it, i) in record.items" :key="it.id || i" :class="['row-' + (it.status || '')]">
                <td class="col-index">{{ i + 1 }}</td>
                <td class="col-name">{{ it.testcase_name || '—' }}</td>
                <td class="col-status">
                  <span :class="['status-badge', 'status-' + (it.status || '')]">{{ statusText(it.status) }}</span>
                </td>
                <td class="col-time">{{ formatDateTime(it.start_time) }}</td>
                <td class="col-time">{{ formatDateTime(it.end_time) }}</td>
                <td class="col-error">
                  <span v-if="it.error_message" class="error-text">{{ it.error_message }}</span>
                  <span v-else class="muted-text">—</span>
                </td>
                <td class="col-action">
                  <router-link v-if="it.execution_id" :to="`/executions/${it.execution_id}`" class="action-link">
                    详情
                  </router-link>
                  <span v-else class="muted-text">—</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>

    <!-- 空状态 -->
    <div v-else class="empty-state">
      <svg class="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <path d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
      </svg>
      <p class="empty-text">未找到该记录</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getBatchRun } from '@/api/batchRuns'
import { buildReportHtml, downloadReport } from '@/utils/executionReport'
import { formatDateTime } from '@/utils/format'
import { Loading } from '@element-plus/icons-vue'
import { useWebSocket } from '@/utils/websocket'

const route = useRoute()
const router = useRouter()
const record = ref(null)
const loading = ref(true)

// WebSocket
const { connect, subscribeBatch, unsubscribeBatch, on } = useWebSocket()
let wsUnsubscribe = null

// 通过率
const passRate = computed(() => {
  const r = record.value
  if (!r || !r.total_count) return 0
  return Math.round((r.passed_count / r.total_count) * 100)
})

function goBack() {
  router.push('/batch-runs')
}

function strategyLabel(s) {
  return s === 'skip' ? '跳过错误' : '错误终止'
}

function executionModeLabel(mode) {
  return mode === 'ai' ? 'AI执行' : '传统执行'
}

function statusText(s) {
  const map = { passed: '通过', failed: '失败', running: '运行中', pending: '等待', cancelled: '已取消' }
  return map[s] || s || '—'
}

const reportItems = computed(() => {
  const r = record.value
  if (!r?.items) return []
  return r.items.map((it) => ({
    testcase_name: it.testcase_name,
    status: it.status,
    execution_id: it.execution_id,
    start_time: it.start_time,
    end_time: it.end_time,
    error_message: it.error_message,
  }))
})

function exportReport() {
  const r = record.value
  if (!r) return
  const html = buildReportHtml({
    title: '全部执行报告',
    projectName: r.project_name,
    items: reportItems.value,
  })
  const name = `全部执行报告_${r.project_name || '未命名'}_${(r.start_time || '').slice(0, 10)}.html`
  downloadReport(html, name)
}

onMounted(async () => {
  const id = route.params.batchId || route.params.id
  if (!id) {
    loading.value = false
    return
  }
  try {
    const res = await getBatchRun(id)
    record.value = res.data?.data ?? res.data
  } catch (e) {
    record.value = null
  } finally {
    loading.value = false
  }
  
  // Connect WebSocket for real-time updates
  connect()
  
  if (id) {
    subscribeBatch(id)
    
    // Listen for batch updates
    wsUnsubscribe = on('batch_update', (data) => {
      if (data.batch_id === id) {
        // Reload batch detail
        getBatchRun(id).then(res => {
          record.value = res.data?.data ?? res.data
        }).catch(() => {})
      }
    })
  }
})

onUnmounted(() => {
  const id = route.params.batchId || route.params.id
  if (id) {
    unsubscribeBatch(id)
  }
  if (wsUnsubscribe) wsUnsubscribe()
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

.btn-icon {
  width: 16px;
  height: 16px;
  margin-right: 6px;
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

/* 摘要卡片 */
.summary-card {
  background: linear-gradient(135deg, #1e3a5f 0%, #2d5a87 100%);
  border-radius: var(--radius-lg);
  padding: 24px;
  color: #fff;
  margin-bottom: 20px;
}

.summary-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 12px;
}

.summary-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.summary-label {
  font-size: 12px;
  opacity: 0.7;
}

.summary-value {
  font-size: 15px;
  font-weight: 600;
}

.summary-value.time {
  font-size: 13px;
  font-weight: 400;
  opacity: 0.9;
}

.summary-stats {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.stat-block {
  background: rgba(255, 255, 255, 0.15);
  border-radius: var(--radius-md);
  padding: 14px 24px;
  min-width: 100px;
  text-align: center;
}

.stat-block .stat-num {
  display: block;
  font-size: 28px;
  font-weight: 700;
  line-height: 1.2;
}

.stat-block .stat-label {
  font-size: 12px;
  opacity: 0.8;
  margin-top: 4px;
  display: block;
}

.stat-block.passed .stat-num { color: #86efac; }
.stat-block.failed .stat-num { color: #fca5a5; }
.stat-block.rate .stat-num { color: #fcd34d; }

/* 策略标签 */
.strategy-badge {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 4px;
  font-size: 13px;
  font-weight: 500;
}

.strategy-skip {
  background: rgba(16, 185, 129, 0.3);
  color: #86efac;
}

.strategy-stop {
  background: rgba(251, 191, 36, 0.3);
  color: #fcd34d;
}

/* 执行模式标签 */
.mode-badge {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 4px;
  font-size: 13px;
  font-weight: 500;
}

.mode-traditional {
  background: rgba(255, 255, 255, 0.2);
  color: #fff;
}

.mode-ai {
  background: rgba(168, 85, 247, 0.4);
  color: #e9d5ff;
}

/* 详情卡片 */
.detail-card {
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  overflow: hidden;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
  background: var(--page-bg);
}

.card-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

.card-count {
  font-size: 13px;
  color: var(--text-secondary);
}

.table-wrap {
  overflow-x: auto;
}

.detail-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

.detail-table th {
  text-align: left;
  padding: 12px 16px;
  background: var(--page-bg);
  color: var(--text-secondary);
  font-weight: 600;
  font-size: 12px;
  border-bottom: 1px solid var(--border);
}

.detail-table td {
  padding: 14px 16px;
  border-bottom: 1px solid var(--border);
}

.detail-table tr:hover {
  background: var(--hover-bg);
}

.detail-table .row-failed {
  background: var(--danger-bg);
}

.detail-table .row-failed:hover {
  background: var(--danger-bg);
}

.col-index {
  width: 60px;
  text-align: center;
  color: var(--text-secondary);
  font-weight: 500;
}

.col-name {
  min-width: 180px;
  font-weight: 500;
  color: var(--text-primary);
}

.col-status {
  width: 100px;
}

.col-time {
  width: 160px;
  color: var(--text-secondary);
  font-variant-numeric: tabular-nums;
}

.col-error {
  min-width: 200px;
}

.col-action {
  width: 80px;
  text-align: center;
}

.error-text {
  color: var(--danger);
  font-size: 12px;
}

.muted-text {
  color: var(--text-tertiary);
}

/* 状态标签 */
.status-badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.status-badge.status-passed {
  background: var(--success-bg);
  color: var(--success);
}

.status-badge.status-failed {
  background: var(--danger-bg);
  color: var(--danger);
}

.status-badge.status-running,
.status-badge.status-pending {
  background: var(--warning-bg);
  color: var(--warning);
}

.status-badge.status-cancelled {
  background: var(--hover-bg);
  color: var(--text-secondary);
}

/* 操作链接 */
.action-link {
  color: var(--primary);
  text-decoration: none;
  font-size: 13px;
  padding: 4px 8px;
  border-radius: var(--radius-sm);
  transition: background 0.15s ease;
}

.action-link:hover {
  background: var(--primary-bg);
}

/* 空状态 */
.empty-state {
  padding: 80px 24px;
  text-align: center;
}

.empty-icon {
  width: 56px;
  height: 56px;
  color: var(--text-tertiary);
  margin-bottom: 16px;
}

.empty-text {
  margin: 0;
  font-size: 15px;
  color: var(--text-primary);
}

/* 响应式 */
@media (max-width: 768px) {
  .summary-header {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .summary-stats {
    gap: 10px;
  }
  
  .stat-block {
    padding: 10px 16px;
    min-width: 80px;
  }
  
  .stat-block .stat-num {
    font-size: 22px;
  }
}
</style>
