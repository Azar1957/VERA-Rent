<template>
  <div class="auth-page">
    <div class="card auth-card">
      <h2>Вход в систему</h2>
      <form @submit.prevent="handleLogin">
        <div class="form-group">
          <label>Email</label>
          <input v-model="email" type="email" required placeholder="your@email.com" />
        </div>
        <div class="form-group">
          <label>Пароль</label>
          <input v-model="password" type="password" required />
        </div>
        <div v-if="needs2fa" class="form-group">
          <label>Код 2FA</label>
          <input v-model="totpCode" type="text" placeholder="123456" />
        </div>
        <p v-if="error" class="error-msg">{{ error }}</p>
        <button type="submit" class="btn-primary" style="width:100%;padding:.8rem">Войти</button>
      </form>
      <p class="mt-1 text-center">
        Нет аккаунта? <router-link to="/register">Зарегистрироваться</router-link>
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const email = ref('')
const password = ref('')
const totpCode = ref('')
const needs2fa = ref(false)
const error = ref('')

async function handleLogin() {
  error.value = ''
  try {
    await auth.login(email.value, password.value, totpCode.value)
    router.push('/')
  } catch (e) {
    const msg = e.response?.data
    if (msg?.requires_2fa) {
      needs2fa.value = true
      error.value = 'Введите код из приложения-аутентификатора'
    } else {
      error.value = msg?.error || 'Ошибка входа'
    }
  }
}
</script>

<style scoped>
.auth-page { display: flex; justify-content: center; padding-top: 3rem; }
.auth-card { width: 100%; max-width: 400px; }
.auth-card h2 { margin-bottom: 1.5rem; text-align: center; }
</style>
