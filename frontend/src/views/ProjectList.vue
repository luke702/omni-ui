<template>
  <div class="page project-list">
    <div class="page-head">
      <h1 class="page-title">项目列表</h1>
      <button type="button" class="btn-primary" @click="showDialog()">新建项目</button>
    </div>
    <div class="card table-card">
      <el-table :data="projects" class="clean-table" stripe>
        <el-table-column prop="name" label="名称" min-width="120" />
        <el-table-column prop="url" label="项目地址" min-width="180" show-overflow-tooltip />
        <el-table-column prop="login_url" label="登录地址" min-width="180" show-overflow-tooltip />
        <el-table-column prop="description" label="描述" min-width="140" show-overflow-tooltip />
        <el-table-column label="操作" width="240" align="right" fixed="right">
          <template #default="{ row }">
            <router-link :to="`/projects/${row.id}/testcases`" class="link">自动化管理</router-link>
            <button type="button" class="btn-ghost" @click="showDialog(row)">编辑</button>
            <button type="button" class="btn-ghost danger" @click="handleDelete(row)">删除</button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑项目' : '新建项目'" width="520" class="clean-dialog" align-center>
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
import { useProjectStore } from '@/stores/project'
import { ElMessage, ElMessageBox } from 'element-plus'

const projectStore = useProjectStore()
const projects = ref([])
const dialogVisible = ref(false)
const editingId = ref(null)
const form = reactive({
  name: '',
  url: '',
  login_url: '',
  description: '',
})

onMounted(async () => {
  projects.value = await projectStore.fetchList()
})

function showDialog(row) {
  editingId.value = row ? row.id : null
  if (row) {
    form.name = row.name
    form.url = row.url
    form.login_url = row.login_url || ''
    form.description = row.description || ''
  } else {
    form.name = form.url = form.login_url = form.description = ''
  }
  dialogVisible.value = true
}

async function submitForm() {
  if (!form.name || !form.url) {
    ElMessage.warning('项目名称和项目地址必填')
    return
  }
  try {
    if (editingId.value) {
      await projectStore.update(editingId.value, form)
      ElMessage.success('已更新')
    } else {
      await projectStore.create(form)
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
  } catch (e) {
    // 接口已通过 request 拦截器提示错误信息（如：项目下存在测试用例不能删除）
  }
}
</script>

<style scoped>
.project-list {
  max-width: 1200px;
}
.btn-primary {
  padding: 8px 16px;
  font-size: 13px;
  font-weight: 500;
  color: #fff;
  background: var(--primary);
  border: none;
  border-radius: 6px;
  cursor: pointer;
}
.btn-primary:hover {
  background: var(--primary-hover);
}
.table-card {
  padding: 0;
}
.clean-table :deep(.el-table__header th) {
  background: #f8fafc;
  color: var(--text-secondary);
  font-size: 12px;
  font-weight: 500;
}
.clean-table :deep(.el-table__body td) {
  font-size: 13px;
}
.link {
  font-size: 13px;
  color: var(--primary);
  text-decoration: none;
  margin-left: 12px;
}
.link:hover { text-decoration: underline; }
.link:first-child { margin-left: 0; }
.btn-ghost {
  margin-left: 8px;
  padding: 4px 8px;
  font-size: 13px;
  color: var(--text-secondary);
  background: none;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}
.btn-ghost:hover {
  color: var(--text-primary);
  background: var(--hover-bg);
}
.btn-ghost.primary { color: var(--primary); }
.btn-ghost.primary:hover { background: #e2e8f0; }
.btn-ghost.danger { color: var(--danger); }
.btn-ghost.danger:hover { background: #fef2f2; }
</style>
