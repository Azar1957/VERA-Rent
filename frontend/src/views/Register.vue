<template>
  <div class="auth-page">
    <div class="card auth-card">
      <h2>Регистрация</h2>
      <form @submit.prevent="handleRegister">
        <div class="form-group">
          <label>Email</label>
          <input v-model="email" type="email" required placeholder="your@email.com" />
        </div>
        <div class="form-group">
          <label>Пароль</label>
          <input v-model="password" type="password" required minlength="6" />
        </div>
        <div class="form-group">
          <label>Роль</label>
          <select v-model="role">
            <option value="renter">Арендатор</option>
            <option value="owner">Владелец техники</option>
          </select>
        </div>
        <div v-if="role === 'owner'" class="form-group">
          <label>Компания</label>
          <input v-model="company" type="text" placeholder="Название компании" />
        </div>
        <p v-if="error" class="error-msg">{{ error }}</p>
        <button type="submit" class="btn-primary" style="width:100%;padding:.8rem">Зарегистрироваться</button>
      </form>
      <p class="mt-1 text-center">
        Уже есть аккаунт? <router-link to="/login">Войти</router-link>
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
const role = ref('renter')
const company = ref('')
const error = ref('')

async function handleRegister() {
  error.value = ''
  try {
    await auth.register(email.value, password.value, role.value, company.value)
    router.push('/')
  } catch (e) {
    error.value = e.response?.data?.error || 'Ошибка регистрации'
  }
}
</script>

<style scoped>
.auth-page { display: flex; justify-content: center; padding-top: 3rem; }
.auth-card { width: 100%; max-width: 400px; }
.auth-card h2 { margin-bottom: 1.5rem; text-align: center; }
</style>
