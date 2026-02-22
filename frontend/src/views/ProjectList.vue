<template>
  <div class="page project-list">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <div class="title-section">
          <h1 class="page-title">项目管理</h1>
          <span class="item-count">共 {{ currentProjects.length }} 个项目</span>
        </div>
      </div>
      <div class="header-actions">
        <div class="search-box">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="8"/>
            <path d="M21 21l-4.35-4.35"/>
          </svg>
          <input type="text" v-model="searchKeyword" placeholder="搜索项目..." class="search-input" />
        </div>
        <button class="action-btn btn-primary" @click="showDialog()">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 5v14M5 12h14"/>
          </svg>
          新建项目
        </button>
      </div>
    </div>

    <!-- 平台切换标签 -->
    <div class="platform-tabs">
      <button 
        class="platform-tab" 
        :class="{ active: activeTab === 'web' }"
        @click="activeTab = 'web'"
      >
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="12" cy="12" r="10"/>
          <path d="M2 12h20M12 2a15.3 15.3 0 014 10 15.3 15.3 0 01-4 10 15.3 15.3 0 01-4-10 15.3 15.3 0 014-10z"/>
        </svg>
        Web 自动化
        <span class="tab-count">{{ webProjects.length }}</span>
      </button>
      <button 
        class="platform-tab" 
        :class="{ active: activeTab === 'qt' }"
        @click="activeTab = 'qt'"
      >
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <rect x="2" y="3" width="20" height="14" rx="2"/>
          <path d="M8 21h8M12 17v4"/>
        </svg>
        Qt 自动化
        <span class="tab-count">{{ qtProjects.length }}</span>
      </button>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-row">
      <div class="stat-card">
        <div class="stat-icon stat-total">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ currentProjects.length }}</span>
          <span class="stat-label">全部项目</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon stat-configured">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ configuredCount }}</span>
          <span class="stat-label">已配置 AI</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon stat-ai">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 2a2 2 0 012 2c0 .74-.4 1.39-1 1.73V7h1a7 7 0 017 7h1a1 1 0 011 1v3a1 1 0 01-1 1h-1v1a2 2 0 01-2 2H5a2 2 0 01-2-2v-1H2a1 1 0 01-1-1v-3a1 1 0 011-1h1a7 7 0 017-7h1V5.73c-.6-.34-1-.99-1-1.73a2 2 0 012-2z"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ activeTab === 'web' ? 'Web 平台' : 'Qt 平台' }}</span>
          <span class="stat-label">{{ activeTab === 'web' ? '浏览器自动化' : '桌面应用自动化' }}</span>
        </div>
      </div>
    </div>

    <!-- 项目列表 -->
    <div class="card list-card">
      <!-- 空状态 -->
      <div v-if="!filteredProjects.length" class="empty-state">
        <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"/>
        </svg>
        <p>{{ searchKeyword ? '未找到匹配的项目' : '暂无项目，点击上方按钮创建' }}</p>
      </div>

      <!-- 项目网格 -->
      <div v-else class="project-grid">
        <div v-for="row in filteredProjects" :key="row.id" class="project-card">
          <div class="card-header" @click="goToTestcases(row)">
            <div class="card-title-row">
              <h3 class="card-title">{{ row.name || '未命名项目' }}</h3>
              <span v-if="row.api_key_configured" class="status-badge success">AI 已配置</span>
              <span v-else class="status-badge">未配置</span>
            </div>
            <p class="card-desc">{{ row.description || '暂无描述' }}</p>
          </div>
          <div class="card-body" @click="goToTestcases(row)">
            <!-- Web 项目信息 -->
            <template v-if="activeTab === 'web'">
              <div class="info-row">
                <span class="info-label">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10"/>
                    <path d="M2 12h20M12 2a15.3 15.3 0 014 10 15.3 15.3 0 01-4 10 15.3 15.3 0 01-4-10 15.3 15.3 0 014-10z"/>
                  </svg>
                  项目地址
                </span>
                <span class="info-value" :title="row.url">{{ row.url || '—' }}</span>
              </div>
              <div v-if="row.login_url" class="info-row">
                <span class="info-label">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M15 3h4a2 2 0 012 2v14a2 2 0 01-2 2h-4M10 17l5-5-5-5M15 12H3"/>
                  </svg>
                  登录地址
                </span>
                <span class="info-value" :title="row.login_url">{{ row.login_url }}</span>
              </div>
            </template>
            <!-- Qt 项目信息 -->
            <template v-else>
              <div class="info-row">
                <span class="info-label">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/>
                    <path d="M14 2v6h6M16 13H8M16 17H8M10 9H8"/>
                  </svg>
                  应用路径
                </span>
                <span class="info-value" :title="row.app_path">{{ row.app_path || '—' }}</span>
              </div>
              <div v-if="row.app_args" class="info-row">
                <span class="info-label">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M8 9l3 3-3 3M13 15h3M5 20h14a2 2 0 002-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"/>
                  </svg>
                  启动参数
                </span>
                <span class="info-value" :title="row.app_args">{{ row.app_args }}</span>
              </div>
            </template>
            <div class="info-row">
              <span class="info-label">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M12 2a2 2 0 012 2c0 .74-.4 1.39-1 1.73V7h1a7 7 0 017 7h1a1 1 0 011 1v3a1 1 0 01-1 1h-1v1a2 2 0 01-2 2H5a2 2 0 01-2-2v-1H2a1 1 0 01-1-1v-3a1 1 0 011-1h1a7 7 0 017-7h1V5.73c-.6-.34-1-.99-1-1.73a2 2 0 012-2z"/>
                </svg>
                AI 服务
              </span>
              <span class="info-value">{{ row.openai_base_url || '默认配置' }}</span>
            </div>
          </div>
          <div class="card-footer">
            <button class="footer-btn btn-primary" @click="goToTestcases(row)">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M5 12h14M12 5l7 7-7 7"/>
              </svg>
              进入项目
            </button>
            <button class="footer-btn btn-ghost" @click="showDialog(row)">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M11 4H4a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7"/>
                <path d="M18.5 2.5a2.121 2.121 0 013 3L12 15l-4 1 1-4 9.5-9.5z"/>
              </svg>
              编辑
            </button>
            <button class="footer-btn btn-danger" @click="handleDelete(row)">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2"/>
              </svg>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 新建/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑项目' : '新建项目'" width="540" align-center class="form-dialog">
      <el-form :model="form" label-width="100px" label-position="left">
        <el-form-item label="项目名称" required>
          <el-input v-model="form.name" placeholder="请输入项目名称" />
        </el-form-item>
        <!-- Web 项目字段 -->
        <template v-if="activeTab === 'web'">
          <el-form-item label="项目地址" required>
            <el-input v-model="form.url" placeholder="https://..." />
          </el-form-item>
          <el-form-item label="登录地址">
            <el-input v-model="form.login_url" placeholder="可选，用于自动跳转登录页" />
          </el-form-item>
        </template>
        <!-- Qt 项目字段 -->
        <template v-else>
          <el-form-item label="应用路径" required>
            <el-input v-model="form.app_path" placeholder="可执行文件完整路径，如 E:\App\demo.exe" />
          </el-form-item>
          <el-form-item label="启动参数">
            <el-input v-model="form.app_args" placeholder="可选" />
          </el-form-item>
        </template>
        <el-form-item label="AI 地址">
          <el-input v-model="form.openai_base_url" placeholder="如 https://api.deepseek.com/v1，留空使用默认" />
        </el-form-item>
        <el-form-item label="AI API Key">
          <el-input v-model="form.api_key" type="password" show-password placeholder="编辑时不修改请留空" />
        </el-form-item>
        <el-form-item label="LLM 配置">
          <el-select v-model="form.llm_config_id" placeholder="选择 LLM 配置或使用默认" clearable style="width: 100%">
            <el-option 
              v-for="cfg in validLlmConfigs" 
              :key="cfg.id" 
              :label="cfg.provider_name || cfg.provider_id || '未命名配置'" 
              :value="cfg.id"
            >
              <span>{{ cfg.provider_name || cfg.provider_id || '未命名配置' }}</span>
              <span style="color: var(--text-secondary); margin-left: 8px; font-size: 12px;">{{ cfg.model || '未设置模型' }}</span>
            </el-option>
          </el-select>
          <span v-if="llmConfigs.length === 0" class="form-hint" style="color: #f59e0b;">请先在 LLM 配置页面添加配置</span>
          <span v-else class="form-hint">选择后将使用该配置的 API Key 和模型参数</span>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="可选" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useProjectStore } from '@/stores/project'
import { getQtProjects, createQtProject, updateQtProject, deleteQtProject } from '@/api/qt'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getLLMConfigs } from '@/api/llm'

const router = useRouter()
const projectStore = useProjectStore()
const activeTab = ref('web')
const webProjects = ref([])
const qtProjects = ref([])
const llmConfigs = ref([])
const searchKeyword = ref('')
const dialogVisible = ref(false)
const editingId = ref(null)
const form = reactive({
  name: '',
  url: '',
  login_url: '',
  app_path: '',
  app_args: '',
  openai_base_url: '',
  api_key: '',
  llm_config_id: null,
  description: '',
})

// 当前平台的项目列表
const currentProjects = computed(() => {
  return activeTab.value === 'web' ? webProjects.value : qtProjects.value
})

// 计算属性
const filteredProjects = computed(() => {
  if (!searchKeyword.value) return currentProjects.value
  const keyword = searchKeyword.value.toLowerCase()
  return currentProjects.value.filter(p => 
    (p.name || '').toLowerCase().includes(keyword) ||
    ((activeTab.value === 'web' ? p.url : p.app_path) || '').toLowerCase().includes(keyword) ||
    (p.description || '').toLowerCase().includes(keyword)
  )
})

const configuredCount = computed(() => {
  return currentProjects.value.filter(p => p.api_key_configured).length
})

const validLlmConfigs = computed(() => {
  return llmConfigs.value.filter(c => c && c.id)
})

onMounted(async () => {
  webProjects.value = await projectStore.fetchList()
  const qtRes = await getQtProjects()
  qtProjects.value = qtRes.data?.data ?? qtRes.data ?? []
  // Load LLM configs
  try {
    const res = await getLLMConfigs()
    const data = res.data?.data ?? res.data ?? {}
    llmConfigs.value = data.configs ?? []
    console.log('LLM configs loaded:', llmConfigs.value)
  } catch (e) {
    console.error('Failed to load LLM configs:', e)
  }
})

function goToTestcases(row) {
  if (activeTab.value === 'web') {
    router.push(`/projects/${row.id}/testcases`)
  } else {
    router.push(`/qt/projects/${row.id}/testcases`)
  }
}

function showDialog(row) {
  editingId.value = row ? row.id : null
  if (row) {
    form.name = row.name
    form.url = row.url || ''
    form.login_url = row.login_url || ''
    form.app_path = row.app_path || ''
    form.app_args = row.app_args || ''
    form.openai_base_url = row.openai_base_url || ''
    form.api_key = ''
    form.llm_config_id = row.llm_config_id || null
    form.description = row.description || ''
  } else {
    form.name = ''
    form.url = ''
    form.login_url = ''
    form.app_path = ''
    form.app_args = ''
    form.openai_base_url = ''
    form.api_key = ''
    form.llm_config_id = null
    form.description = ''
  }
  dialogVisible.value = true
}

async function submitForm() {
  if (activeTab.value === 'web') {
    if (!form.name || !form.url) {
      ElMessage.warning('项目名称和项目地址必填')
      return
    }
    const payload = {
      name: form.name,
      url: form.url,
      login_url: form.login_url || undefined,
      openai_base_url: form.openai_base_url || undefined,
      description: form.description || undefined,
      llm_config_id: form.llm_config_id || null,
    }
    if (form.api_key) payload.api_key = form.api_key
    try {
      if (editingId.value) {
        await projectStore.update(editingId.value, payload)
        ElMessage.success('已更新')
      } else {
        await projectStore.create(payload)
        ElMessage.success('已创建')
      }
      dialogVisible.value = false
      webProjects.value = await projectStore.fetchList()
    } catch (e) {}
  } else {
    if (!form.name || !form.app_path) {
      ElMessage.warning('项目名称和应用路径必填')
      return
    }
    const payload = {
      name: form.name,
      app_path: form.app_path,
      app_args: form.app_args || undefined,
      description: form.description || undefined,
      openai_base_url: form.openai_base_url || undefined,
      llm_config_id: form.llm_config_id || null,
    }
    if (form.api_key) payload.api_key = form.api_key
    try {
      if (editingId.value) {
        await updateQtProject(editingId.value, payload)
        ElMessage.success('已更新')
      } else {
        await createQtProject(payload)
        ElMessage.success('已创建')
      }
      dialogVisible.value = false
      const qtRes = await getQtProjects()
      qtProjects.value = qtRes.data?.data ?? qtRes.data ?? []
    } catch (e) {}
  }
}

async function handleDelete(row) {
  await ElMessageBox.confirm('确定删除该项目？')
  try {
    if (activeTab.value === 'web') {
      await projectStore.remove(row.id)
      ElMessage.success('已删除')
      webProjects.value = await projectStore.fetchList()
    } else {
      await deleteQtProject(row.id)
      ElMessage.success('已删除')
      const qtRes = await getQtProjects()
      qtProjects.value = qtRes.data?.data ?? qtRes.data ?? []
    }
  } catch (e) {}
}
</script>

<style scoped>
/* 页面布局 */
.project-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 页面头部 */
.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.header-left {
  display: flex;
  align-items: flex-start;
  gap: 16px;
}

.title-section {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.page-title {
  font-size: 22px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
}

.item-count {
  font-size: 13px;
  color: var(--text-secondary);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.search-box {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 14px;
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: 8px;
  width: 260px;
}

.search-box svg {
  color: var(--text-secondary);
  flex-shrink: 0;
}

.search-input {
  border: none;
  background: none;
  outline: none;
  font-size: 13px;
  color: var(--text-primary);
  width: 100%;
}

.search-input::placeholder {
  color: var(--text-secondary);
}

.action-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  font-size: 13px;
  font-weight: 500;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s ease;
  text-decoration: none;
  border: 1px solid transparent;
}

.action-btn.btn-primary {
  color: #fff;
  background: var(--primary);
  border-color: var(--primary);
}



/* 统计卡片 */
.stats-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 20px;
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: 12px;
}

.stat-icon {
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
}

.stat-icon.stat-total {
  background: var(--primary-bg);
  color: var(--primary);
}

.stat-icon.stat-configured {
  background: #dcfce7;
  color: #16a34a;
}

.stat-icon.stat-ai {
  background: #f5f3ff;
  color: #7c3aed;
}

.stat-content {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  color: var(--text-primary);
}

.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
}

/* 列表卡片 */
.list-card {
  padding: 0;
  overflow: hidden;
}

/* 空状态 */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  color: var(--text-secondary);
}

.empty-state svg {
  margin-bottom: 16px;
  opacity: 0.5;
}

.empty-state p {
  font-size: 14px;
  margin: 0;
}

/* 项目网格 */
.project-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
  gap: 20px;
  padding: 20px;
}

.project-card {
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: 12px;
  overflow: hidden;
  transition: all 0.2s ease;
}

.project-card:hover {
  border-color: var(--primary);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
}

.card-header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
  cursor: pointer;
}

.card-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.card-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.status-badge {
  font-size: 11px;
  padding: 3px 8px;
  border-radius: 999px;
  background: var(--page-bg);
  color: var(--text-secondary);
}

.status-badge.success {
  background: #dcfce7;
  color: #16a34a;
}

.card-desc {
  margin: 0;
  font-size: 13px;
  color: var(--text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-body {
  padding: 16px 20px;
  cursor: pointer;
}

.info-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.info-row:last-child {
  margin-bottom: 0;
}

.info-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-secondary);
  min-width: 80px;
}

.info-label svg {
  flex-shrink: 0;
}

.info-value {
  flex: 1;
  font-size: 13px;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-footer {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 20px;
  border-top: 1px solid var(--border);
  background: var(--page-bg);
}

.footer-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  font-size: 13px;
  font-weight: 500;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
  border: 1px solid transparent;
}

.footer-btn.btn-primary {
  color: #fff;
  background: var(--primary);
}



.footer-btn.btn-ghost {
  color: var(--text-secondary);
  background: transparent;
}

.footer-btn.btn-ghost:hover {
  color: var(--primary);
  background: var(--primary-bg);
}

.footer-btn.btn-danger {
  color: var(--danger);
  background: transparent;
}

.footer-btn.btn-danger:hover {
  background: var(--danger-bg);
}

.form-hint {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
  display: block;
}

/* 平台切换标签 */
.platform-tabs {
  display: flex;
  gap: 6px;
  padding: 4px;
  background: var(--card-bg);
  border-radius: 10px;
  border: 1px solid var(--border);
  width: fit-content;
}

.platform-tab {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 20px;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-secondary);
  background: transparent;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
  position: relative;
}

.platform-tab:hover {
  color: var(--text-primary);
  background: var(--hover-bg);
}

.platform-tab.active {
  color: var(--primary);
  background: var(--primary-bg);
  box-shadow: 0 0 0 1px var(--primary) inset;
  font-weight: 600;
}

.tab-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 20px;
  height: 20px;
  padding: 0 6px;
  font-size: 12px;
  font-weight: 600;
  background: var(--page-bg);
  border-radius: 999px;
  transition: all 0.2s ease;
}

.platform-tab.active .tab-count {
  background: var(--primary);
  color: #fff;
  font-weight: 700;
}

/* 响应式 */
@media (max-width: 900px) {
  .stats-row {
    grid-template-columns: 1fr;
  }
  
  .header-actions {
    width: 100%;
    justify-content: flex-end;
  }
  
  .search-box {
    flex: 1;
  }
  
  .project-grid {
    grid-template-columns: 1fr;
  }
}
</style>
