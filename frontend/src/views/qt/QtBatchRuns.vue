<template>
  <div class="page qt-batch-runs">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">← 返回</button>
      <h1 class="page-title">Qt 批量执行记录</h1>
    </div>

    <div class="card table-card">
      <el-table :data="list" class="data-table" stripe>
        <el-table-column prop="project_name" label="项目名称" min-width="140" show-overflow-tooltip />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <span :class="['status-badge', 'status-' + (row.status || '')]">{{ statusText(row.status) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="策略" width="100">
          <template #default="{ row }">
            {{ row.strategy === 'stop' ? '错误终止' : '跳过错误' }}
          </template>
        </el-table-column>
        <el-table-column label="执行类型" width="100">
          <template #default="{ row }">
            <span :class="['mode-badge', row.execution_mode === 'ai' ? 'mode-ai' : 'mode-traditional']">
              {{ row.execution_mode === 'ai' ? 'AI执行' : '传统执行' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="结果" width="120">
          <template #default="{ row }">
            <span class="result-count">
              <span class="passed">{{ row.passed_count }}</span> /
              <span class="failed">{{ row.failed_count }}</span> /
              {{ row.total_count }}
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
        <el-table-column label="操作" width="120" align="right">
          <template #default="{ row }">
            <router-link :to="reportLink(row)" class="link">查看报告</router-link>
          </template>
        </el-table-column>
        <template #empty>
          <div class="empty-state"><p class="empty-text">暂无批量执行记录</p></div>
        </template>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getQtBatchRuns } from '@/api/qt'
import { formatDateTime } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const list = ref([])

const projectId = computed(() => route.params.projectId || '')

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
.page-head { align-items: center; gap: 12px; }
.table-card { padding: 0; }
.data-table :deep(.el-table__header th) { font-size: 12px; font-weight: 600; color: var(--el-text-color-secondary); }
.data-table :deep(.el-table__body td) { font-size: 13px; }

.status-badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: 500; }
.status-badge.status-running { background: var(--el-color-warning-light-8); color: var(--el-color-warning); }
.status-badge.status-completed { background: var(--el-color-success-light-8); color: var(--el-color-success); }
.status-badge.status-cancelled { background: var(--el-fill-color-light); color: var(--el-text-color-secondary); }

.mode-badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; }
.mode-traditional { background: var(--el-fill-color); color: var(--el-text-color-secondary); }
.mode-ai { background: #f5f3ff; color: #6d28d9; }

.result-count { font-size: 12px; }
.result-count .passed { color: var(--el-color-success); }
.result-count .failed { color: var(--el-color-danger); }

.empty-state { padding: 48px; text-align: center; }
.empty-text { margin: 0; font-size: 14px; color: var(--el-text-color-secondary); }

.link { color: var(--el-color-primary); text-decoration: none; font-size: 13px; }
.link:hover { text-decoration: underline; }
</style>
