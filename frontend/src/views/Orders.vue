<template>
  <div>
    <h2 class="mb-1">Мои заказы</h2>
    <div v-if="loading" class="text-center">Загрузка...</div>
    <div v-else>
      <div v-for="order in orders" :key="order.id" class="card">
        <div style="display:flex;justify-content:space-between;align-items:center">
          <h3>Заказ #{{ order.id }}</h3>
          <span :class="statusBadge(order.status)" class="badge">{{ order.status }}</span>
        </div>
        <p>Техника ID: {{ order.equipment_id }}</p>
        <p>{{ order.start_date }} → {{ order.end_date }}</p>
        <p>Сумма: €{{ order.total_price }}</p>
        <div class="mt-1" v-if="auth.isOwner">
          <button v-if="order.status==='pending'" @click="confirm(order.id)" class="btn-primary">Подтвердить</button>
          <button v-if="order.status==='confirmed'" @click="activate(order.id)" class="btn-primary">Передать технику</button>
          <button v-if="order.status==='returned'" @click="complete(order.id)" class="btn-primary">Завершить</button>
        </div>
        <div class="mt-1" v-if="auth.isRenter">
          <button v-if="order.status==='active'" @click="returnEq(order.id)" class="btn-primary">Вернуть технику</button>
        </div>
      </div>
      <p v-if="!orders.length" class="text-center">Нет заказов</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/api'

const auth = useAuthStore()
const orders = ref([])
const loading = ref(true)

function statusBadge(s) {
  const map = { pending: 'badge-warning', confirmed: 'badge-info', active: 'badge-success', returned: 'badge-warning', completed: 'badge-success', cancelled: 'badge-danger' }
  return map[s] || 'badge-info'
}

async function load() {
  loading.value = true
  const { data } = await api.get('/orders')
  orders.value = data
  loading.value = false
}

async function confirm(id) { await api.post(`/orders/${id}/confirm`, { action: 'confirm' }); load() }
async function activate(id) { await api.post(`/orders/${id}/activate`); load() }
async function returnEq(id) { await api.post(`/orders/${id}/return`); load() }
async function complete(id) {
  await api.post(`/orders/${id}/complete`, { renter_rating: { acc: 80, fin: 85, perf: 90 } })
  load()
}

onMounted(load)
</script>
