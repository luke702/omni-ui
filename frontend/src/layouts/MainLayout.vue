<template>
  <div class="main-layout">
    <header class="topbar">
      <div class="topbar-inner">
        <router-link to="/projects" class="brand">
          <img src="/logo.svg" alt="omniUI" class="brand-logo" />
        </router-link>
        <nav class="nav">
          <router-link to="/projects" class="nav-link">Web 自动化</router-link>
          <router-link to="/qt/projects" class="nav-link">Qt 自动化</router-link>
          <div class="nav-divider" />
          <router-link to="/statistics" class="nav-link">
            <el-icon class="nav-icon"><DataAnalysis /></el-icon>
            统计看板
          </router-link>
          <router-link to="/import" class="nav-link">
            <el-icon class="nav-icon"><Upload /></el-icon>
            Excel导入
          </router-link>
          
          <!-- 用户信息下拉菜单 -->
          <el-dropdown trigger="click" @command="handleCommand">
            <div class="user-info">
              <div class="user-avatar">
                <span class="avatar-text">{{ userInitial }}</span>
              </div>
              <span class="user-name">{{ userName }}</span>
              <el-icon class="dropdown-arrow"><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <div class="dropdown-header">
                  <div class="dropdown-avatar">
                    <span>{{ userInitial }}</span>
                  </div>
                  <div class="dropdown-user-info">
                    <span class="dropdown-user-name">{{ userName }}</span>
                    <span class="dropdown-user-email">{{ userEmail }}</span>
                  </div>
                </div>
                <el-dropdown-item command="settings">
                  <el-icon><Setting /></el-icon>
                  <span>个人设置</span>
                </el-dropdown-item>
                <el-dropdown-item command="llm">
                  <el-icon><Cpu /></el-icon>
                  <span>LLM 配置</span>
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon>
                  <span>退出登录</span>
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </nav>
      </div>
    </header>
    <main class="main">
      <slot />
    </main>

    <!-- 个人设置弹窗：固定内容区高度，切换 tab 不改变窗体大小 -->
    <el-dialog v-model="settingsDialogVisible" title="个人设置" width="480" align-center class="settings-dialog">
      <el-tabs v-model="settingsTab" class="settings-tabs">
        <el-tab-pane label="修改用户名" name="name">
          <el-form :model="nameForm" label-width="80px" class="settings-form">
            <el-form-item label="当前邮箱">
              <span class="info-text">{{ userEmail }}</span>
            </el-form-item>
            <el-form-item label="用户名">
              <el-input v-model="nameForm.name" placeholder="请输入新用户名" />
            </el-form-item>
          </el-form>
          <div class="dialog-footer">
            <el-button @click="settingsDialogVisible = false">取消</el-button>
            <el-button type="primary" :loading="nameSaving" @click="saveName">保存</el-button>
          </div>
        </el-tab-pane>
        <el-tab-pane label="修改密码" name="password">
          <el-form :model="passwordForm" label-width="100px" class="settings-form">
            <el-form-item label="当前密码">
              <el-input v-model="passwordForm.old_password" type="password" show-password placeholder="请输入当前密码" />
            </el-form-item>
            <el-form-item label="新密码">
              <el-input v-model="passwordForm.new_password" type="password" show-password placeholder="请输入新密码（至少6位）" />
            </el-form-item>
            <el-form-item label="确认新密码">
              <el-input v-model="passwordForm.confirm_password" type="password" show-password placeholder="请再次输入新密码" />
            </el-form-item>
          </el-form>
          <div class="dialog-footer">
            <el-button @click="settingsDialogVisible = false">取消</el-button>
            <el-button type="primary" :loading="passwordSaving" @click="savePassword">保存</el-button>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { updateProfile, changePassword } from '@/api/auth'
import { ElMessage } from 'element-plus'
import { ArrowDown, SwitchButton, Setting, DataAnalysis, Upload, Cpu } from '@element-plus/icons-vue'

const router = useRouter()
const authStore = useAuthStore()

// 用户名首字母
const userInitial = computed(() => {
  const name = authStore.user?.name || ''
  const email = authStore.user?.email || ''
  const display = name || email || 'U'
  return display.charAt(0).toUpperCase()
})

// 用户名
const userName = computed(() => {
  const name = authStore.user?.name
  const email = authStore.user?.email
  return name || email || '未设置'
})

// 用户邮箱
const userEmail = computed(() => {
  return authStore.user?.email || ''
})

// 处理下拉菜单命令
function handleCommand(command) {
  if (command === 'logout') {
    logout()
  } else if (command === 'settings') {
    openSettings()
  } else if (command === 'llm') {
    router.push('/settings/llm')
  }
}

function logout() {
  authStore.logout()
  router.push({ path: '/login', query: { logout: '1' } })
}

// 个人设置弹窗
const settingsDialogVisible = ref(false)
const settingsTab = ref('name')
const nameForm = ref({ name: '' })
const passwordForm = ref({ old_password: '', new_password: '', confirm_password: '' })
const nameSaving = ref(false)
const passwordSaving = ref(false)

function openSettings() {
  nameForm.value.name = authStore.user?.name || ''
  passwordForm.value = { old_password: '', new_password: '', confirm_password: '' }
  settingsTab.value = 'name'
  settingsDialogVisible.value = true
}

async function saveName() {
  const name = nameForm.value.name.trim()
  if (!name) {
    ElMessage.warning('用户名不能为空')
    return
  }
  
  nameSaving.value = true
  try {
    const res = await updateProfile({ name })
    const data = res.data?.data || res.data
    authStore.user = { ...authStore.user, name: data.name }
    localStorage.setItem('user', JSON.stringify(authStore.user))
    ElMessage.success('用户名已更新')
    settingsDialogVisible.value = false
  } catch (e) {
    // 错误已在拦截器中处理
  } finally {
    nameSaving.value = false
  }
}

async function savePassword() {
  const { old_password, new_password, confirm_password } = passwordForm.value
  
  if (!old_password) {
    ElMessage.warning('请输入当前密码')
    return
  }
  if (!new_password || new_password.length < 6) {
    ElMessage.warning('新密码至少需要6个字符')
    return
  }
  if (new_password !== confirm_password) {
    ElMessage.warning('两次输入的新密码不一致')
    return
  }
  
  passwordSaving.value = true
  try {
    await changePassword({ old_password, new_password })
    ElMessage.success('密码已更新')
    settingsDialogVisible.value = false
    passwordForm.value = { old_password: '', new_password: '', confirm_password: '' }
  } catch (e) {
    // 错误已在拦截器中处理
  } finally {
    passwordSaving.value = false
  }
}

onMounted(() => {
  // 如果 store 中没有用户信息，可以尝试从 token 解析或请求用户信息
  if (!authStore.user && authStore.token) {
    // 可以在这里添加获取用户信息的逻辑
  }
})
</script>

<style scoped>
.main-layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--page-bg);
}

.topbar {
  flex-shrink: 0;
  background: var(--card-bg);
  border-bottom: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
}

.topbar-inner {
  max-width: 1600px;
  margin: 0 auto;
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  text-decoration: none;
  color: var(--text-primary);
  transition: opacity 0.15s ease;
}

.brand:hover {
  opacity: 0.85;
}

.brand-logo {
  height: 28px;
  width: auto;
  display: block;
}

.nav {
  display: flex;
  align-items: center;
  gap: 4px;
}

.nav-link {
  padding: 8px 14px;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary);
  text-decoration: none;
  border-radius: var(--radius-sm);
  transition: color 0.15s ease, background 0.15s ease;
  display: flex;
  align-items: center;
  gap: 4px;
}

.nav-icon {
  font-size: 14px;
}

.nav-link:hover {
  color: var(--text-primary);
  background: var(--hover-bg);
}

.nav-link.router-link-active {
  color: var(--primary);
  background: var(--primary-bg);
}

.nav-divider {
  width: 1px;
  height: 20px;
  background: var(--border);
  margin: 0 8px;
}

/* 用户信息 */
.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 10px;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background 0.15s ease;
}

.user-info:hover {
  background: var(--hover-bg);
}

.user-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--primary) 0%, #6366f1 100%);
  display: flex;
  align-items: center;
  justify-content: center;
}

.avatar-text {
  color: #fff;
  font-size: 14px;
  font-weight: 600;
}

.user-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  max-width: 150px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dropdown-arrow {
  font-size: 12px;
  color: var(--text-tertiary);
  transition: transform 0.2s ease;
}

/* 下拉菜单样式 */
:deep(.el-dropdown-menu) {
  padding: 8px;
  min-width: 200px;
}

.dropdown-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  margin-bottom: 8px;
}

.dropdown-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--primary) 0%, #6366f1 100%);
  display: flex;
  align-items: center;
  justify-content: center;
}

.dropdown-avatar span {
  color: #fff;
  font-size: 16px;
  font-weight: 600;
}

.dropdown-user-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.dropdown-user-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.dropdown-user-email {
  font-size: 12px;
  color: var(--text-secondary);
}

:deep(.el-dropdown-menu__item) {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  font-size: 13px;
}

:deep(.el-dropdown-menu__item .el-icon) {
  font-size: 16px;
}

.main {
  flex: 1;
  max-width: 1600px;
  margin: 0 auto;
  width: 100%;
  padding: 28px 24px;
}

/* 设置弹窗样式：固定内容区高度，切换「修改用户名/修改密码」不改变窗体大小 */
.settings-dialog :deep(.el-dialog__body) {
  padding-bottom: 20px;
}
.settings-tabs :deep(.el-tabs__content) {
  min-height: 260px;
}
.settings-form {
  padding: 20px 0;
}

.info-text {
  color: var(--text-secondary);
  font-size: 14px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
  margin-top: 16px;
}
</style>
