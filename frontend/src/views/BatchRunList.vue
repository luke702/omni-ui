<template>
  <div class="page batch-run-list">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">← 返回</button>
      <h1 class="page-title">全部执行记录</h1>
    </div>
    <div class="card table-card">
      <el-table :data="list" class="data-table" stripe>
        <el-table-column prop="project_name" label="项目" min-width="160" show-overflow-tooltip />
        <el-table-column prop="strategy" label="执行策略" width="100">
          <template #default="{ row }">
            {{ strategyLabel(row.strategy) }}
          </template>
        </el-table-column>
        <el-table-column prop="execution_mode" label="执行类型" width="100">
          <template #default="{ row }">
            {{ executionModeLabel(row.execution_mode) }}
          </template>
        </el-table-column>
        <el-table-column prop="start_time" label="开始时间" width="180" :formatter="(row, col, val) => formatDateTime(val)" />
        <el-table-column prop="total_count" label="总数" width="70" align="center" />
        <el-table-column prop="passed_count" label="通过" width="70" align="center">
          <template #default="{ row }">
            <span class="num passed">{{ row.passed_count ?? 0 }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="failed_count" label="失败" width="70" align="center">
          <template #default="{ row }">
            <span class="num failed">{{ row.failed_count ?? 0 }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="96">
          <template #default="{ row }">
            <span :class="['status-badge', 'status-' + (row.status || '')]">{{ statusLabel(row.status) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" align="right">
          <template #default="{ row }">
            <router-link :to="`/batch-runs/${row.id}`" class="link">查看报告</router-link>
          </template>
        </el-table-column>
        <template #empty>
          <div class="empty-state">
            <p class="empty-text">暂无全部执行记录</p>
          </div>
        </template>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getBatchRuns } from '@/api/batchRuns'
import { formatDateTime } from '@/utils/format'

const router = useRouter()
const list = ref([])

function goBack() {
  router.push('/projects')
}

function strategyLabel(s) {
  return s === 'skip' ? '跳过错误' : '错误终止'
}

function executionModeLabel(mode) {
  return mode === 'ai' ? 'AI执行' : '传统执行'
}

function statusLabel(s) {
  const map = { running: '运行中', completed: '已完成', cancelled: '已取消' }
  return map[s] || s || '—'
}

onMounted(async () => {
  try {
    const res = await getBatchRuns()
    list.value = res.data?.data ?? res.data ?? []
  } catch (e) {
    list.value = []
  }
})
</script>

<style scoped>
.page-head {
  align-items: center;
  gap: 12px;
}
.table-card { padding: 0; }
.data-table :deep(.el-table__header th) {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}
.data-table :deep(.el-table__body td) { font-size: 13px; }
.status-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}
.status-badge.status-running { background: var(--warning-bg); color: var(--warning); }
.status-badge.status-completed { background: var(--success-bg); color: var(--success); }
.status-badge.status-cancelled { background: var(--hover-bg); color: var(--text-secondary); }
.num.passed { color: var(--success); font-weight: 500; }
.num.failed { color: var(--danger); font-weight: 500; }
.empty-state {
  padding: 48px 24px;
  text-align: center;
}
.empty-text {
  margin: 0;
  font-size: 14px;
  color: var(--text-secondary);
}
</style>
