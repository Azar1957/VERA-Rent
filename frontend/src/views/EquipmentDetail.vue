<template>
  <div v-if="eq" class="card">
    <h2>{{ eq.title }}</h2>
    <span class="badge badge-info">{{ eq.type }}</span>
    <p class="mt-1">📍 {{ eq.location }}</p>
    <p>{{ eq.description }}</p>
    <div class="pricing mt-1">
      <p v-if="eq.hourly_rate">⏱ €{{ eq.hourly_rate }}/час</p>
      <p v-if="eq.daily_rate"><strong>📅 €{{ eq.daily_rate }}/день</strong></p>
      <p v-if="eq.monthly_rate">🗓 €{{ eq.monthly_rate }}/месяц</p>
    </div>

    <div v-if="auth.isRenter" class="mt-2 card" style="background:var(--gray-100)">
      <h3>Забронировать</h3>
      <form @submit.prevent="book">
        <div class="form-group">
          <label>Дата начала</label>
          <input v-model="startDate" type="date" required />
        </div>
        <div class="form-group">
          <label>Дата окончания</label>
          <input v-model="endDate" type="date" required />
        </div>
        <p v-if="error" class="error-msg">{{ error }}</p>
        <p v-if="success" style="color:var(--success)">{{ success }}</p>
        <button type="submit" class="btn-primary">Забронировать</button>
      </form>
    </div>
  </div>
  <div v-else class="text-center mt-2">Загрузка...</div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import api from '@/api'

const route = useRoute()
const auth = useAuthStore()
const eq = ref(null)
const startDate = ref('')
const endDate = ref('')
const error = ref('')
const success = ref('')

onMounted(async () => {
  const { data } = await api.get(`/equipment/${route.params.id}`)
  eq.value = data
})

async function book() {
  error.value = ''
  success.value = ''
  try {
    const days = Math.ceil((new Date(endDate.value) - new Date(startDate.value)) / 86400000)
    const total = days * (eq.value.daily_rate || 0)
    await api.post('/orders', {
      equipment_id: eq.value.id,
      start_date: startDate.value,
      end_date: endDate.value,
      total_price: total
    })
    success.value = `Заказ создан! Итого: €${total} за ${days} дней`
  } catch (e) {
    error.value = e.response?.data?.error || 'Ошибка бронирования'
  }
}
</script>
