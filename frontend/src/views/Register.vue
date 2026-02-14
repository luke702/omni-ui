<template>
  <div class="auth-page">
    <div class="auth-card">
      <h1 class="auth-title">注册</h1>
      <p class="auth-desc">创建账号以使用自动化测试</p>
      <el-form :model="form" :rules="rules" @submit.prevent="onSubmit" class="auth-form">
        <el-form-item prop="email">
          <el-input v-model="form.email" type="email" placeholder="邮箱" size="large" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" show-password placeholder="密码" size="large" />
        </el-form-item>
        <el-form-item prop="name">
          <el-input v-model="form.name" placeholder="姓名（可选）" size="large" />
        </el-form-item>
        <el-form-item class="auth-actions">
          <el-button type="primary" native-type="submit" :loading="loading" size="large" class="submit-btn">注册</el-button>
          <router-link to="/login" class="auth-link">已有账号，去登录</router-link>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElMessage } from 'element-plus'

const router = useRouter()
const auth = useAuthStore()
const loading = ref(false)
const form = reactive({ email: '', password: '', name: '' })
const rules = {
  email: [{ required: true, message: '请输入邮箱', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function onSubmit() {
  loading.value = true
  try {
    await auth.register(form.email, form.password, form.name)
    ElMessage.success('注册成功')
    router.push('/projects')
  } catch (e) {}
  finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: var(--page-bg, #f8fafc);
}
.auth-card {
  width: 100%;
  max-width: 360px;
  padding: 40px 36px;
  background: #fff;
  border-radius: 12px;
  border: 1px solid var(--border, #e2e8f0);
  box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
.auth-title {
  margin: 0 0 4px;
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: -0.02em;
}
.auth-desc {
  margin: 0 0 28px;
  font-size: 13px;
  color: var(--text-secondary);
}
.auth-form :deep(.el-form-item) { margin-bottom: 18px; }
.auth-form :deep(.el-input__wrapper) { border-radius: 8px; }
.auth-actions { margin-bottom: 0; margin-top: 8px; }
.submit-btn { width: 100%; border-radius: 8px; font-weight: 500; }
.auth-link {
  display: block;
  margin-top: 16px;
  text-align: center;
  font-size: 13px;
  color: var(--text-secondary);
  text-decoration: none;
}
.auth-link:hover { color: var(--primary); }
</style>
