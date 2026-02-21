<template>
  <div class="page qt-batch-runs">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <button type="button" class="back-btn" @click="goBack">
          <span class="back-icon">←</span>
          <span>返回</span>
        </button>
        <div class="header-title">
          <h1 class="page-title">Qt 批量执行记录</h1>
        </div>
      </div>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-row">
      <div class="stat-card">
        <div class="stat-icon stat-total">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>
            <line x1="9" y1="9" x2="15" y2="9"/>
            <line x1="9" y1="15" x2="15" y2="15"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ list.length }}</span>
          <span class="stat-label">批量执行</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon stat-completed">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ completedCount }}</span>
          <span class="stat-label">已完成</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon stat-running">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ runningCount }}</span>
          <span class="stat-label">运行中</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon stat-passed">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M14.828 14.828a4 4 0 01-5.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ totalPassedCount }}</span>
          <span class="stat-label">总通过</span>
        </div>
      </div>
    </div>

    <!-- 搜索栏 -->
    <div class="search-bar">
      <div class="search-input-wrap">
        <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="11" cy="11" r="8"/>
          <path d="M21 21l-4.35-4.35"/>
        </svg>
        <input
          v-model="searchKeyword"
          type="text"
          class="search-input"
          placeholder="搜索项目名称..."
        />
      </div>
    </div>

    <!-- 表格卡片 -->
    <div class="card table-card">
      <el-table :data="filteredList" class="data-table" stripe>
        <el-table-column prop="project_name" label="项目名称" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="project-name-cell">{{ row.project_name || '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <span :class="['status-badge', 'status-' + (row.status || '')]">
              {{ statusText(row.status) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="策略" width="100" align="center">
          <template #default="{ row }">
            <span :class="['strategy-badge', row.strategy === 'skip' ? 'strategy-skip' : 'strategy-stop']">
              {{ row.strategy === 'stop' ? '错误终止' : '跳过错误' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="执行类型" width="100" align="center">
          <template #default="{ row }">
            <span :class="['mode-badge', row.execution_mode === 'ai' ? 'mode-ai' : 'mode-traditional']">
              {{ row.execution_mode === 'ai' ? 'AI执行' : '传统执行' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="结果统计" width="140" align="center">
          <template #default="{ row }">
            <div class="result-counts">
              <span class="count-total">{{ row.total_count ?? 0 }}</span>
              <span class="count-sep">/</span>
              <span class="count-passed">{{ row.passed_count ?? 0 }}</span>
              <span class="count-sep">/</span>
              <span class="count-failed">{{ row.failed_count ?? 0 }}</span>
            </div>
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
        <el-table-column label="操作" width="120" align="center">
          <template #default="{ row }">
            <router-link :to="reportLink(row)" class="action-link">
              <svg class="action-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
              </svg>
              查看报告
            </router-link>
          </template>
        </el-table-column>
        <template #empty>
          <div class="empty-state">
            <svg class="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>
              <line x1="9" y1="9" x2="15" y2="9"/>
              <line x1="9" y1="15" x2="15" y2="15"/>
            </svg>
            <p class="empty-text">暂无批量执行记录</p>
            <p class="empty-hint">批量执行Qt测试用例后，记录将显示在这里</p>
          </div>
        </template>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getQtBatchRuns } from '@/api/qt'

const route = useRoute()
const router = useRouter()
const list = ref([])
const searchKeyword = ref('')

const projectId = computed(() => route.params.projectId || '')

// 过滤列表
const filteredList = computed(() => {
  if (!searchKeyword.value.trim()) return list.value
  const keyword = searchKeyword.value.toLowerCase()
  return list.value.filter(item => 
    (item.project_name || '').toLowerCase().includes(keyword)
  )
})

// 统计数据
const completedCount = computed(() => list.value.filter(item => item.status === 'completed').length)
const runningCount = computed(() => list.value.filter(item => item.status === 'running').length)
const totalPassedCount = computed(() => list.value.reduce((sum, item) => sum + (item.passed_count || 0), 0))

onMounted(async () => {
  await loadList()
})

async function loadList() {
  const params = projectId.value ? { qt_project_id: projectId.value } : {}
  const res = await getQtBatchRuns(params)
  const raw = res.data?.data ?? res.data ?? []
  list.value = raw.map(r => ({
    ...r,
    start_time: r.start_time || '—',
    end_time: r.end_time || '—',
  }))
}

function goBack() {
  router.back()
}

function statusText(s) {
  const map = { pending: '等待', running: '运行中', completed: '已完成', cancelled: '已取消' }
  return map[s] || s || '—'
}

function reportLink(row) {
  return `/qt/batch-runs/${row.id}`
}

function formatTime(t) {
  if (!t || t === '—') return '—'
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
</script>

<style scoped>
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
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

/* 统计卡片 */
.stats-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px 20px;
  background: var(--card-bg);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  transition: box-shadow 0.2s ease;
}

.stat-card:hover {
  box-shadow: var(--shadow-sm);
}

.stat-icon {
  width: 44px;
  height: 44px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-icon svg {
  width: 22px;
  height: 22px;
}

.stat-icon.stat-total {
  background: var(--primary-bg);
  color: var(--primary);
}

.stat-icon.stat-completed {
  background: var(--success-bg);
  color: var(--success);
}

.stat-icon.stat-running {
  background: var(--warning-bg);
  color: var(--warning);
}

.stat-icon.stat-passed {
  background: #ecfdf5;
  color: #10b981;
}

.stat-content {
  display: flex;
  flex-direction: column;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 2px;
}

/* 搜索栏 */
.search-bar {
  margin-bottom: 16px;
}

.search-input-wrap {
  position: relative;
  max-width: 320px;
}

.search-icon {
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  width: 18px;
  height: 18px;
  color: var(--text-tertiary);
}

.search-input {
  width: 100%;
  padding: 10px 12px 10px 40px;
  font-size: 14px;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--card-bg);
  color: var(--text-primary);
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.search-input:focus {
  outline: none;
  border-color: var(--primary);
  box-shadow: 0 0 0 3px var(--primary-bg);
}

.search-input::placeholder {
  color: var(--text-tertiary);
}

/* 表格 */
.table-card {
  padding: 0;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  overflow: hidden;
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

.project-name-cell {
  font-weight: 500;
  color: var(--text-primary);
}

.time-text {
  font-size: 13px;
  color: var(--text-secondary);
  font-variant-numeric: tabular-nums;
}

/* 结果统计 */
.result-counts {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 2px;
  font-size: 13px;
  font-variant-numeric: tabular-nums;
}

.count-total {
  color: var(--text-secondary);
}

.count-sep {
  color: var(--text-tertiary);
  margin: 0 2px;
}

.count-passed {
  color: var(--success);
  font-weight: 600;
}

.count-failed {
  color: var(--danger);
  font-weight: 600;
}

/* 策略标签 */
.strategy-badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.strategy-skip {
  background: #ecfdf5;
  color: #059669;
}

.strategy-stop {
  background: #fef3c7;
  color: #d97706;
}

/* 执行模式标签 */
.mode-badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.mode-traditional {
  background: var(--hover-bg);
  color: var(--text-secondary);
}

.mode-ai {
  background: #f5f3ff;
  color: #6d28d9;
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

.status-badge.status-running {
  background: var(--warning-bg);
  color: var(--warning);
}

.status-badge.status-completed {
  background: var(--success-bg);
  color: var(--success);
}

.status-badge.status-cancelled {
  background: var(--hover-bg);
  color: var(--text-secondary);
}

/* 操作链接 */
.action-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px 12px;
  font-size: 13px;
  color: var(--primary);
  text-decoration: none;
  border-radius: var(--radius-sm);
  transition: background 0.15s ease;
}

.action-link:hover {
  background: var(--primary-bg);
}

.action-icon {
  width: 14px;
  height: 14px;
}

/* 空状态 */
.empty-state {
  padding: 60px 24px;
  text-align: center;
}

.empty-icon {
  width: 56px;
  height: 56px;
  color: var(--text-tertiary);
  margin-bottom: 16px;
}

.empty-text {
  margin: 0 0 4px;
  font-size: 15px;
  font-weight: 500;
  color: var(--text-primary);
}

.empty-hint {
  margin: 0;
  font-size: 13px;
  color: var(--text-tertiary);
}

/* 响应式 */
@media (max-width: 900px) {
  .stats-row {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 600px) {
  .stats-row {
    grid-template-columns: 1fr;
  }
}
</style>
