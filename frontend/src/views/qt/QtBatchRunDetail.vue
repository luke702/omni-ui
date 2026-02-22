<template>
  <div class="page qt-batch-run-detail">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <button type="button" class="back-btn" @click="goBack">
          <span class="back-icon">←</span>
          <span>返回</span>
        </button>
        <div class="header-title">
          <h1 class="page-title">Qt 批量执行报告</h1>
        </div>
      </div>
      <div v-if="!loading && detailData.id" class="header-right">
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
    <template v-else-if="detailData.id">
      <!-- 摘要卡片 -->
      <div class="summary-card">
        <div class="summary-header">
          <div class="summary-item">
            <span class="summary-label">项目</span>
            <span class="summary-value">{{ detailData.project_name || '—' }}</span>
          </div>
          <div class="summary-item">
            <span class="summary-label">执行类型</span>
            <span :class="['mode-badge', detailData.execution_mode === 'ai' ? 'mode-ai' : 'mode-traditional']">
              {{ detailData.execution_mode === 'ai' ? 'AI执行' : '传统执行' }}
            </span>
          </div>
          <div class="summary-item">
            <span class="summary-label">执行策略</span>
            <span :class="['strategy-badge', detailData.strategy === 'skip' ? 'strategy-skip' : 'strategy-stop']">
              {{ detailData.strategy === 'stop' ? '错误终止' : '跳过错误' }}
            </span>
          </div>
          <div class="summary-item">
            <span class="summary-label">生成时间</span>
            <span class="summary-value time">{{ formatTime(detailData.created_at) }}</span>
          </div>
        </div>
        <div class="summary-stats">
          <div class="stat-block total">
            <span class="stat-num">{{ detailData.total_count }}</span>
            <span class="stat-label">总用例数</span>
          </div>
          <div class="stat-block passed">
            <span class="stat-num">{{ detailData.passed_count }}</span>
            <span class="stat-label">通过</span>
          </div>
          <div class="stat-block failed">
            <span class="stat-num">{{ detailData.failed_count }}</span>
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
          <span class="card-count">共 {{ detailItems.length }} 条记录</span>
        </div>
        <el-table :data="detailItems" class="data-table" stripe>
          <el-table-column type="index" label="#" width="60" align="center" />
          <el-table-column prop="testcase_name" label="用例名称" min-width="180" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="case-name">{{ row.testcase_name || '—' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="100" align="center">
            <template #default="{ row }">
              <span :class="['status-badge', 'status-' + (row.status || '')]">{{ statusText(row.status) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="开始时间" width="180">
            <template #default="{ row }">
              <span class="time-text">{{ formatTime(row.start_time) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="结束时间" width="180">
            <template #default="{ row }">
              <span class="time-text">{{ formatTime(row.end_time) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="错误信息" min-width="200" show-overflow-tooltip>
            <template #default="{ row }">
              <span v-if="row.error_message" class="error-text">{{ row.error_message }}</span>
              <span v-else class="muted-text">—</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100" align="center">
            <template #default="{ row }">
              <router-link v-if="row.execution_id" :to="`/qt/executions/${row.execution_id}`" class="action-link">
                查看详情
              </router-link>
              <span v-else class="muted-text">—</span>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </template>

    <!-- 空状态 -->
    <div v-else class="empty-state">
      <svg class="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <path d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
      </svg>
      <p class="empty-text">未找到报告数据</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getQtBatchRun, getQtExecution } from '@/api/qt'
import { buildQtReportHtml, downloadReport } from '@/utils/executionReport'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'
import { useWebSocket } from '@/utils/websocket'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const detailData = ref({})
const detailItems = ref([])

// WebSocket
const { connect, subscribeBatch, unsubscribeBatch, on } = useWebSocket()
let wsUnsubscribe = null

// 通过率
const passRate = computed(() => {
  const r = detailData.value
  if (!r || !r.total_count) return 0
  return Math.round((r.passed_count / r.total_count) * 100)
})

onMounted(async () => {
  await loadDetail()
  
  // Connect WebSocket for real-time updates
  connect()
  
  const batchId = route.params.batchId
  if (batchId) {
    subscribeBatch(batchId)
    
    // Listen for batch updates
    wsUnsubscribe = on('batch_update', (data) => {
      if (data.batch_id === batchId) {
        loadDetail()
      }
    })
  }
})

onUnmounted(() => {
  const batchId = route.params.batchId
  if (batchId) {
    unsubscribeBatch(batchId)
  }
  if (wsUnsubscribe) wsUnsubscribe()
})

async function loadDetail() {
  const runId = route.params.batchId
  if (!runId) {
    loading.value = false
    return
  }
  
  try {
    const res = await getQtBatchRun(runId)
    const data = res.data?.data ?? res.data
    detailData.value = data
    let items = data.items || []
    // 旧数据可能未保存 start_time/end_time/error_message，有 execution_id 时从执行详情补全
    for (let i = 0; i < items.length; i++) {
      const it = items[i]
      if (it.execution_id && (!it.start_time || !it.end_time)) {
        try {
          const er = await getQtExecution(it.execution_id)
          const ex = er.data?.data ?? er.data
          if (ex) {
            items = [...items]
            items[i] = { ...it, start_time: it.start_time || ex.start_time, end_time: it.end_time || ex.end_time, error_message: it.error_message || ex.error_message }
          }
        } catch (_) {}
      }
    }
    detailItems.value = items
  } catch (e) {
    console.error('获取报告失败', e)
    ElMessage.error('获取报告失败')
  } finally {
    loading.value = false
  }
}

function goBack() {
  router.back()
}

function statusText(s) {
  const map = { pending: '等待', running: '运行中', passed: '通过', failed: '失败', cancelled: '已取消' }
  return map[s] || s || '—'
}

function formatTime(t) {
  if (!t) return '—'
  try {
    const d = new Date(t)
    if (isNaN(d.getTime())) return '—'
    const y = d.getFullYear()
    const M = String(d.getMonth() + 1).padStart(2, '0')
    const D = String(d.getDate()).padStart(2, '0')
    const h = String(d.getHours()).padStart(2, '0')
    const m = String(d.getMinutes()).padStart(2, '0')
    const s = String(d.getSeconds()).padStart(2, '0')
    return `${y}-${M}-${D} ${h}:${m}:${s}`
  } catch {
    return '—'
  }
}

function exportReport() {
  const items = detailItems.value.map(item => ({
    testcase_name: item.testcase_name,
    status: item.status,
    execution_id: item.execution_id,
    start_time: item.start_time,
    end_time: item.end_time,
    error_message: item.error_message,
  }))
  
  const html = buildQtReportHtml({
    title: 'Qt批量执行报告',
    projectName: detailData.value.project_name,
    executionMode: detailData.value.execution_mode || 'traditional',
    items,
  })
  
  const filename = `Qt批量执行报告_${detailData.value.project_name || '未命名'}_${new Date().toISOString().slice(0, 10)}.html`
  downloadReport(html, filename)
  ElMessage.success('报告已下载')
}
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

.page-title {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
  color: var(--text-primary);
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

.data-table :deep(.el-table__header th) {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  background: var(--page-bg);
}

.data-table :deep(.el-table__body td) {
  font-size: 13px;
}

.case-name {
  font-weight: 500;
  color: var(--text-primary);
}

.time-text {
  font-size: 13px;
  color: var(--text-secondary);
  font-variant-numeric: tabular-nums;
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
