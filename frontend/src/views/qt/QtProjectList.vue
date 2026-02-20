<template>
  <div class="page qt-project-list">
    <div class="page-head">
      <h1 class="page-title">Qt 项目</h1>
      <el-button type="primary" @click="showDialog()">新建项目</el-button>
    </div>

    <div v-if="!list.length" class="empty-state">
      <p class="empty-text">暂无 Qt 项目，点击「新建项目」创建</p>
    </div>

    <ul v-else class="project-grid">
      <li v-for="p in list" :key="p.id" class="project-card">
        <div class="card-main" @click="goTestcases(p)">
          <h3 class="card-title">{{ p.name || '未命名' }}</h3>
          <p class="card-desc muted">{{ p.app_path }}</p>
          <p v-if="p.description" class="card-desc">{{ p.description }}</p>
        </div>
        <div class="card-actions">
          <el-button type="primary" size="small" @click.stop="goTestcases(p)">进入</el-button>
          <el-button type="primary" link size="small" @click.stop="showDialog(p)">编辑</el-button>
          <el-button type="danger" link size="small" @click.stop="handleDelete(p)">删除</el-button>
        </div>
      </li>
    </ul>

    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑项目' : '新建项目'" width="560" align-center class="form-dialog">
      <input ref="dirInputRef" type="file" class="hidden-input" webkitdirectory directory @change="onWorkingDirSelected" />
      <el-form :model="form" label-width="100px" label-position="left">
        <el-form-item label="项目名称">
          <el-input v-model="form.name" placeholder="项目名称" />
        </el-form-item>
        <el-form-item label="应用路径">
          <el-input v-model="form.app_path" placeholder="可执行文件完整路径，如 E:\App\demo.exe" />
        </el-form-item>
        <el-form-item label="启动参数">
          <el-input v-model="form.app_args" placeholder="可选" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="可选" />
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
import { getQtProjects, createQtProject, updateQtProject, deleteQtProject } from '@/api/qt'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const list = ref([])
const dialogVisible = ref(false)
const editingId = ref(null)
const dirInputRef = ref(null)
const form = reactive({
  name: '',
  app_path: '',
  app_args: '',
  working_dir: '',
  description: '',
})

function triggerDirSelect() {
  if (dirInputRef.value) {
    dirInputRef.value.value = ''
    dirInputRef.value.click()
  }
}

function onWorkingDirSelected(e) {
  const input = e.target
  if (input.files && input.files.length) {
    const first = input.files[0]
    const rel = first.webkitRelativePath || first.path || ''
    const dirPath = rel.includes('/') ? rel.split('/').slice(0, -1).join('/') : (first.path ? rel : first.name || '')
    if (dirPath) form.working_dir = dirPath
  }
  input.value = ''
}

onMounted(async () => {
  const res = await getQtProjects()
  list.value = res.data?.data ?? res.data ?? []
})

function goTestcases(p) {
  router.push(`/qt/projects/${p.id}/testcases`)
}

function showDialog(row) {
  editingId.value = row ? row.id : null
  if (row) {
    form.name = row.name
    form.app_path = row.app_path
    form.app_args = row.app_args || ''
    form.working_dir = row.working_dir || ''
    form.description = row.description || ''
  } else {
    form.name = ''
    form.app_path = ''
    form.app_args = ''
    form.working_dir = ''
    form.description = ''
  }
  dialogVisible.value = true
}

async function submitForm() {
  if (!form.name || !form.app_path) {
    ElMessage.warning('项目名称和应用路径必填')
    return
  }
  const payload = {
    name: form.name,
    app_path: form.app_path,
    app_args: form.app_args || undefined,
    working_dir: form.working_dir || undefined,
    description: form.description || undefined,
  }
  try {
    if (editingId.value) {
      await updateQtProject(editingId.value, payload)
      ElMessage.success('已更新')
    } else {
      await createQtProject(payload)
      ElMessage.success('已创建')
    }
    dialogVisible.value = false
    const res = await getQtProjects()
    list.value = res.data?.data ?? res.data ?? []
  } catch (e) {}
}

async function handleDelete(p) {
  await ElMessageBox.confirm('确定删除该项目？')
  await deleteQtProject(p.id)
  ElMessage.success('已删除')
  const res = await getQtProjects()
  list.value = res.data?.data ?? res.data ?? []
}
</script>

<style scoped>
.empty-state { padding: 64px 24px; text-align: center; background: var(--card-bg); border-radius: var(--radius-lg); border: 1px solid var(--border); }
.empty-text { margin: 0; font-size: 14px; color: var(--text-secondary); }
.project-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 20px; margin: 0; padding: 0; list-style: none; }
.project-card { background: var(--card-bg); border: none; border-radius: var(--radius-lg); box-shadow: var(--shadow-card); overflow: hidden; display: flex; flex-direction: column; transition: box-shadow 0.2s ease; }
.project-card:hover { box-shadow: var(--shadow-card-hover); }
.card-main { flex: 1; padding: 20px; cursor: pointer; }
.card-title { margin: 0 0 8px; font-size: 16px; font-weight: 600; color: var(--text-primary); }
.card-desc { margin: 0 0 8px; font-size: 13px; color: var(--text-secondary); }
.card-desc.muted { color: var(--text-tertiary); }
.card-actions { display: flex; align-items: center; gap: 8px; padding: 12px 20px; border-top: 1px solid var(--border); background: var(--page-bg); }
.path-row { display: flex; align-items: center; gap: 10px; width: 100%; }
.path-row .el-input { flex: 1; min-width: 0; }
.hidden-input { position: absolute; width: 0; height: 0; opacity: 0; pointer-events: none; }
</style>
