<template>
  <div class="page qt-testcase-list">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">← 返回</button>
      <h1 class="page-title">{{ projectName ? projectName + ' · 用例' : 'Qt 用例' }}</h1>
      <div class="head-actions">
        <router-link :to="`/qt/projects/${projectId}/recording`" class="btn-ghost">录制</router-link>
        <router-link to="/qt/executions" class="btn-ghost">执行记录</router-link>
      </div>
    </div>

    <div class="card table-card">
      <el-table :data="list" class="data-table" stripe>
        <el-table-column prop="name" label="用例名称" min-width="180" />
        <el-table-column prop="steps_count" label="步骤数" width="88" align="center" />
        <el-table-column label="操作" width="260" align="right">
          <template #default="{ row }">
            <div class="action-btns">
              <router-link :to="editLink(row)" class="link">编辑</router-link>
              <el-button type="primary" link size="small" @click="runCase(row)">执行</el-button>
              <el-button type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="newDialogVisible" title="新建用例" width="420" align-center class="form-dialog">
      <el-form :model="newForm" label-width="100px">
        <el-form-item label="用例名称">
          <el-input v-model="newForm.name" placeholder="名称" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="newDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="createCase">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getQtTestCases, createQtTestCase, deleteQtTestCase, executeQtTestCase, ensureQtRunner } from '@/api/qt'
import { getQtProject } from '@/api/qt'
import { ElMessage, ElMessageBox } from 'element-plus'

const route = useRoute()
const router = useRouter()
const projectId = computed(() => route.params.projectId || '')
const projectName = ref('')
const list = ref([])
const newDialogVisible = ref(false)
const newForm = ref({ name: '' })

onMounted(async () => {
  if (projectId.value) {
    try {
      const r = await getQtProject(projectId.value)
      projectName.value = (r.data?.data ?? r.data)?.name ?? ''
    } catch (_) {}
  }
  const res = await getQtTestCases({ qt_project_id: projectId.value })
  list.value = res.data?.data ?? res.data ?? []
})

function goBack() {
  router.back()
}

function editLink(row) {
  return { path: `/qt/projects/${projectId.value}/testcases/${row.id}/edit` }
}

function executionHistoryLink(row) {
  return { path: '/qt/executions', query: { qt_testcase_id: row.id } }
}

function showNewDialog() {
  newForm.value = { name: '' }
  newDialogVisible.value = true
}

async function createCase() {
  if (!newForm.value.name?.trim()) {
    ElMessage.warning('请填写用例名称')
    return
  }
  await createQtTestCase({ qt_project_id: projectId.value, name: newForm.value.name.trim() })
  newDialogVisible.value = false
  ElMessage.success('已创建')
  const res = await getQtTestCases({ qt_project_id: projectId.value })
  list.value = res.data?.data ?? res.data ?? []
}

async function runCase(row) {
  try {
    const res = await executeQtTestCase(row.id)
    const data = res.data?.data ?? res.data
    const eid = data?.execution_id
    if (eid) {
      try {
        await ensureQtRunner()
      } catch (_) {
        // 忽略 ensure 失败（如非 Windows），任务已提交
      }
      ElMessage.success('已提交执行，Runner 将拉取任务')
      router.push(`/qt/executions/${eid}`)
    }
  } catch (e) {
    ElMessage.error(e?.response?.data?.message || e?.message || '执行失败')
  }
}

async function handleDelete(row) {
  await ElMessageBox.confirm('确定删除该用例？')
  await deleteQtTestCase(row.id)
  ElMessage.success('已删除')
  const res = await getQtTestCases({ qt_project_id: projectId.value })
  list.value = res.data?.data ?? res.data ?? []
}
</script>

<style scoped>
.page-head { align-items: center; gap: 12px; flex-wrap: wrap; }
.head-actions { display: flex; align-items: center; gap: 10px; }
.table-card { padding: 0; }
.data-table :deep(.el-table__header th) { font-size: 12px; font-weight: 600; color: var(--text-secondary); }
.data-table :deep(.el-table__body td) { font-size: 13px; }
.action-btns { display: flex; align-items: center; justify-content: flex-end; gap: 16px; }
.action-btns .link { color: var(--el-color-primary); text-decoration: none; }
</style>
