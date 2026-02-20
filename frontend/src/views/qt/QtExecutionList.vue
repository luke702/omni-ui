<template>
  <div class="page qt-execution-list">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">← 返回</button>
      <h1 class="page-title">Qt 执行记录</h1>
    </div>

    <div class="card table-card">
      <el-table :data="list" class="data-table" stripe>
        <el-table-column prop="testcase_name" label="用例名称" min-width="160" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <span :class="['status-badge', 'status-' + (row.status || '')]">{{ statusText(row.status) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="start_time" label="开始时间" width="180" />
        <el-table-column prop="end_time" label="结束时间" width="180" />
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
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getQtExecutions } from '@/api/qt'

const router = useRouter()
const list = ref([])

onMounted(async () => {
  const res = await getQtExecutions()
  const raw = res.data?.data ?? res.data ?? []
  list.value = raw.map((r) => ({
    ...r,
    start_time: r.start_time || '—',
    end_time: r.end_time || '—',
  }))
})

function goBack() {
  router.back()
}

function statusText(s) {
  const map = { pending: '等待', running: '运行中', passed: '通过', failed: '失败', cancelled: '已取消' }
  return map[s] || s || '—'
}
</script>

<style scoped>
.page-head { align-items: center; gap: 12px; }
.table-card { padding: 0; }
.data-table :deep(.el-table__header th) { font-size: 12px; font-weight: 600; color: var(--text-secondary); }
.data-table :deep(.el-table__body td) { font-size: 13px; }
.status-badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: 500; }
.status-badge.status-passed { background: var(--success-bg); color: var(--success); }
.status-badge.status-failed { background: var(--danger-bg); color: var(--danger); }
.status-badge.status-running { background: var(--warning-bg); color: var(--warning); }
.status-badge.status-pending, .status-badge.status-cancelled { background: var(--hover-bg); color: var(--text-secondary); }
.empty-state { padding: 48px; text-align: center; }
.empty-text { margin: 0; font-size: 14px; color: var(--text-secondary); }
</style>
