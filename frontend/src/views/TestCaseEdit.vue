<template>
  <div class="page testcase-edit">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">
        <span class="back-arrow">←</span> 返回
      </button>
      <h1 class="page-title">编辑用例</h1>
    </div>
    <div class="card form-card">
      <el-form label-width="100px" label-position="top">
        <el-form-item label="用例名称">
          <el-input v-model="name" placeholder="用例名称" style="max-width: 400px" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="remark" type="textarea" placeholder="用例备注（可选）" :rows="2" style="max-width: 500px" />
        </el-form-item>
      </el-form>
      <div class="step-section"><StepEditor v-model="steps" /></div>
      <div class="form-actions">
        <el-button type="primary" @click="save">保存</el-button>
        <el-button @click="goBack">取消</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useTestCaseStore } from '@/stores/testcase'
import { ElMessage } from 'element-plus'
import StepEditor from '@/components/StepEditor.vue'

const route = useRoute()
const router = useRouter()
const testcaseStore = useTestCaseStore()
const name = ref('')
const remark = ref('')
const steps = ref([])

const projectId = computed(() => route.params.projectId || '')
const testcaseId = computed(() => route.params.testcaseId || route.params.id || '')

function goBack() {
  if (projectId.value) router.push(`/projects/${projectId.value}/testcases`)
  else router.push('/projects')
}

onMounted(async () => {
  const id = testcaseId.value
  const recorded = history.state?.recordedSteps
  if (Array.isArray(recorded) && recorded.length > 0 && !id) {
    steps.value = [...recorded]
  } else if (id) {
    const data = await testcaseStore.fetchOne(id)
    name.value = data?.name || ''
    remark.value = data?.remark ?? ''
    steps.value = Array.isArray(data?.steps) ? [...data.steps] : []
  }
})

async function save() {
  const id = testcaseId.value
  const payload = { name: name.value, remark: remark.value || null, steps: steps.value }
  const pid = projectId.value || route.query.project_id
  try {
    if (id) {
      await testcaseStore.update(id, payload)
      ElMessage.success('已保存')
      goBack()
    } else {
      if (!pid) {
        ElMessage.warning('缺少项目信息')
        return
      }
      const data = await testcaseStore.create({ ...payload, project_id: pid })
      if (data?.id) {
        ElMessage.success('已创建')
        router.replace(`/projects/${pid}/testcases/${data.id}/edit`)
      }
    }
  } catch (e) {}
}
</script>

<style scoped>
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
.form-card {
  padding: 24px;
}
.form-actions {
  margin-top: 24px;
  padding-top: 20px;
  border-top: 1px solid var(--border);
}
.step-section { margin-top: 24px; }
.form-actions .el-button { margin-right: 8px; }
</style>
