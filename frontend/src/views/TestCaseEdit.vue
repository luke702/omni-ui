<template>
  <div class="page testcase-edit">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <button type="button" class="back-btn" @click="goBack">
          <span class="back-icon">←</span>
          <span>返回</span>
        </button>
        <div class="header-title">
          <h1 class="page-title">{{ isNewCase ? '新建用例' : '编辑用例' }}</h1>
          <span v-if="!isNewCase && name" class="page-subtitle">{{ name }}</span>
        </div>
      </div>
      <div class="header-right">
        <el-button type="primary" @click="save" :loading="saving">
          <svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M5 13l4 4L19 7"/>
          </svg>
          保存
        </el-button>
      </div>
    </div>

    <!-- 表单卡片 -->
    <div class="card form-card">
      <div class="form-section">
        <div class="section-title">基本信息</div>
        <div class="form-grid">
          <div class="form-item">
            <label class="form-label">用例名称 <span class="required">*</span></label>
            <el-input v-model="name" placeholder="请输入用例名称" class="form-input" />
          </div>
          <div class="form-item">
            <label class="form-label">备注</label>
            <el-input v-model="remark" placeholder="用例备注（可选）" class="form-input" />
          </div>
        </div>
      </div>

      <div class="form-section">
        <div class="section-header">
          <div class="section-title">测试步骤</div>
          <div class="section-hint">共 {{ steps.length }} 个步骤</div>
        </div>
        <div class="steps-editor-wrap">
          <StepEditor v-model="steps" />
        </div>
      </div>

      <div class="form-actions">
        <el-button @click="goBack">取消</el-button>
        <el-button type="primary" @click="save" :loading="saving">保存用例</el-button>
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
const saving = ref(false)

const projectId = computed(() => route.params.projectId || '')
const testcaseId = computed(() => route.params.testcaseId || route.params.id || '')
const isNewCase = computed(() => !testcaseId.value)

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
  if (!name.value.trim()) {
    ElMessage.warning('请输入用例名称')
    return
  }
  
  saving.value = true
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
  } catch (e) {
    // 错误已在store中处理
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 16px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.back-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  font-size: 13px;
  color: var(--text-secondary);
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all 0.15s ease;
}

.back-btn:hover {
  color: var(--primary);
  border-color: var(--primary);
  background: var(--primary-bg);
}

.back-icon {
  font-size: 14px;
}

.header-title {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.page-title {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
  color: var(--text-primary);
}

.page-subtitle {
  font-size: 13px;
  color: var(--text-secondary);
}

.btn-icon {
  width: 16px;
  height: 16px;
  margin-right: 6px;
}

/* 表单卡片 */
.form-card {
  padding: 0;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
}

.form-section {
  padding: 24px;
  border-bottom: 1px solid var(--border);
}

.form-section:last-of-type {
  border-bottom: none;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 16px;
}

.section-header .section-title {
  margin-bottom: 0;
}

.section-hint {
  font-size: 13px;
  color: var(--text-secondary);
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.form-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.form-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
}

.required {
  color: var(--danger);
}

.form-input {
  max-width: 100%;
}

.steps-editor-wrap {
  margin-top: 8px;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 20px 24px;
  background: var(--page-bg);
  border-radius: 0 0 var(--radius-lg) var(--radius-lg);
}

/* 响应式 */
@media (max-width: 768px) {
  .form-grid {
    grid-template-columns: 1fr;
  }
  
  .header-right {
    width: 100%;
    margin-top: 8px;
  }
  
  .header-right .el-button {
    width: 100%;
  }
}
</style>
