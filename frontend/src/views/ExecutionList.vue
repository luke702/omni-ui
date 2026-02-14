<template>
  <div class="page execution-list">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">
        <span class="back-arrow">←</span> 返回
      </button>
      <h1 class="page-title">执行历史{{ pageSubtitle }}</h1>
    </div>

    <div class="card table-card">
      <el-table :data="list" class="clean-table" stripe>
        <el-table-column prop="testcase_name" label="用例名称" min-width="180" show-overflow-tooltip />
        <el-table-column prop="id" label="执行 ID" width="280" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <span :class="['status-dot', row.status]"></span>
            <span class="status-text">{{ statusLabel(row.status) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="execution_mode" label="执行类型" width="100">
          <template #default="{ row }">
            {{ executionModeLabel(row.execution_mode) }}
          </template>
        </el-table-column>
        <el-table-column prop="start_time" label="开始时间" width="180" />
        <el-table-column prop="end_time" label="结束时间" width="180" />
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
.back-arrow {
  font-size: 14px;
}
.page-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: -0.02em;
}
.card {
  background: #fff;
  border-radius: 8px;
  border: 1px solid var(--border);
  overflow: hidden;
}
.table-card {
  padding: 0;
}
.clean-table :deep(.el-table__header th) {
  background: #f8fafc;
  color: var(--text-secondary);
  font-size: 12px;
  font-weight: 500;
  text-transform: none;
}
.clean-table :deep(.el-table__body td) {
  font-size: 13px;
}
.status-dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  margin-right: 6px;
  vertical-align: middle;
}
.status-dot.passed { background: #22c55e; }
.status-dot.failed { background: #ef4444; }
.status-dot.running { background: #eab308; }
.status-dot.pending,
.status-dot.cancelled { background: #94a3b8; }
.status-text {
  font-size: 13px;
  color: var(--text-primary);
}
.link {
  font-size: 13px;
  color: var(--primary);
  text-decoration: none;
}
.link:hover { text-decoration: underline; }
</style>
