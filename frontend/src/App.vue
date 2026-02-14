<template>
  <template v-if="showLayout">
    <MainLayout>
      <router-view />
    </MainLayout>
  </template>
  <router-view v-else />
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import MainLayout from '@/layouts/MainLayout.vue'

const route = useRoute()
const auth = useAuthStore()

const showLayout = computed(() => {
  if (!auth.isAuthenticated) return false
  return route.name !== 'Login' && route.name !== 'Register'
})
</script>

<style>
@import '@/assets/global.css';
</style>
