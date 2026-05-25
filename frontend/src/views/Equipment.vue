<template>
  <div>
    <h2 class="mb-1">Каталог техники</h2>
    <div class="filters card">
      <div style="display:flex;gap:1rem;flex-wrap:wrap">
        <input v-model="filters.type" placeholder="Тип (excavator, crane...)" />
        <input v-model="filters.location" placeholder="Локация" />
        <input v-model="filters.max_daily_rate" type="number" placeholder="Макс. цена/день" />
        <button @click="loadEquipment" class="btn-primary">Поиск</button>
      </div>
    </div>
    <div v-if="loading" class="text-center mt-2">Загрузка...</div>
    <div v-else class="grid mt-1">
      <div v-for="eq in equipment" :key="eq.id" class="card equipment-card">
        <h3>{{ eq.title }}</h3>
        <p class="eq-type"><span class="badge badge-info">{{ eq.type }}</span></p>
        <p>📍 {{ eq.location || 'Не указано' }}</p>
        <p class="eq-price">€{{ eq.daily_rate }}/день</p>
        <p v-if="eq.description" class="eq-desc">{{ eq.description }}</p>
        <router-link :to="`/equipment/${eq.id}`" class="btn-primary" style="display:inline-block;margin-top:.5rem">
          Подробнее
        </router-link>
      </div>
      <p v-if="!equipment.length && !loading" class="text-center">Техника не найдена</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api'

const equipment = ref([])
const loading = ref(false)
const filters = ref({ type: '', location: '', max_daily_rate: '' })

async function loadEquipment() {
  loading.value = true
  try {
    const params = {}
    if (filters.value.type) params.type = filters.value.type
    if (filters.value.location) params.location = filters.value.location
    if (filters.value.max_daily_rate) params.max_daily_rate = filters.value.max_daily_rate
    const { data } = await api.get('/equipment', { params })
    equipment.value = data
  } catch (e) {
    console.error(e)
  }
  loading.value = false
}

onMounted(loadEquipment)
</script>

<style scoped>
.filters input { padding: .5rem; border: 1px solid var(--gray-300); border-radius: var(--radius); }
.equipment-card h3 { margin-bottom: .3rem; }
.eq-type { margin-bottom: .3rem; }
.eq-price { font-size: 1.2rem; font-weight: 700; color: var(--primary); margin: .3rem 0; }
.eq-desc { color: var(--gray-600); font-size: .9rem; }
</style>
