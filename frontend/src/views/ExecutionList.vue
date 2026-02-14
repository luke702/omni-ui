<template>
  <div class="page execution-list">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">← 返回</button>
      <h1 class="page-title">执行历史{{ pageSubtitle }}</h1>
    </div>

    <div class="card table-card">
      <el-table :data="list" class="data-table" stripe>
        <el-table-column prop="testcase_name" label="用例名称" min-width="180" show-overflow-tooltip />
        <el-table-column prop="id" label="执行 ID" width="280" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <span :class="['status-badge', 'status-' + (row.status || '')]">{{ statusLabel(row.status) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="execution_mode" label="执行类型" width="100">
          <template #default="{ row }">
            {{ executionModeLabel(row.execution_mode) }}
          </template>
        </el-table-column>
        <el-table-column prop="start_time" label="开始时间" width="180" :formatter="(row, col, val) => formatDateTime(val)" />
        <el-table-column prop="end_time" label="结束时间" width="180" :formatter="(row, col, val) => formatDateTime(val)" />
        <el-table-column prop="error_message" label="错误信息" min-width="120" show-overflow-tooltip />
        <el-table-column label="操作" width="88" align="right">
          <template #default="{ row }">
            <router-link :to="`/executions/${row.id}`" class="link">详情</router-link>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getExecutions } from '@/api/executions'
import { useProjectStore } from '@/stores/project'
import { formatDateTime } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const list = ref([])
const projects = ref([])

const projectId = computed(() => route.params.projectId || '')
const projectName = computed(() => {
  if (!projectId.value) return ''
  const p = projects.value.find(x => String(x.id) === String(projectId.value))
  return p ? p.name : ''
})
const testcaseName = computed(() => (route.query.testcase_name || '').trim())
const pageSubtitle = computed(() => {
  if (testcaseName.value) return ` · ${testcaseName.value}`
  if (projectName.value) return ` · ${projectName.value}`
  return ''
})

function goBack() {
  if (projectId.value) router.push(`/projects/${projectId.value}/testcases`)
  else router.push('/projects')
}

async function loadList() {
  const params = {}
  if (projectId.value) params.project_id = projectId.value
  if (route.query.testcase_id) params.testcase_id = route.query.testcase_id
  const res = await getExecutions(params)
  list.value = res.data?.data ?? res.data ?? []
}

onMounted(async () => {
  projects.value = await projectStore.fetchList()
  await loadList()
})

watch([projectId, () => route.query.testcase_id], () => loadList())

function statusLabel(s) {
  const map = { passed: '通过', failed: '失败', running: '运行中', pending: '等待', cancelled: '已取消' }
  return map[s] || s
}

function executionModeLabel(mode) {
  return mode === 'ai' ? 'AI执行' : '传统执行'
}
</script>

<style scoped>
.page-head {
  align-items: center;
  gap: 12px;
}
.table-card {
  padding: 0;
}
.data-table :deep(.el-table__header th) {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}
.data-table :deep(.el-table__body td) {
  font-size: 13px;
}
.status-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}
.status-badge.status-passed { background: var(--success-bg); color: var(--success); }
.status-badge.status-failed { background: var(--danger-bg); color: var(--danger); }
.status-badge.status-running { background: var(--warning-bg); color: var(--warning); }
.status-badge.status-pending,
.status-badge.status-cancelled { background: var(--hover-bg); color: var(--text-secondary); }
</style>
