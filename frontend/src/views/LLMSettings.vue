<template>
  <div class="page llm-settings-page">
    <div class="page-header">
      <h1 class="page-title">LLM配置</h1>
      <span class="page-subtitle">管理AI模型提供商、API密钥和提示词模板</span>
    </div>

    <!-- 当前配置 -->
    <div class="card current-config-card">
      <div class="card-header">
        <h3>已配置的模型</h3>
      </div>
      <div class="card-body">
        <div v-if="configs.length === 0" class="empty-state">
          <p>暂无LLM配置，请在下方添加一个配置</p>
        </div>
        <div v-else class="config-list">
          <div v-for="config in configs" :key="config.id" class="config-item" :class="{ 'is-default': config.is_default, 'is-active': config.is_active }">
            <div class="config-info">
              <span class="config-name">{{ config.provider_name || config.provider_id }}</span>
              <span class="config-model">{{ config.model || '未设置模型' }}</span>
              <span v-if="config.is_default" class="badge badge-primary">默认</span>
              <span v-if="config.api_keys_count > 0" class="badge badge-success">已配置密钥</span>
              <span v-else class="badge badge-warning">未配置密钥</span>
            </div>
            <div class="config-meta">
              <span class="meta-item">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/>
                </svg>
                API密钥: {{ config.api_keys_count }} 个
              </span>
              <span class="meta-item">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2zm0 18a8 8 0 1 1 8-8 8 8 0 0 1-8 8z"/>
                  <path d="M12 6v6l4 2"/>
                </svg>
                温度: {{ config.temperature }}
              </span>
              <span class="meta-item">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M4 7V4h16v3M9 20h6M12 4v16"/>
                </svg>
                MaxTokens: {{ config.max_tokens }}
              </span>
            </div>
            <div class="config-url">{{ config.base_url }}</div>
            <div class="config-actions">
              <button class="btn btn-sm" @click="editConfig(config)">编辑</button>
              <button v-if="!config.is_default" class="btn btn-sm btn-secondary" @click="setDefault(config)">设为默认</button>
              <button class="btn btn-sm btn-danger" @click="removeConfig(config.id)">删除</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 添加/编辑配置 -->
    <div class="card add-config-card">
      <div class="card-header">
        <h3>{{ editingConfig ? '编辑配置' : '添加新配置' }}</h3>
        <button v-if="editingConfig" class="btn btn-sm btn-ghost" @click="resetForm">取消编辑</button>
      </div>
      <div class="card-body">
        <div class="form-group">
          <label>提供商</label>
          <select v-model="form.provider_id" class="select" :disabled="!!editingConfig">
            <option value="deepseek">DeepSeek</option>
            <option value="openai">OpenAI</option>
            <option value="doubao">豆包 (字节跳动)</option>
            <option value="custom">自定义</option>
          </select>
        </div>

        <div class="form-row">
          <div class="form-group">
            <label>提供商名称</label>
            <input v-model="form.provider_name" type="text" class="input" placeholder="显示名称，如 DeepSeek" />
          </div>
          <div class="form-group">
            <label>模型名称</label>
            <input v-model="form.model" type="text" class="input" placeholder="如 deepseek-chat, gpt-4" />
          </div>
        </div>

        <div class="form-group">
          <label>API地址</label>
          <input v-model="form.base_url" type="text" class="input" placeholder="https://api.example.com/v1" />
        </div>

        <div class="form-group">
          <label>API密钥 (每行一个)</label>
          <textarea v-model="form.api_keys_text" class="textarea" rows="3" placeholder="sk-xxx&#10;sk-yyy"></textarea>
          <span class="form-hint">支持多个API密钥轮换使用，留空则不修改现有密钥</span>
        </div>

        <div class="form-row">
          <div class="form-group">
            <label>温度 (0-1)</label>
            <input v-model.number="form.temperature" type="number" step="0.1" min="0" max="1" class="input" />
            <span class="form-hint">值越高输出越随机，越低越确定</span>
          </div>
          <div class="form-group">
            <label>最大Token</label>
            <input v-model.number="form.max_tokens" type="number" class="input" placeholder="4096" />
          </div>
        </div>

        <div class="form-row">
          <div class="form-group">
            <label>速率限制 (请求/秒)</label>
            <input v-model.number="form.rate_limit" type="number" min="1" max="100" class="input" />
          </div>
          <div class="form-group">
            <label class="checkbox-label">
              <input v-model="form.is_default" type="checkbox" />
              设为默认配置
            </label>
            <label class="checkbox-label">
              <input v-model="form.is_active" type="checkbox" />
              启用此配置
            </label>
          </div>
        </div>

        <div class="actions">
          <button class="btn btn-primary" @click="saveConfig" :disabled="saving">
            {{ saving ? '保存中...' : (editingConfig ? '更新配置' : '保存配置') }}
          </button>
          <button v-if="editingConfig" class="btn" @click="resetForm">取消</button>
        </div>
      </div>
    </div>

    <!-- 提示词配置 -->
    <div class="card prompts-card">
      <div class="card-header">
        <h3>提示词模板</h3>
        <button class="btn btn-sm btn-primary" @click="showPromptDialog()">添加提示词</button>
      </div>
      <div class="card-body">
        <div class="prompt-intro">
          <p>提示词用于定制AI执行测试时的行为，将在测试执行时注入到系统提示中。</p>
        </div>
        <div v-if="prompts.length === 0" class="empty-state">暂无自定义提示词</div>
        <div v-else class="prompts-list">
          <div v-for="prompt in prompts" :key="prompt.id" class="prompt-item" :class="{ 'is-default': prompt.is_default }">
            <div class="prompt-header">
              <div class="prompt-info">
                <span class="prompt-name">{{ prompt.name }}</span>
                <span class="prompt-type-badge" :class="getPromptTypeClass(prompt.prompt_type)">
                  {{ getPromptTypeLabel(prompt.prompt_type) }}
                </span>
                <span v-if="prompt.is_default" class="badge badge-primary">默认</span>
              </div>
              <div class="prompt-actions">
                <button class="btn btn-sm" @click="editPrompt(prompt)">编辑</button>
                <button class="btn btn-sm btn-danger" @click="removePrompt(prompt.id)">删除</button>
              </div>
            </div>
            <pre class="prompt-content">{{ prompt.content }}</pre>
          </div>
        </div>
      </div>
    </div>

    <!-- 提示词编辑弹窗 -->
    <el-dialog v-model="promptDialogVisible" :title="editingPrompt ? '编辑提示词' : '添加提示词'" width="600" align-center>
      <el-form :model="promptForm" label-width="100px">
        <el-form-item label="名称" required>
          <el-input v-model="promptForm.name" placeholder="提示词名称，如：登录测试专用" />
        </el-form-item>
        <el-form-item label="类型" required>
          <el-select v-model="promptForm.prompt_type" placeholder="选择提示词类型" style="width: 100%">
            <el-option value="system" label="系统提示 - 影响所有测试执行" />
            <el-option value="assertion" label="断言提示 - 用于AI断言判断" />
            <el-option value="execution" label="执行提示 - 用于测试步骤执行" />
            <el-option value="custom" label="自定义 - 特定场景使用" />
          </el-select>
        </el-form-item>
        <el-form-item label="内容" required>
          <el-input 
            v-model="promptForm.content" 
            type="textarea" 
            :rows="8" 
            placeholder="输入提示词内容，例如：
1. 请在每个测试步骤中提供详细的说明
2. 如果遇到错误，请尝试重试最多3次
3. 重点关注用户体验相关的细节"
          />
        </el-form-item>
        <el-form-item label="设为默认">
          <el-switch v-model="promptForm.is_default" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="promptDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="savePrompt" :loading="promptSaving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, computed } from 'vue'
import { getLLMConfigs, createLLMConfig, updateLLMConfig, deleteLLMConfig,
         getPromptConfigs, createPromptConfig, updatePromptConfig, deletePromptConfig } from '@/api/llm'
import { ElMessage, ElMessageBox } from 'element-plus'

const configs = ref([])
const prompts = ref([])
const saving = ref(false)
const promptSaving = ref(false)
const promptDialogVisible = ref(false)

const form = ref({
  provider_id: 'deepseek',
  provider_name: '',
  base_url: 'https://api.deepseek.com/v1',
  model: 'deepseek-chat',
  api_keys_text: '',
  temperature: 0.7,
  max_tokens: 4096,
  rate_limit: 2,
  is_default: true,
  is_active: true
})

const promptForm = ref({
  name: '',
  prompt_type: 'system',
  content: '',
  is_default: false
})

const editingConfig = ref(null)
const editingPrompt = ref(null)

// Provider templates
const providerTemplates = {
  deepseek: { provider_name: 'DeepSeek', base_url: 'https://api.deepseek.com/v1', model: 'deepseek-chat' },
  openai: { provider_name: 'OpenAI', base_url: 'https://api.openai.com/v1', model: 'gpt-4' },
  doubao: { provider_name: '豆包', base_url: 'https://ark.cn-beijing.volces.com/api/v3', model: 'doubao-pro-32k' },
  custom: { provider_name: '', base_url: '', model: '' }
}

// Prompt type helpers
const promptTypeLabels = {
  system: '系统提示',
  assertion: '断言提示',
  execution: '执行提示',
  custom: '自定义'
}

const promptTypeClasses = {
  system: 'type-system',
  assertion: 'type-assertion',
  execution: 'type-execution',
  custom: 'type-custom'
}

function getPromptTypeLabel(type) {
  return promptTypeLabels[type] || type
}

function getPromptTypeClass(type) {
  return promptTypeClasses[type] || 'type-custom'
}

watch(() => form.value.provider_id, (newVal) => {
  const template = providerTemplates[newVal]
  if (template && !editingConfig.value) {
    form.value.provider_name = template.provider_name
    form.value.base_url = template.base_url
    form.value.model = template.model
  }
})

async function loadConfigs() {
  try {
    const res = await getLLMConfigs()
    const data = res.data?.data || res.data
    configs.value = data?.configs || []
  } catch (e) {
    console.error('Failed to load configs:', e)
  }
}

async function loadPrompts() {
  try {
    const res = await getPromptConfigs()
    prompts.value = res.data?.data || res.data || []
  } catch (e) {
    console.error('Failed to load prompts:', e)
  }
}

async function saveConfig() {
  saving.value = true
  try {
    const apiKeys = form.value.api_keys_text
      .split('\n')
      .map(k => k.trim())
      .filter(k => k)
    
    const data = {
      provider_id: form.value.provider_id,
      provider_name: form.value.provider_name || providerTemplates[form.value.provider_id]?.provider_name,
      base_url: form.value.base_url,
      model: form.value.model,
      temperature: form.value.temperature,
      max_tokens: form.value.max_tokens,
      rate_limit: form.value.rate_limit,
      is_default: form.value.is_default,
      is_active: form.value.is_active
    }
    
    // Only include api_keys if not empty
    if (apiKeys.length > 0) {
      data.api_keys = apiKeys
    }
    
    if (editingConfig.value) {
      await updateLLMConfig(editingConfig.value.id, data)
      ElMessage.success('配置已更新')
    } else {
      await createLLMConfig(data)
      ElMessage.success('配置已创建')
    }
    
    resetForm()
    loadConfigs()
  } catch (e) {
    console.error('Failed to save config:', e)
    ElMessage.error(e.response?.data?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

function editConfig(config) {
  editingConfig.value = config
  form.value = {
    provider_id: config.provider_id,
    provider_name: config.provider_name || '',
    base_url: config.base_url || '',
    model: config.model || '',
    api_keys_text: '', // Don't populate existing keys for security
    temperature: config.temperature ?? 0.7,
    max_tokens: config.max_tokens ?? 4096,
    rate_limit: config.rate_limit ?? 2,
    is_default: config.is_default ?? false,
    is_active: config.is_active ?? true
  }
  // Scroll to form
  document.querySelector('.add-config-card')?.scrollIntoView({ behavior: 'smooth' })
}

async function setDefault(config) {
  try {
    await updateLLMConfig(config.id, { is_default: true })
    ElMessage.success('已设为默认配置')
    loadConfigs()
  } catch (e) {
    console.error('Failed to set default:', e)
    ElMessage.error('设置默认失败')
  }
}

async function removeConfig(configId) {
  try {
    await ElMessageBox.confirm('确定要删除此配置吗？相关的项目将回退到默认配置。', '确认删除', {
      type: 'warning'
    })
    await deleteLLMConfig(configId)
    ElMessage.success('配置已删除')
    loadConfigs()
  } catch (e) {
    if (e !== 'cancel') {
      console.error('Failed to delete config:', e)
    }
  }
}

// Prompt functions
function showPromptDialog(prompt = null) {
  if (prompt) {
    editingPrompt.value = prompt
    promptForm.value = {
      name: prompt.name,
      prompt_type: prompt.prompt_type || 'system',
      content: prompt.content,
      is_default: prompt.is_default || false
    }
  } else {
    editingPrompt.value = null
    promptForm.value = {
      name: '',
      prompt_type: 'system',
      content: '',
      is_default: false
    }
  }
  promptDialogVisible.value = true
}

function editPrompt(prompt) {
  showPromptDialog(prompt)
}

async function savePrompt() {
  if (!promptForm.value.name || !promptForm.value.content) {
    ElMessage.warning('请填写名称和内容')
    return
  }
  
  promptSaving.value = true
  try {
    if (editingPrompt.value) {
      await updatePromptConfig(editingPrompt.value.id, promptForm.value)
      ElMessage.success('提示词已更新')
    } else {
      await createPromptConfig(promptForm.value)
      ElMessage.success('提示词已创建')
    }
    promptDialogVisible.value = false
    loadPrompts()
  } catch (e) {
    console.error('Failed to save prompt:', e)
    ElMessage.error('保存失败')
  } finally {
    promptSaving.value = false
  }
}

async function removePrompt(promptId) {
  try {
    await ElMessageBox.confirm('确定要删除此提示词吗？', '确认删除')
    await deletePromptConfig(promptId)
    ElMessage.success('提示词已删除')
    loadPrompts()
  } catch (e) {
    if (e !== 'cancel') {
      console.error('Failed to delete prompt:', e)
    }
  }
}

function resetForm() {
  editingConfig.value = null
  form.value = {
    provider_id: 'deepseek',
    provider_name: 'DeepSeek',
    base_url: 'https://api.deepseek.com/v1',
    model: 'deepseek-chat',
    api_keys_text: '',
    temperature: 0.7,
    max_tokens: 4096,
    rate_limit: 2,
    is_default: false,
    is_active: true
  }
}

onMounted(() => {
  loadConfigs()
  loadPrompts()
})
</script>

<style scoped>
.llm-settings-page {
  max-width: 900px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 24px;
}

.page-title {
  margin: 0 0 4px 0;
  font-size: 24px;
  font-weight: 600;
}

.page-subtitle {
  color: var(--text-secondary, #6b7280);
  font-size: 14px;
}

.card {
  background: var(--card-bg, #fff);
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  margin-bottom: 16px;
}

.card-header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--border, #e5e7eb);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h3 {
  margin: 0;
  font-size: 16px;
}

.card-body {
  padding: 20px;
}

.config-item {
  padding: 16px;
  border: 1px solid var(--border, #e5e7eb);
  border-radius: 8px;
  margin-bottom: 12px;
}

.config-item.is-default {
  border-color: var(--primary, #3b82f6);
  background: rgba(59, 130, 246, 0.05);
}

.config-item.is-active {
  border-left: 3px solid var(--primary, #3b82f6);
}

.config-info {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.config-name {
  font-weight: 600;
  font-size: 15px;
}

.config-model {
  color: var(--text-secondary, #6b7280);
  font-size: 14px;
}

.badge {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 500;
}

.badge-primary {
  background: var(--primary, #3b82f6);
  color: #fff;
}

.badge-success {
  background: #dcfce7;
  color: #16a34a;
}

.badge-warning {
  background: #fef3c7;
  color: #d97706;
}

.config-meta {
  font-size: 13px;
  color: var(--text-secondary, #6b7280);
  margin-bottom: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.config-url {
  font-size: 12px;
  color: var(--text-tertiary, #9ca3af);
  margin-bottom: 12px;
  word-break: break-all;
}

.config-actions {
  display: flex;
  gap: 8px;
}

.form-group {
  margin-bottom: 16px;
}

.form-group label {
  display: block;
  margin-bottom: 6px;
  font-weight: 500;
  font-size: 13px;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.input, .select, .textarea {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid var(--border, #d1d5db);
  border-radius: 6px;
  font-size: 14px;
  background: var(--card-bg, #fff);
  color: var(--text-primary);
}

.input:focus, .select:focus, .textarea:focus {
  outline: none;
  border-color: var(--primary, #3b82f6);
}

.textarea {
  resize: vertical;
  font-family: inherit;
}

.form-hint {
  font-size: 12px;
  color: var(--text-secondary, #6b7280);
  margin-top: 4px;
  display: block;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  font-size: 13px;
}

.actions {
  margin-top: 16px;
  display: flex;
  gap: 12px;
}

.btn {
  padding: 8px 16px;
  border-radius: 6px;
  font-size: 14px;
  cursor: pointer;
  border: 1px solid var(--border, #d1d5db);
  background: var(--bg-secondary, #f3f4f6);
  transition: all 0.15s;
}

.btn:hover {
  background: var(--hover-bg, #e5e7eb);
}

.btn-sm {
  padding: 4px 12px;
  font-size: 13px;
}

.btn-primary {
  background: var(--primary, #3b82f6);
  color: #fff;
  border-color: var(--primary, #3b82f6);
}

.btn-primary:hover {
  background: var(--primary-dark, #121213);
}

.btn-secondary {
  background: transparent;
  border-color: var(--primary, #3b82f6);
  color: var(--primary, #3b82f6);
}

.btn-ghost {
  background: transparent;
  border-color: transparent;
}

.btn-danger {
  color: #ef4444;
  border-color: #ef4444;
  background: transparent;
}

.btn-danger:hover {
  background: #fef2f2;
}

.empty-state {
  text-align: center;
  padding: 40px;
  color: var(--text-secondary, #6b7280);
}

/* Prompts section */
.prompt-intro {
  background: var(--bg-secondary, #f9fafb);
  padding: 12px 16px;
  border-radius: 8px;
  margin-bottom: 16px;
  font-size: 13px;
  color: var(--text-secondary);
}

.prompts-list {
  max-height: 600px;
  overflow-y: auto;
}

.prompt-item {
  padding: 16px;
  border: 1px solid var(--border, #e5e7eb);
  border-radius: 8px;
  margin-bottom: 12px;
}

.prompt-item.is-default {
  border-color: var(--primary, #3b82f6);
  background: rgba(59, 130, 246, 0.02);
}

.prompt-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.prompt-info {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.prompt-name {
  font-weight: 600;
  font-size: 15px;
}

.prompt-type-badge {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 500;
}

.type-system {
  background: #dbeafe;
  color: #1d4ed8;
}

.type-assertion {
  background: #fce7f3;
  color: #be185d;
}

.type-execution {
  background: #d1fae5;
  color: #059669;
}

.type-custom {
  background: #f3f4f6;
  color: #6b7280;
}

.prompt-actions {
  display: flex;
  gap: 8px;
}

.prompt-content {
  margin: 0;
  padding: 12px;
  background: var(--bg-secondary, #f9fafb);
  border-radius: 6px;
  font-size: 12px;
  white-space: pre-wrap;
  overflow-x: auto;
  font-family: inherit;
  line-height: 1.5;
  max-height: 200px;
  overflow-y: auto;
}

@media (max-width: 600px) {
  .form-row {
    grid-template-columns: 1fr;
  }
  
  .config-info, .prompt-info {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
