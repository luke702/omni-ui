<template>
  <div class="page qt-execution-list">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <button type="button" class="back-btn" @click="goBack">
          <span class="back-icon">←</span>
          <span>返回</span>
        </button>
        <div class="header-title">
          <h1 class="page-title">Qt 执行记录</h1>
          <span v-if="filterTestcaseName" class="page-subtitle">{{ filterTestcaseName }}</span>
        </div>
      </div>
      <div v-if="filterTestcaseId" class="header-right">
        <el-button type="primary" plain size="small" @click="clearFilter">显示全部</el-button>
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
          <span class="stat-label">全部执行</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon stat-passed">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ passedCount }}</span>
          <span class="stat-label">通过</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon stat-failed">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ failedCount }}</span>
          <span class="stat-label">失败</span>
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
          placeholder="搜索用例名称..."
        />
      </div>
    </div>

    <!-- 表格卡片 -->
    <div class="card table-card">
      <el-table :data="filteredList" class="data-table" stripe>
        <el-table-column prop="testcase_name" label="用例名称" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="case-name-cell">{{ row.testcase_name || '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100" align="center">
          <template #default="{ row }">
            <span :class="['status-badge', 'status-' + (row.status || '')]">
              {{ statusText(row.status) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="执行模式" width="100" align="center">
          <template #default="{ row }">
            <span :class="['mode-badge', row.execution_mode === 'ai' ? 'mode-ai' : 'mode-traditional']">
              {{ row.execution_mode === 'ai' ? 'AI执行' : '传统执行' }}
            </span>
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
        <el-table-column prop="error_message" label="错误信息" min-width="120" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.error_message" class="error-text">{{ row.error_message }}</span>
            <span v-else class="muted-text">—</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" align="center">
          <template #default="{ row }">
            <router-link :to="`/qt/executions/${row.id}`" class="action-link">
              <svg class="action-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/>
                <path d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"/>
              </svg>
              详情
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
            <p class="empty-text">暂无执行记录</p>
            <p class="empty-hint">执行Qt测试用例后，记录将显示在这里</p>
          </div>
        </template>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getQtExecutions } from '@/api/qt'

const route = useRoute()
const router = useRouter()
const list = ref([])
const searchKeyword = ref('')

const filterTestcaseId = computed(() => route.query.qt_testcase_id || '')
const filterTestcaseName = computed(() => route.query.testcase_name || '')

// 过滤列表
const filteredList = computed(() => {
  if (!searchKeyword.value.trim()) return list.value
  const keyword = searchKeyword.value.toLowerCase()
  return list.value.filter(item => 
    (item.testcase_name || '').toLowerCase().includes(keyword)
  )
})

// 统计数据
const passedCount = computed(() => list.value.filter(item => item.status === 'passed').length)
const failedCount = computed(() => list.value.filter(item => item.status === 'failed').length)
const runningCount = computed(() => list.value.filter(item => item.status === 'running' || item.status === 'pending').length)

onMounted(async () => {
  await loadExecutions()
})

async function loadExecutions() {
  const params = filterTestcaseId.value ? { qt_testcase_id: filterTestcaseId.value } : {}
  const res = await getQtExecutions(params)
  list.value = res.data?.data ?? res.data ?? []
}

function goBack() {
  router.back()
}

function clearFilter() {
  router.push('/qt/executions')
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

.header-title {
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.page-title {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
  color: var(--text-primary);
}

.page-subtitle {
  font-size: 14px;
  color: var(--text-secondary);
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

.stat-icon.stat-passed {
  background: var(--success-bg);
  color: var(--success);
}

.stat-icon.stat-failed {
  background: var(--danger-bg);
  color: var(--danger);
}

.stat-icon.stat-running {
  background: var(--warning-bg);
  color: var(--warning);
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

.case-name-cell {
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

.status-badge.status-running {
  background: var(--warning-bg);
  color: var(--warning);
}

.status-badge.status-pending,
.status-badge.status-cancelled {
  background: var(--hover-bg);
  color: var(--text-secondary);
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
  
  .header-title {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
}
</style>
