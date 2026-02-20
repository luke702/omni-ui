<template>
  <div class="page project-list">
    <div class="page-head">
      <h1 class="page-title">web项目</h1>
      <el-button type="primary" @click="showDialog()">新建项目</el-button>
    </div>

    <div v-if="!projects.length" class="empty-state">
      <p class="empty-text">暂无项目，点击「新建项目」创建</p>
    </div>

    <ul v-else class="project-grid">
      <li v-for="row in projects" :key="row.id" class="project-card">
        <div class="card-main" @click="goToTestcases(row)">
          <h3 class="card-title">{{ row.name || '未命名项目' }}</h3>
          <p v-if="row.description" class="card-desc">{{ row.description }}</p>
          <p v-else class="card-desc muted">暂无描述</p>
          <dl class="card-meta">
            <div class="meta-row">
              <dt>项目地址</dt>
              <dd :title="row.url">{{ row.url || '—' }}</dd>
            </div>
            <div v-if="row.login_url" class="meta-row">
              <dt>登录地址</dt>
              <dd :title="row.login_url">{{ row.login_url }}</dd>
            </div>
            <div class="meta-row">
              <dt>AI</dt>
              <dd>
                <span v-if="row.openai_base_url" class="truncate" :title="row.openai_base_url">{{ row.openai_base_url }}</span>
                <span v-else class="muted">默认</span>
                <span v-if="row.api_key_configured" class="tag tag-ok">Key 已配置</span>
                <span v-else class="tag">未配置 Key</span>
              </dd>
            </div>
          </dl>
        </div>
        <div class="card-actions">
          <el-button type="primary" size="small" @click.stop="goToTestcases(row)">进入</el-button>
          <el-button type="primary" link size="small" @click.stop="showDialog(row)">编辑</el-button>
          <el-button type="danger" link size="small" @click.stop="handleDelete(row)">删除</el-button>
        </div>
      </li>
    </ul>

    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑项目' : '新建项目'" width="540" align-center class="form-dialog">
      <el-form :model="form" label-width="110px" label-position="left">
        <el-form-item label="项目名称">
          <el-input v-model="form.name" placeholder="项目名称" />
        </el-form-item>
        <el-form-item label="项目地址">
          <el-input v-model="form.url" placeholder="https://..." />
        </el-form-item>
        <el-form-item label="项目登录地址">
          <el-input v-model="form.login_url" placeholder="可选" />
        </el-form-item>
        <el-form-item label="AI 地址">
          <el-input v-model="form.openai_base_url" placeholder="如 https://api.deepseek.com/v1，为空则用默认" />
        </el-form-item>
        <el-form-item label="AI API Key">
          <el-input v-model="form.api_key" type="password" show-password placeholder="编辑时不修改请留空" />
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
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useProjectStore } from '@/stores/project'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const projectStore = useProjectStore()
const projects = ref([])
const dialogVisible = ref(false)
const editingId = ref(null)
const form = reactive({
  name: '',
  url: '',
  login_url: '',
  openai_base_url: '',
  api_key: '',
  description: '',
})

onMounted(async () => {
  projects.value = await projectStore.fetchList()
})

function goToTestcases(row) {
  router.push(`/projects/${row.id}/testcases`)
}

function showDialog(row) {
  editingId.value = row ? row.id : null
  if (row) {
    form.name = row.name
    form.url = row.url
    form.login_url = row.login_url || ''
    form.openai_base_url = row.openai_base_url || ''
    form.api_key = ''
    form.description = row.description || ''
  } else {
    form.name = ''
    form.url = ''
    form.login_url = ''
    form.openai_base_url = ''
    form.api_key = ''
    form.description = ''
  }
  dialogVisible.value = true
}

async function submitForm() {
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
    projects.value = await projectStore.fetchList()
  } catch (e) {}
}

async function handleDelete(row) {
  await ElMessageBox.confirm('确定删除该项目？')
  try {
    await projectStore.remove(row.id)
    ElMessage.success('已删除')
    projects.value = await projectStore.fetchList()
  } catch (e) {}
}
</script>

<style scoped>
.project-list {
  max-width: 1280px;
}

.empty-state {
  padding: 64px 24px;
  text-align: center;
  background: var(--card-bg);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
}
.empty-text {
  margin: 0;
  font-size: 14px;
  color: var(--text-secondary);
}

.project-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 20px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.project-card {
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  transition: box-shadow 0.2s ease, border-color 0.2s ease;
}

.project-card:hover {
  box-shadow: var(--shadow-md);
  border-color: var(--primary-border);
}

.card-main {
  flex: 1;
  padding: 20px;
  cursor: pointer;
  min-height: 0;
}

.card-title {
  margin: 0 0 8px;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: -0.02em;
  line-height: 1.3;
}

.card-desc {
  margin: 0 0 14px;
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.45;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.card-desc.muted {
  color: var(--text-tertiary);
}

.card-meta {
  margin: 0;
  font-size: 12px;
}

.meta-row {
  display: flex;
  gap: 8px;
  margin-top: 8px;
  align-items: flex-start;
}

.meta-row:first-child {
  margin-top: 0;
}

.meta-row dt {
  flex-shrink: 0;
  width: 64px;
  margin: 0;
  color: var(--text-tertiary);
  font-weight: 500;
}

.meta-row dd {
  margin: 0;
  flex: 1;
  min-width: 0;
  color: var(--text-secondary);
  word-break: break-all;
}

.truncate {
  display: inline-block;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  vertical-align: bottom;
}

.tag {
  display: inline-block;
  margin-left: 6px;
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 11px;
  background: var(--hover-bg);
  color: var(--text-secondary);
}

.tag-ok {
  background: var(--success-bg);
  color: var(--success);
}

.card-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 20px;
  border-top: 1px solid var(--border);
  background: var(--page-bg);
}
</style>
