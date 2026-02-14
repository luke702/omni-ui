<template>
  <div class="main-layout">
    <header class="topbar">
      <router-link to="/projects" class="brand">自动化测试平台</router-link>
      <nav class="nav">
        <router-link to="/projects" class="nav-link">项目管理</router-link>
        <button type="button" class="nav-btn" @click="logout">退出</button>
      </nav>
    </header>
    <main class="main">
      <slot />
    </main>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()

function logout() {
  auth.logout()
  router.push('/login')
}
</script>

<style scoped>
.main-layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--page-bg, #f8fafc);
}
.topbar {
  height: 52px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  background: #fff;
  border-bottom: 1px solid var(--border, #e2e8f0);
}
.brand {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary, #0f172a);
  text-decoration: none;
  letter-spacing: -0.02em;
}
.brand:hover {
  color: var(--primary, #334155);
}
.nav {
  display: flex;
  align-items: center;
  gap: 8px;
}
.nav-link {
  padding: 6px 12px;
  font-size: 13px;
  color: var(--text-secondary, #64748b);
  text-decoration: none;
  border-radius: 6px;
}
.nav-link:hover,
.nav-link.router-link-active {
  color: var(--primary, #334155);
  background: var(--hover-bg, #f1f5f9);
}
.nav-btn {
  padding: 6px 12px;
  font-size: 13px;
  color: var(--text-secondary, #64748b);
  background: none;
  border: none;
  border-radius: 6px;
  cursor: pointer;
}
.nav-btn:hover {
  color: var(--text-primary, #0f172a);
  background: var(--hover-bg, #f1f5f9);
}
.main {
  flex: 1;
  padding: 24px;
}
</style>
