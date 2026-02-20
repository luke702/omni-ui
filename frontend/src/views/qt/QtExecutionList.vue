<template>
  <div class="page qt-execution-list">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">← 返回</button>
      <h1 class="page-title">
        Qt 执行记录
        <span v-if="filterTestcaseName" class="filter-hint">· {{ filterTestcaseName }}</span>
      </h1>
      <div v-if="filterTestcaseId" class="head-actions">
        <el-button type="primary" link size="small" @click="clearFilter">显示全部</el-button>
      </div>
    </div>

    <div class="card table-card">
      <el-table :data="list" class="data-table" stripe>
        <el-table-column prop="testcase_name" label="用例名称" min-width="160" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <span :class="['status-badge', 'status-' + (row.status || '')]">{{ statusText(row.status) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="执行模式" width="100">
          <template #default="{ row }">
            <span :class="['mode-badge', row.execution_mode === 'ai' ? 'mode-ai' : 'mode-traditional']">
              {{ row.execution_mode === 'ai' ? 'AI执行' : '传统执行' }}
            </span>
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
        <el-table-column prop="error_message" label="错误信息" min-width="120" show-overflow-tooltip />
        <el-table-column label="操作" width="100" align="right">
          <template #default="{ row }">
            <router-link :to="`/qt/executions/${row.id}`" class="link">详情</router-link>
          </template>
        </el-table-column>
        <template #empty>
          <div class="empty-state"><p class="empty-text">暂无执行记录</p></div>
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

const filterTestcaseId = computed(() => route.query.qt_testcase_id || '')
const filterTestcaseName = computed(() => route.query.testcase_name || '')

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
.page-head { align-items: center; gap: 12px; }
.filter-hint { font-size: 14px; font-weight: 400; color: var(--el-text-color-secondary); }
.table-card { padding: 0; }
.data-table :deep(.el-table__header th) { font-size: 12px; font-weight: 600; color: var(--text-secondary); }
.data-table :deep(.el-table__body td) { font-size: 13px; }
.status-badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: 500; }
.status-badge.status-passed { background: var(--success-bg); color: var(--success); }
.status-badge.status-failed { background: var(--danger-bg); color: var(--danger); }
.status-badge.status-running { background: var(--warning-bg); color: var(--warning); }
.status-badge.status-pending, .status-badge.status-cancelled { background: var(--hover-bg); color: var(--text-secondary); }
.mode-badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; }
.mode-traditional { background: var(--el-fill-color); color: var(--el-text-color-secondary); }
.mode-ai { background: #f5f3ff; color: #6d28d9; }
.empty-state { padding: 48px; text-align: center; }
.empty-text { margin: 0; font-size: 14px; color: var(--text-secondary); }
</style>
