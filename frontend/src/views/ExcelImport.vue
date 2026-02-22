<template>
  <div class="page import-page">
    <div class="page-header">
      <h1 class="page-title">Excel导入</h1>
      <span class="page-subtitle">从Excel文件批量导入测试用例</span>
    </div>

    <!-- 导入表单 -->
    <div v-if="!currentTask" class="card import-card">
      <div class="card-header">
        <h3>上传Excel文件</h3>
      </div>
      <div class="card-body">
        <div class="upload-section">
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :show-file-list="true"
            :limit="1"
            accept=".xlsx,.xls"
            :on-change="handleFileChange"
            :on-remove="handleFileRemove"
            drag
            class="upload-area"
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">
              拖拽文件到此处，或 <em>点击上传</em>
            </div>
            <template #tip>
              <div class="el-upload__tip">
                支持 .xlsx 和 .xls 格式的Excel文件
              </div>
            </template>
          </el-upload>
        </div>

        <div v-if="selectedFile" class="import-options">
          <div class="option-row">
            <label>任务名称</label>
            <input v-model="taskName" type="text" placeholder="导入任务名称" class="input" />
          </div>
          <div class="option-row">
            <label>项目类型</label>
            <el-radio-group v-model="projectType">
              <el-radio label="web">Web 项目</el-radio>
              <el-radio label="qt">Qt 项目</el-radio>
            </el-radio-group>
          </div>
          <div class="option-row">
            <label>目标项目</label>
            <select v-model="selectedProjectId" class="select">
              <option value="">请选择项目</option>
              <optgroup v-if="projectType === 'web'" label="Web 项目">
                <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
              </optgroup>
              <optgroup v-if="projectType === 'qt'" label="Qt 项目">
                <option v-for="p in qtProjects" :key="p.id" :value="p.id">{{ p.name }}</option>
              </optgroup>
            </select>
          </div>
          <div class="option-row">
            <label>导入模式</label>
            <el-radio-group v-model="importMode">
              <el-radio label="smart">智能识别</el-radio>
              <el-radio label="standard">标准模板</el-radio>
            </el-radio-group>
          </div>
        </div>

        <div class="actions">
          <button type="button" class="btn btn-primary" :disabled="!selectedFile || !selectedProjectId || importing" @click="startImport">
            {{ importing ? '导入中...' : '开始导入' }}
          </button>
          <button type="button" class="btn btn-secondary" @click="downloadTemplate">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/>
            </svg>
            下载模板
          </button>
        </div>
      </div>
    </div>

    <!-- 进度显示 -->
    <div v-if="currentTask" class="card progress-card">
      <div class="card-header">
        <h3>{{ currentTask.name }}</h3>
        <span :class="['status-tag', 'status-' + currentTask.status]">
          {{ statusLabel(currentTask.status) }}
        </span>
      </div>
      <div class="card-body">
        <div class="progress-bar">
          <div class="progress-fill" :style="{ width: currentTask.progress_percentage + '%' }"></div>
        </div>
        <div class="progress-info">
          <span>{{ currentTask.processed_rows }} / {{ currentTask.total_rows }} 行</span>
          <span>{{ currentTask.progress_percentage }}%</span>
        </div>
        
        <div class="stats-row">
          <div class="stat-item success">
            <span class="stat-value">{{ currentTask.success_rows }}</span>
            <span class="stat-label">成功</span>
          </div>
          <div class="stat-item failed">
            <span class="stat-value">{{ currentTask.failed_rows }}</span>
            <span class="stat-label">失败</span>
          </div>
        </div>

        <div v-if="currentTask.error_log && currentTask.error_log.length > 0" class="error-log">
          <h4>错误信息</h4>
          <div v-for="(err, idx) in currentTask.error_log.slice(0, 5)" :key="idx" class="error-item">
            {{ err.error || err }}
          </div>
          <div v-if="currentTask.error_log.length > 5" class="more-errors">
            还有 {{ currentTask.error_log.length - 5 }} 条错误...
          </div>
        </div>

        <div class="actions" v-if="currentTask.status === 'completed' || currentTask.status === 'failed'">
          <button type="button" class="btn btn-secondary" @click="resetImport">继续导入</button>
        </div>
      </div>
    </div>

    <!-- 历史记录 -->
    <div class="card history-card">
      <div class="card-header">
        <h3>导入历史</h3>
      </div>
      <div class="card-body">
        <div v-if="history.length === 0" class="empty-state">暂无导入记录</div>
        <div v-else class="history-list">
          <div v-for="task in history" :key="task.id" class="history-item">
            <div class="history-info">
              <span class="history-name">{{ task.name }}</span>
              <span class="history-file">{{ task.file_name }}</span>
            </div>
            <div class="history-stats">
              <span :class="['status-tag', 'status-' + task.status]">{{ statusLabel(task.status) }}</span>
              <span class="history-count">{{ task.success_rows }}/{{ task.total_rows }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch } from 'vue'
import { getImportTasks, createImportTask, getImportTask, downloadTemplate } from '@/api/import'
import { getProjects } from '@/api/projects'
import { getQtProjects } from '@/api/qt'
import { UploadFilled } from '@element-plus/icons-vue'
import { useWebSocket } from '@/utils/websocket'

const uploadRef = ref()
const selectedFile = ref(null)
const taskName = ref('')
const selectedProjectId = ref('')
const projectType = ref('web')  // web or qt
const importMode = ref('smart')
const importing = ref(false)
const currentTask = ref(null)
const projects = ref([])
const qtProjects = ref([])
const history = ref([])
let pollTimer = null

// WebSocket
const { connect, subscribeImport, unsubscribeImport, on } = useWebSocket()
let wsUnsubscribe = null

async function loadProjects() {
  try {
    const res = await getProjects()
    projects.value = res.data?.data || res.data || []
  } catch (e) {
    console.error('Failed to load projects:', e)
  }
}

async function loadQtProjects() {
  try {
    const res = await getQtProjects()
    qtProjects.value = res.data?.data || res.data || []
  } catch (e) {
    console.error('Failed to load Qt projects:', e)
  }
}

// Reset project selection when type changes
watch(projectType, () => {
  selectedProjectId.value = ''
})

async function loadHistory() {
  try {
    const res = await getImportTasks(10)
    const data = res.data?.data || res.data
    history.value = data?.tasks || []
    
    // Check for running task
    if (data?.has_running_task) {
      const running = history.value.find(t => t.status === 'running')
      if (running) {
        currentTask.value = running
        startPolling()
      }
    }
  } catch (e) {
    console.error('Failed to load history:', e)
  }
}

function handleFileChange(file) {
  selectedFile.value = file.raw
  if (!taskName.value) {
    taskName.value = `导入_${file.name}`
  }
}

function handleFileRemove() {
  selectedFile.value = null
  taskName.value = ''
}

async function startImport() {
  if (!selectedFile.value || !selectedProjectId.value) return
  
  importing.value = true
  
  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    formData.append('name', taskName.value)
    formData.append('import_mode', importMode.value)
    formData.append('project_id', selectedProjectId.value)
    formData.append('project_type', projectType.value)
    formData.append('import_options', JSON.stringify({}))
    
    const res = await createImportTask(formData)
    currentTask.value = res.data?.data || res.data
    startPolling()
    
    // Clear form
    selectedFile.value = null
    taskName.value = ''
    uploadRef.value?.clearFiles()
  } catch (e) {
    console.error('Import failed:', e)
    alert(e.response?.data?.message || e.message || '导入失败')
  } finally {
    importing.value = false
  }
}

function startPolling() {
  if (pollTimer) clearInterval(pollTimer)
  
  // Connect WebSocket for real-time updates
  connect()
  
  const taskId = currentTask.value?.id
  if (taskId) {
    subscribeImport(taskId)
    
    // Listen for import updates
    if (wsUnsubscribe) wsUnsubscribe()
    wsUnsubscribe = on('import_update', (data) => {
      if (data.task_id === taskId) {
        currentTask.value = { ...currentTask.value, ...data.data }
        if (data.data.status !== 'running') {
          loadHistory()
        }
      }
    })
  }
  
  // Fallback polling (in case WebSocket fails)
  pollTimer = setInterval(async () => {
    if (!currentTask.value) return
    
    try {
      const res = await getImportTask(currentTask.value.id)
      currentTask.value = res.data?.data || res.data
      
      if (currentTask.value.status !== 'running') {
        clearInterval(pollTimer)
        pollTimer = null
        loadHistory()
      }
    } catch (e) {
      console.error('Poll failed:', e)
    }
  }, 3000) // Reduced polling frequency since WebSocket handles real-time
}

function resetImport() {
  currentTask.value = null
  loadHistory()
}

function statusLabel(status) {
  const map = {
    pending: '等待中',
    running: '进行中',
    completed: '已完成',
    failed: '失败',
    cancelled: '已取消'
  }
  return map[status] || status
}

onMounted(() => {
  loadProjects()
  loadQtProjects()
  loadHistory()
})

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
  
  // Unsubscribe from WebSocket
  const taskId = currentTask.value?.id
  if (taskId) {
    unsubscribeImport(taskId)
  }
  if (wsUnsubscribe) wsUnsubscribe()
})
</script>

<style scoped>
.import-page {
  max-width: 800px;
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

.upload-area {
  margin-bottom: 20px;
}

.import-options {
  margin-bottom: 20px;
}

.option-row {
  margin-bottom: 16px;
}

.option-row label {
  display: block;
  margin-bottom: 6px;
  font-weight: 500;
  color: var(--text-primary, #1f2937);
}

.input, .select {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid var(--border, #d1d5db);
  border-radius: 6px;
  font-size: 14px;
}

.actions {
  display: flex;
  gap: 12px;
}

.btn {
  padding: 10px 20px;
  border-radius: 6px;
  font-size: 14px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.btn-primary {
  background: var(--primary, #3b82f6);
  color: #fff;
  border: none;
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-secondary {
  background: var(--bg-secondary, #f3f4f6);
  color: var(--text-primary, #1f2937);
  border: 1px solid var(--border, #d1d5db);
}

.progress-bar {
  height: 8px;
  background: var(--bg-secondary, #e5e7eb);
  border-radius: 4px;
  overflow: hidden;
  margin-bottom: 12px;
}

.progress-fill {
  height: 100%;
  background: var(--primary, #3b82f6);
  transition: width 0.3s;
}

.progress-info {
  display: flex;
  justify-content: space-between;
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
  margin-bottom: 16px;
}

.stats-row {
  display: flex;
  gap: 16px;
  margin-bottom: 16px;
}

.stat-item {
  padding: 12px 20px;
  border-radius: 8px;
  text-align: center;
}

.stat-item.success {
  background: rgba(16, 185, 129, 0.1);
}

.stat-item.failed {
  background: rgba(239, 68, 68, 0.1);
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  display: block;
}

.stat-label {
  font-size: 12px;
  color: var(--text-secondary, #6b7280);
}

.error-log {
  padding: 12px;
  background: rgba(239, 68, 68, 0.05);
  border-radius: 8px;
  margin-bottom: 16px;
}

.error-log h4 {
  margin: 0 0 8px 0;
  font-size: 14px;
  color: #ef4444;
}

.error-item {
  font-size: 12px;
  color: #ef4444;
  padding: 4px 0;
}

.status-tag {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.status-completed { background: rgba(16, 185, 129, 0.1); color: #10b981; }
.status-failed { background: rgba(239, 68, 68, 0.1); color: #ef4444; }
.status-running { background: rgba(59, 130, 246, 0.1); color: #3b82f6; }
.status-pending { background: rgba(245, 158, 11, 0.1); color: #f59e0b; }

.history-list {
  max-height: 300px;
  overflow-y: auto;
}

.history-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid var(--border, #e5e7eb);
}

.history-item:last-child {
  border-bottom: none;
}

.history-name {
  font-weight: 500;
}

.history-file {
  font-size: 12px;
  color: var(--text-secondary, #6b7280);
}

.history-stats {
  display: flex;
  align-items: center;
  gap: 12px;
}

.history-count {
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
}

.empty-state {
  text-align: center;
  padding: 40px;
  color: var(--text-secondary, #6b7280);
}
</style>
