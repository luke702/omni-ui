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

      <!-- 用例级提示词配置 -->
      <div class="form-section">
        <div class="section-header">
          <div class="section-title">用例提示词</div>
          <el-button size="small" text type="primary" @click="showPromptHelp = !showPromptHelp">
            {{ showPromptHelp ? '隐藏说明' : '使用说明' }}
          </el-button>
        </div>
        <div v-if="showPromptHelp" class="prompt-help">
          <p><strong>用例提示词</strong>会在 AI 执行此用例时注入到系统提示中，用于定制化测试行为。</p>
          <p>优先级：<span class="highlight">用例提示词</span> > 组织级提示词 > 默认提示词</p>
          <p>可用于：指定特定测试场景的注意事项、自定义断言规则、特殊操作要求等。</p>
        </div>
        <div class="form-item">
          <label class="form-label">自定义提示词（可选）</label>
          <el-input
            v-model="promptConfig"
            type="textarea"
            :rows="6"
            placeholder="在此输入用例级别的自定义提示词，例如：
1. 登录操作前先检查当前是否已登录
2. 表单提交后等待3秒再验证结果
3. 重点关注错误提示信息的准确性"
            class="form-textarea"
          />
          <div class="form-hint">
            <span v-if="hasOrgPrompt" class="hint-badge success">组织级提示词已配置，将与此提示词合并使用</span>
            <span v-else class="hint-badge info">未配置组织级提示词，将使用默认提示词</span>
          </div>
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
import { getPromptConfigs } from '@/api/llm'

const route = useRoute()
const router = useRouter()
const testcaseStore = useTestCaseStore()
const name = ref('')
const remark = ref('')
const steps = ref([])
const promptConfig = ref('')
const saving = ref(false)
const showPromptHelp = ref(false)
const hasOrgPrompt = ref(false)

const projectId = computed(() => route.params.projectId || '')
const testcaseId = computed(() => route.params.testcaseId || route.params.id || '')
const isNewCase = computed(() => !testcaseId.value)

function goBack() {
  if (projectId.value) router.push(`/projects/${projectId.value}/testcases`)
  else router.push('/projects')
}

async function loadOrgPrompts() {
  try {
    const res = await getPromptConfigs()
    const prompts = res.data?.data || res.data || []
    hasOrgPrompt.value = prompts.some(p => p.prompt_type === 'system' || p.prompt_type === 'assertion')
  } catch (e) {
    console.error('Failed to load org prompts:', e)
  }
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
    promptConfig.value = data?.prompt_config || ''
  }
  loadOrgPrompts()
})

async function save() {
  if (!name.value.trim()) {
    ElMessage.warning('请输入用例名称')
    return
  }
  
  saving.value = true
  const id = testcaseId.value
  const payload = { 
    name: name.value, 
    remark: remark.value || null, 
    steps: steps.value,
    prompt_config: promptConfig.value.trim() || null
  }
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

/* 提示词配置样式 */
.prompt-help {
  background: var(--primary-bg, #eff6ff);
  border: 1px solid var(--primary-light, #bfdbfe);
  border-radius: 8px;
  padding: 12px 16px;
  margin-bottom: 16px;
  font-size: 13px;
  color: var(--text-secondary);
}

.prompt-help p {
  margin: 0 0 8px 0;
}

.prompt-help p:last-child {
  margin-bottom: 0;
}

.prompt-help .highlight {
  color: var(--primary, #3b82f6);
  font-weight: 600;
}

.form-textarea {
  width: 100%;
}

.form-hint {
  margin-top: 8px;
  font-size: 12px;
}

.hint-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
}

.hint-badge.success {
  background: #dcfce7;
  color: #16a34a;
}

.hint-badge.info {
  background: #f3f4f6;
  color: #6b7280;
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
