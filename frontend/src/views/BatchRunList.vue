<template>
  <div class="page batch-run-list">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">
        <span class="back-arrow">←</span> 返回
      </button>
      <h1 class="page-title">全部执行记录</h1>
    </div>
    <div class="card table-card">
      <el-table :data="list" class="clean-table" stripe>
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
        <el-table-column prop="start_time" label="开始时间" width="180" />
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
        <el-table-column prop="status" label="状态" width="90">
          <template #default="{ row }">
            <span :class="['status-dot', row.status]"></span>
            {{ statusLabel(row.status) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" align="right">
          <template #default="{ row }">
            <router-link :to="`/batch-runs/${row.id}`" class="link">查看报告</router-link>
          </template>
        </el-table-column>
      </el-table>
      <div v-if="list.length === 0" class="empty-tip">暂无全部执行记录</div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getBatchRuns } from '@/api/batchRuns'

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
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 20px;
}
.back-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px 10px;
  font-size: 13px;
  color: var(--text-secondary);
  background: none;
  border: none;
  border-radius: 6px;
  cursor: pointer;
}
.back-btn:hover {
  color: var(--primary);
  background: var(--hover-bg);
}
.back-arrow { font-size: 14px; }
.page-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
}
.card {
  background: #fff;
  border-radius: 8px;
  border: 1px solid var(--border);
  overflow: hidden;
}
.table-card { padding: 0; }
.clean-table :deep(.el-table__header th) {
  background: #f8fafc;
  color: var(--text-secondary);
  font-size: 12px;
  font-weight: 500;
}
.clean-table :deep(.el-table__body td) { font-size: 13px; }
.status-dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  margin-right: 6px;
  vertical-align: middle;
}
.status-dot.running { background: #eab308; }
.status-dot.completed { background: #22c55e; }
.status-dot.cancelled { background: #94a3b8; }
.num.passed { color: #16a34a; font-weight: 500; }
.num.failed { color: #dc2626; font-weight: 500; }
.link {
  font-size: 13px;
  color: var(--primary);
  text-decoration: none;
}
.link:hover { text-decoration: underline; }
.empty-tip {
  padding: 32px;
  text-align: center;
  color: var(--text-secondary);
  font-size: 13px;
}
</style>
