<template>
  <div class="page qt-batch-run-detail">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">← 返回</button>
      <h1 class="page-title">Qt 批量执行报告</h1>
      <div class="head-actions">
        <el-button type="success" plain @click="exportReport" v-if="!loading">
          <span class="btn-icon">↓</span> 导出报告
        </el-button>
      </div>
    </div>

    <div v-if="loading" class="loading-state">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>加载中...</span>
    </div>

    <template v-else-if="detailData.id">
      <!-- 摘要卡片 -->
      <div class="summary-card">
        <div class="summary-header">
          <div class="project-info">
            <span class="label">项目</span>
            <span class="value">{{ detailData.project_name || '—' }}</span>
          </div>
          <div class="mode-info">
            <span class="label">执行类型</span>
            <span :class="['mode-badge', detailData.execution_mode === 'ai' ? 'mode-ai' : 'mode-traditional']">
              {{ detailData.execution_mode === 'ai' ? 'AI执行' : '传统执行' }}
            </span>
          </div>
          <div class="time-info">
            <span class="label">生成时间</span>
            <span class="value">{{ formatTime(detailData.created_at) }}</span>
          </div>
        </div>
        <div class="summary-stats">
          <div class="stat-item total">
            <span class="stat-num">{{ detailData.total_count }}</span>
            <span class="stat-label">总用例数</span>
          </div>
          <div class="stat-item passed">
            <span class="stat-num">{{ detailData.passed_count }}</span>
            <span class="stat-label">通过</span>
          </div>
          <div class="stat-item failed">
            <span class="stat-num">{{ detailData.failed_count }}</span>
            <span class="stat-label">失败</span>
          </div>
          <div class="stat-item info">
            <span class="stat-num">{{ detailData.strategy === 'stop' ? '错误终止' : '跳过错误' }}</span>
            <span class="stat-label">执行策略</span>
          </div>
        </div>
      </div>

      <!-- 执行明细表格 -->
      <div class="card table-card">
        <div class="card-header">
          <h3 class="card-title">执行明细</h3>
        </div>
        <el-table :data="detailItems" class="data-table" stripe>
          <el-table-column type="index" label="序号" width="60" align="center" />
          <el-table-column prop="testcase_name" label="用例名称" min-width="180" show-overflow-tooltip />
          <el-table-column label="状态" width="100" align="center">
            <template #default="{ row }">
              <span :class="['status-badge', 'status-' + (row.status || '')]">{{ statusText(row.status) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="开始时间" width="180">
            <template #default="{ row }">
              {{ formatTime(row.start_time) }}
            </template>
          </el-table-column>
          <el-table-column label="结束时间" width="180">
            <template #default="{ row }">
              {{ formatTime(row.end_time) }}
            </template>
          </el-table-column>
          <el-table-column label="错误信息" min-width="200" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="error-text">{{ row.error_message || '—' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100" align="center">
            <template #default="{ row }">
              <router-link v-if="row.execution_id" :to="`/qt/executions/${row.execution_id}`" class="link">
                查看详情
              </router-link>
              <span v-else class="muted">—</span>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </template>

    <div v-else class="empty-state">
      <p>未找到报告数据</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getQtBatchRun } from '@/api/qt'
import { buildQtReportHtml, downloadReport } from '@/utils/executionReport'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const detailData = ref({})
const detailItems = ref([])

onMounted(async () => {
  await loadDetail()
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
    detailItems.value = data.items || []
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
.page-head {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.head-actions {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 10px;
}

.btn-icon {
  margin-right: 4px;
}

.loading-state {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 80px 0;
  color: var(--el-text-color-secondary);
  font-size: 14px;
}

/* 摘要卡片 */
.summary-card {
  background: linear-gradient(135deg, #1e3a5f 0%, #2d5a87 100%);
  border-radius: 12px;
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

.project-info .label,
.time-info .label,
.mode-info .label {
  font-size: 12px;
  opacity: 0.7;
  display: block;
  margin-bottom: 4px;
}

.project-info .value,
.time-info .value {
  font-size: 16px;
  font-weight: 600;
}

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
  background: #a855f7;
  color: #fff;
}

.summary-stats {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.stat-item {
  background: rgba(255, 255, 255, 0.15);
  border-radius: 8px;
  padding: 12px 20px;
  min-width: 100px;
  text-align: center;
}

.stat-num {
  display: block;
  font-size: 24px;
  font-weight: 700;
}

.stat-label {
  font-size: 12px;
  opacity: 0.8;
}

.stat-item.passed .stat-num { color: #86efac; }
.stat-item.failed .stat-num { color: #fca5a5; }

/* 表格卡片 */
.table-card {
  padding: 0;
}

.card-header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.card-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
}

.data-table :deep(.el-table__header th) {
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color-light);
}

.data-table :deep(.el-table__body td) {
  font-size: 13px;
}

/* 状态标签 */
.status-badge {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.status-badge.status-passed {
  background: #dcfce7;
  color: #166534;
}

.status-badge.status-failed {
  background: #fee2e2;
  color: #991b1b;
}

.status-badge.status-running,
.status-badge.status-pending {
  background: #fef9c3;
  color: #854d0e;
}

.status-badge.status-cancelled {
  background: #f1f5f9;
  color: #475569;
}

.error-text {
  color: var(--el-color-danger);
  font-size: 12px;
}

.link {
  color: var(--el-color-primary);
  text-decoration: none;
  font-size: 13px;
}

.link:hover {
  text-decoration: underline;
}

.muted {
  color: var(--el-text-color-placeholder);
}

.empty-state {
  text-align: center;
  padding: 80px 0;
  color: var(--el-text-color-secondary);
}

@media (max-width: 640px) {
  .summary-stats {
    gap: 10px;
  }
  
  .stat-item {
    padding: 10px 14px;
    min-width: 80px;
  }
  
  .stat-num {
    font-size: 20px;
  }
}
</style>
