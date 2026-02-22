<template>
  <div class="page statistics-page">
    <div class="page-header">
      <h1 class="page-title">统计看板</h1>
      <span class="page-subtitle">测试数据概览</span>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon stat-total">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ stats.total_test_cases }}</span>
          <span class="stat-label">测试用例</span>
        </div>
      </div>
      
      <div class="stat-card">
        <div class="stat-icon stat-exec">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polygon points="5 3 19 12 5 21 5 3"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ stats.total_executions }}</span>
          <span class="stat-label">执行次数</span>
        </div>
      </div>
      
      <div class="stat-card">
        <div class="stat-icon stat-success">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="20 6 9 17 4 12"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ stats.success_rate }}%</span>
          <span class="stat-label">通过率</span>
        </div>
      </div>
      
      <div class="stat-card">
        <div class="stat-icon stat-time">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"/>
            <polyline points="12 6 12 12 16 14"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ formatDuration(stats.average_duration) }}</span>
          <span class="stat-label">平均时长</span>
        </div>
      </div>
    </div>

    <!-- 分类统计 -->
    <div class="platform-stats" v-if="stats.web_stats || stats.qt_stats">
      <div class="platform-card web">
        <div class="platform-header">
          <h3>Web 项目</h3>
          <span class="platform-badge">浏览器自动化</span>
        </div>
        <div class="platform-body">
          <div class="platform-stat">
            <span class="label">项目数</span>
            <span class="value">{{ stats.web_stats?.projects || 0 }}</span>
          </div>
          <div class="platform-stat">
            <span class="label">用例数</span>
            <span class="value">{{ stats.web_stats?.test_cases || 0 }}</span>
          </div>
          <div class="platform-stat">
            <span class="label">执行次数</span>
            <span class="value">{{ stats.web_stats?.executions || 0 }}</span>
          </div>
          <div class="platform-stat">
            <span class="label">通过/失败</span>
            <span class="value">
              <span class="passed">{{ stats.web_stats?.passed || 0 }}</span>
              /
              <span class="failed">{{ stats.web_stats?.failed || 0 }}</span>
            </span>
          </div>
        </div>
      </div>
      
      <div class="platform-card qt">
        <div class="platform-header">
          <h3>Qt 项目</h3>
          <span class="platform-badge">桌面自动化</span>
        </div>
        <div class="platform-body">
          <div class="platform-stat">
            <span class="label">项目数</span>
            <span class="value">{{ stats.qt_stats?.projects || 0 }}</span>
          </div>
          <div class="platform-stat">
            <span class="label">用例数</span>
            <span class="value">{{ stats.qt_stats?.test_cases || 0 }}</span>
          </div>
          <div class="platform-stat">
            <span class="label">执行次数</span>
            <span class="value">{{ stats.qt_stats?.executions || 0 }}</span>
          </div>
          <div class="platform-stat">
            <span class="label">通过/失败</span>
            <span class="value">
              <span class="passed">{{ stats.qt_stats?.passed || 0 }}</span>
              /
              <span class="failed">{{ stats.qt_stats?.failed || 0 }}</span>
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- 详细统计 -->
    <div class="detail-grid">
      <!-- 项目统计 -->
      <div class="card detail-card">
        <div class="card-header">
          <h3>项目分布</h3>
        </div>
        <div class="card-body">
          <div v-if="stats.project_stats && stats.project_stats.length > 0" class="project-list">
            <div 
              v-for="project in stats.project_stats" 
              :key="project.project_id" 
              class="project-item"
            >
              <span class="project-name">
                {{ project.project_name }}
                <span :class="['type-badge', project.type]">{{ project.type === 'qt' ? 'Qt' : 'Web' }}</span>
              </span>
              <span class="project-count">{{ project.testcase_count }} 用例</span>
            </div>
          </div>
          <div v-else class="empty-state">
            <span>暂无项目数据</span>
          </div>
        </div>
      </div>
      
      <!-- 执行统计 -->
      <div class="card detail-card">
        <div class="card-header">
          <h3>执行统计</h3>
        </div>
        <div class="card-body">
          <div class="exec-stats">
            <div class="exec-item passed">
              <span class="exec-label">通过</span>
              <span class="exec-value">{{ stats.passed_executions }}</span>
            </div>
            <div class="exec-item failed">
              <span class="exec-label">失败</span>
              <span class="exec-value">{{ stats.failed_executions }}</span>
            </div>
            <div class="exec-item batch">
              <span class="exec-label">批量执行</span>
              <span class="exec-value">{{ stats.total_batch_runs }}</span>
            </div>
            <div class="exec-item completed">
              <span class="exec-label">已完成</span>
              <span class="exec-value">{{ stats.completed_batch_runs }}</span>
            </div>
          </div>
        </div>
      </div>
      
      <!-- 最近执行 -->
      <div class="card detail-card full-width">
        <div class="card-header">
          <h3>最近执行</h3>
        </div>
        <div class="card-body">
          <div v-if="stats.recent_executions && stats.recent_executions.length > 0" class="recent-list">
            <div 
              v-for="exec in stats.recent_executions" 
              :key="exec.id" 
              class="recent-item"
              @click="goToExecution(exec.id, exec.type)"
            >
              <span :class="['recent-status', exec.status]">{{ statusLabel(exec.status) }}</span>
              <span class="recent-mode">{{ exec.execution_mode === 'ai' ? 'AI' : '传统' }}</span>
              <span :class="['recent-type', exec.type]">{{ exec.type === 'qt' ? 'Qt' : 'Web' }}</span>
              <span class="recent-time">{{ formatDateTime(exec.start_time) }}</span>
              <span v-if="exec.error_message" class="recent-error" :title="exec.error_message">
                {{ truncate(exec.error_message, 50) }}
              </span>
            </div>
          </div>
          <div v-else class="empty-state">
            <span>暂无执行记录</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getStatistics } from '@/api/statistics'
import { formatDateTime } from '@/utils/format'

const router = useRouter()
const stats = ref({
  total_test_cases: 0,
  total_executions: 0,
  passed_executions: 0,
  failed_executions: 0,
  success_rate: 0,
  average_duration: 0,
  project_stats: [],
  recent_executions: [],
  total_batch_runs: 0,
  completed_batch_runs: 0,
  web_stats: null,
  qt_stats: null
})

async function loadStats() {
  try {
    const res = await getStatistics()
    stats.value = res.data?.data || res.data || stats.value
  } catch (error) {
    console.error('Failed to load statistics:', error)
  }
}

function formatDuration(seconds) {
  if (!seconds || seconds <= 0) return '0s'
  if (seconds < 60) return `${Math.round(seconds)}s`
  const minutes = Math.floor(seconds / 60)
  const remainingSeconds = Math.round(seconds % 60)
  return remainingSeconds > 0 ? `${minutes}m ${remainingSeconds}s` : `${minutes}m`
}

function statusLabel(status) {
  const map = {
    passed: '通过',
    failed: '失败',
    running: '运行中',
    pending: '等待',
    cancelled: '已取消'
  }
  return map[status] || status
}

function truncate(str, length) {
  if (!str) return ''
  return str.length > length ? str.substring(0, length) + '...' : str
}

function goToExecution(id, type) {
  if (type === 'qt') {
    router.push(`/qt/executions/${id}`)
  } else {
    router.push(`/executions/${id}`)
  }
}

onMounted(() => {
  loadStats()
})
</script>

<style scoped>
.statistics-page {
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 24px;
}

.page-title {
  margin: 0 0 4px 0;
  font-size: 24px;
  font-weight: 600;
  color: var(--text-primary, #1f2937);
}

.page-subtitle {
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  background: var(--card-bg, #fff);
  border-radius: 12px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-icon.stat-total {
  background: rgba(59, 130, 246, 0.1);
  color: #3b82f6;
}

.stat-icon.stat-exec {
  background: rgba(16, 185, 129, 0.1);
  color: #10b981;
}

.stat-icon.stat-success {
  background: rgba(245, 158, 11, 0.1);
  color: #f59e0b;
}

.stat-icon.stat-time {
  background: rgba(239, 68, 68, 0.1);
  color: #ef4444;
}

.stat-content {
  display: flex;
  flex-direction: column;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--text-primary, #1f2937);
}

.stat-label {
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.detail-card {
  background: var(--card-bg, #fff);
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.detail-card.full-width {
  grid-column: span 2;
}

.card-header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--border, #e5e7eb);
}

.card-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary, #1f2937);
}

.card-body {
  padding: 16px 20px;
}

.project-list, .recent-list {
  max-height: 240px;
  overflow-y: auto;
}

.project-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid var(--border, #e5e7eb);
}

.project-item:last-child {
  border-bottom: none;
}

.project-name {
  font-weight: 500;
  color: var(--text-primary, #1f2937);
}

.project-count {
  color: var(--text-secondary, #6b7280);
  font-size: 14px;
}

.exec-stats {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.exec-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-radius: 8px;
  background: var(--bg-secondary, #f9fafb);
}

.exec-item.passed {
  background: rgba(16, 185, 129, 0.1);
}

.exec-item.failed {
  background: rgba(239, 68, 68, 0.1);
}

.exec-label {
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
}

.exec-value {
  font-weight: 600;
  color: var(--text-primary, #1f2937);
}

.recent-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid var(--border, #e5e7eb);
  cursor: pointer;
  transition: background 0.2s;
}

.recent-item:hover {
  background: var(--bg-secondary, #f9fafb);
  margin: 0 -20px;
  padding: 12px 20px;
}

.recent-item:last-child {
  border-bottom: none;
}

.recent-status {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.recent-status.passed {
  background: rgba(16, 185, 129, 0.1);
  color: #10b981;
}

.recent-status.failed {
  background: rgba(239, 68, 68, 0.1);
  color: #ef4444;
}

.recent-status.running {
  background: rgba(59, 130, 246, 0.1);
  color: #3b82f6;
}

.recent-mode {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  background: var(--bg-secondary, #f3f4f6);
  color: var(--text-secondary, #6b7280);
}

.recent-time {
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
}

.recent-error {
  flex: 1;
  font-size: 12px;
  color: #ef4444;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.empty-state {
  text-align: center;
  padding: 40px 20px;
  color: var(--text-secondary, #6b7280);
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  
  .detail-grid {
    grid-template-columns: 1fr;
  }
  
  .detail-card.full-width {
    grid-column: span 1;
  }
  
  .platform-stats {
    grid-template-columns: 1fr;
  }
}

/* 分类统计卡片 */
.platform-stats {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.platform-card {
  background: var(--card-bg, #fff);
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.platform-card.web {
  border-left: 4px solid #3b82f6;
}

.platform-card.qt {
  border-left: 4px solid #8b5cf6;
}

.platform-header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--border, #e5e7eb);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.platform-header h3 {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
}

.platform-badge {
  font-size: 12px;
  color: var(--text-secondary, #6b7280);
  background: var(--bg-secondary, #f3f4f6);
  padding: 2px 8px;
  border-radius: 4px;
}

.platform-body {
  padding: 16px 20px;
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.platform-stat {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.platform-stat .label {
  font-size: 12px;
  color: var(--text-secondary, #6b7280);
}

.platform-stat .value {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary, #1f2937);
}

.platform-stat .passed {
  color: #10b981;
}

.platform-stat .failed {
  color: #ef4444;
}

/* 类型标签 */
.type-badge {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 500;
  margin-left: 8px;
}

.type-badge.web {
  background: rgba(59, 130, 246, 0.1);
  color: #3b82f6;
}

.type-badge.qt {
  background: rgba(139, 92, 246, 0.1);
  color: #8b5cf6;
}

/* 执行记录类型标签 */
.recent-type {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.recent-type.web {
  background: rgba(59, 130, 246, 0.1);
  color: #3b82f6;
}

.recent-type.qt {
  background: rgba(139, 92, 246, 0.1);
  color: #8b5cf6;
}
</style>
