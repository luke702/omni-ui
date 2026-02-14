<template>
  <div class="auth-page">
    <div class="auth-layout">
      <div class="auth-brand" ref="brandRef">
        <canvas ref="canvasRef" class="auth-particle-canvas" aria-hidden="true"></canvas>
        <div class="auth-brand-content">
          <div class="auth-cover-wrap">
            <img :src="omniuiCover" alt="omniUI" class="auth-cover" />
          </div>
          <p class="auth-slogan">一站式 UI 自动化测试，录制即用例，执行即回归</p>
        </div>
      </div>
      <div class="auth-right">
        <div class="auth-card">
          <router-link to="/projects" class="auth-logo-link">
            <img src="/logo.svg" alt="omniUI" class="auth-logo" />
          </router-link>
          <h1 class="auth-title">欢迎回来</h1>
          <p class="auth-desc">登录 omniUI 以继续</p>
          <el-form :model="form" :rules="rules" @submit.prevent="onSubmit" class="auth-form">
            <el-form-item prop="email">
              <el-input v-model="form.email" type="email" placeholder="邮箱" size="large" />
            </el-form-item>
            <el-form-item prop="password">
              <el-input v-model="form.password" type="password" show-password placeholder="密码" size="large" @keyup.enter="onSubmit" />
            </el-form-item>
            <el-form-item class="auth-actions">
              <el-button type="primary" native-type="submit" :loading="loading" size="large" class="submit-btn">登录</el-button>
              <router-link to="/register" class="auth-link">注册账号</router-link>
            </el-form-item>
          </el-form>
        </div>
        <footer class="auth-footer">
          © {{ new Date().getFullYear() }} omniUI · 一站式 UI 自动化测试
        </footer>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElMessage } from 'element-plus'
import omniuiCover from '@/assets/omniui-cover.svg'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const loading = ref(false)
const showExpiredMessage = ref(false)
const brandRef = ref(null)
const canvasRef = ref(null)
let animId = 0
let particles = []
const PARTICLE_COUNT = 70
const CONNECT_DIST = 120

function initParticles(w, h) {
  particles = []
  for (let i = 0; i < PARTICLE_COUNT; i++) {
    particles.push({
      x: Math.random() * w,
      y: Math.random() * h,
      vx: (Math.random() - 0.5) * 0.4,
      vy: (Math.random() - 0.5) * 0.4,
      r: Math.random() * 1.5 + 0.5,
    })
  }
}

function runParticles() {
  const canvas = canvasRef.value
  const container = brandRef.value
  if (!canvas || !container) return
  const ctx = canvas.getContext('2d')
  const w = container.clientWidth
  const h = container.clientHeight
  const dpr = window.devicePixelRatio || 1
  canvas.width = w * dpr
  canvas.height = h * dpr
  canvas.style.width = w + 'px'
  canvas.style.height = h + 'px'
  ctx.scale(dpr, dpr)
  initParticles(w, h)

  function draw() {
    ctx.clearRect(0, 0, w, h)
    for (let i = 0; i < particles.length; i++) {
      const p = particles[i]
      p.x += p.vx
      p.y += p.vy
      if (p.x < 0 || p.x > w) p.vx *= -1
      if (p.y < 0 || p.y > h) p.vy *= -1
      p.x = Math.max(0, Math.min(w, p.x))
      p.y = Math.max(0, Math.min(h, p.y))
      ctx.beginPath()
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2)
      ctx.fillStyle = 'rgba(51, 65, 93, 0.2)'
      ctx.fill()
    }
    for (let i = 0; i < particles.length; i++) {
      for (let j = i + 1; j < particles.length; j++) {
        const dx = particles[i].x - particles[j].x
        const dy = particles[i].y - particles[j].y
        const dist = Math.hypot(dx, dy)
        if (dist < CONNECT_DIST) {
          ctx.beginPath()
          ctx.moveTo(particles[i].x, particles[i].y)
          ctx.lineTo(particles[j].x, particles[j].y)
          ctx.strokeStyle = `rgba(51, 65, 93, ${0.12 * (1 - dist / CONNECT_DIST)})`
          ctx.lineWidth = 0.8
          ctx.stroke()
        }
      }
    }
    animId = requestAnimationFrame(draw)
  }
  draw()
}

onMounted(() => {
  if (route.query.expired === '1') {
    showExpiredMessage.value = true
    ElMessage.warning('登录已过期，请重新登录')
  }
  setTimeout(runParticles, 50)
  window.addEventListener('resize', runParticles)
})
onUnmounted(() => {
  window.removeEventListener('resize', runParticles)
  if (animId) cancelAnimationFrame(animId)
})
const form = reactive({ email: 'admin@vip.com', password: 'Aa123456' })
const rules = {
  email: [{ required: true, message: '请输入邮箱', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function onSubmit() {
  loading.value = true
  try {
    await auth.login(form.email, form.password)
    ElMessage.success('登录成功')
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
  background: var(--page-bg);
}

.auth-layout {
  display: flex;
  width: 100%;
  max-width: 960px;
  min-height: 560px;
  background: var(--card-bg);
  border-radius: var(--radius-xl);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-xl);
  overflow: hidden;
}

.auth-brand {
  flex: 1;
  min-width: 0;
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 40px;
  background: linear-gradient(165deg, var(--page-bg) 0%, var(--hover-bg) 100%);
  overflow: hidden;
}
.auth-particle-canvas {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
  height: 100%;
  display: block;
  pointer-events: none;
}
.auth-brand-content {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.auth-cover-wrap {
  animation: cover-enter 0.6s cubic-bezier(0.22, 1, 0.36, 1), cover-float 5s ease-in-out infinite;
  animation-fill-mode: both;
}
.auth-cover {
  width: 100%;
  max-width: 340px;
  height: auto;
  display: block;
}
.auth-slogan {
  margin: 28px 0 0;
  font-size: 14px;
  color: var(--text-secondary);
  text-align: center;
  line-height: 1.6;
  max-width: 300px;
  animation: slogan-enter 0.5s ease-out 0.25s both;
}
@keyframes cover-enter {
  from {
    opacity: 0;
    transform: scale(0.96) translateY(12px);
  }
  to {
    opacity: 1;
    transform: scale(1) translateY(0);
  }
}
@keyframes cover-float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-8px); }
}
@keyframes slogan-enter {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.auth-right {
  width: 400px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 40px;
}
.auth-card {
  width: 100%;
  max-width: 320px;
}
.auth-logo-link {
  display: block;
  margin-bottom: 24px;
}
.auth-logo {
  height: 36px;
  width: auto;
  display: block;
}
.auth-title {
  margin: 0 0 6px;
  font-size: 22px;
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: -0.02em;
}
.auth-desc {
  margin: 0 0 28px;
  font-size: 14px;
  color: var(--text-secondary);
}
.auth-form :deep(.el-form-item) { margin-bottom: 20px; }
.auth-form :deep(.el-input__wrapper) {
  border-radius: var(--radius-md);
  box-shadow: 0 0 0 1px var(--border);
}
.auth-form :deep(.el-input__wrapper:hover),
.auth-form :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 2px var(--primary);
}
.auth-actions { margin-bottom: 0; margin-top: 10px; }
.submit-btn {
  width: 100%;
  border-radius: var(--radius-md);
  font-weight: 500;
  height: 44px;
}
.auth-link {
  display: block;
  margin-top: 18px;
  text-align: center;
  font-size: 13px;
  color: var(--text-secondary);
  text-decoration: none;
  transition: color 0.15s ease;
}
.auth-link:hover { color: var(--primary); }

.auth-footer {
  margin-top: 36px;
  font-size: 12px;
  color: var(--text-tertiary);
}

@media (max-width: 768px) {
  .auth-layout {
    flex-direction: column;
    max-width: 420px;
  }
  .auth-brand {
    padding: 32px 24px 24px;
  }
  .auth-cover { max-width: 240px; }
  .auth-slogan { margin-top: 16px; font-size: 13px; }
  .auth-right {
    width: 100%;
    padding: 24px 24px 32px;
  }
}
</style>
