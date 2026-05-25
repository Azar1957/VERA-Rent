<template>
  <div id="app">
    <nav class="navbar">
      <router-link to="/" class="logo">VERA<span class="logo-accent">-Rent</span></router-link>
      <div class="nav-links">
        <router-link to="/showcase">Витрина</router-link>
        <router-link to="/equipment">Каталог</router-link>
        <router-link to="/dashboard">Дашборд</router-link>
        <template v-if="auth.isLoggedIn">
          <router-link to="/orders">Заказы</router-link>
          <router-link to="/chat">Чат-бот</router-link>
          <template v-if="auth.isOwner">
            <router-link to="/my-equipment">Моя техника</router-link>
            <router-link to="/showcase/add" class="btn-add-equip">+ Добавить</router-link>
          </template>
          <router-link to="/profile">Профиль</router-link>
          <button @click="logout" class="btn-logout">Выход</button>
        </template>
        <template v-else>
          <router-link to="/login">Вход</router-link>
          <router-link to="/register" class="btn-primary">Регистрация</router-link>
        </template>
      </div>
    </nav>
    <main :class="{ container: !isHomePage }">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useRouter, useRoute } from 'vue-router'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const isHomePage = computed(() => route.path === '/')

function logout() {
  auth.logout()
  router.push('/login')
}
</script>

<style scoped>
.logo {
  font-size: 1.6rem;
  font-weight: 800;
  text-decoration: none;
  letter-spacing: -0.5px;
  background: linear-gradient(135deg, #f39c12, #e67e22);
  background-clip: text;
  -webkit-background-clip: text;
  color: transparent;
}

.logo-accent {
  color: #e67e22;
  background: none;
  -webkit-background-clip: unset;
  background-clip: unset;
}

.btn-add-equip {
  background: #16a34a;
  color: white !important;
  padding: .35rem .7rem;
  border-radius: var(--radius);
  text-decoration: none;
  font-weight: 500;
  font-size: .85rem;
  transition: background .2s;
}

.btn-add-equip:hover {
  background: #15803d;
}
</style>
