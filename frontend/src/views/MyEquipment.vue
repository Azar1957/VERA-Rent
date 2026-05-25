<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center" class="mb-1">
      <h2>Моя техника</h2>
      <button @click="showForm = !showForm" class="btn-primary">+ Добавить</button>
    </div>

    <div v-if="showForm" class="card mb-1">
      <h3>Новое объявление</h3>
      <form @submit.prevent="create">
        <div class="form-group">
          <label>Название</label>
          <input v-model="form.title" required placeholder="Экскаватор CAT 320" />
        </div>
        <div class="form-group">
          <label>Тип</label>
          <select v-model="form.type">
            <option value="excavator">Экскаватор</option>
            <option value="crane">Кран</option>
            <option value="bulldozer">Бульдозер</option>
            <option value="loader">Погрузчик</option>
            <option value="dump_truck">Самосвал</option>
            <option value="generator">Генератор</option>
            <option value="other">Другое</option>
          </select>
        </div>
        <div class="form-group">
          <label>Цена/день (€)</label>
          <input v-model.number="form.daily_rate" type="number" required />
        </div>
        <div class="form-group">
          <label>Локация</label>
          <input v-model="form.location" placeholder="Berlin, Germany" />
        </div>
        <div class="form-group">
          <label>Описание</label>
          <textarea v-model="form.description" rows="3"></textarea>
        </div>
        <button type="submit" class="btn-primary">Создать</button>
      </form>
    </div>

    <div class="grid">
      <div v-for="eq in equipment" :key="eq.id" class="card">
        <h3>{{ eq.title }}</h3>
        <span class="badge badge-info">{{ eq.type }}</span>
        <p>€{{ eq.daily_rate }}/день | {{ eq.location }}</p>
        <p><span :class="eq.status==='available'?'badge badge-success':'badge badge-warning'">{{ eq.status }}</span></p>
      </div>
    </div>
    <p v-if="!equipment.length" class="text-center mt-1">У вас пока нет техники</p>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api'

const equipment = ref([])
const showForm = ref(false)
const form = ref({ title: '', type: 'excavator', daily_rate: 0, location: '', description: '' })

async function load() {
  const { data } = await api.get('/equipment')
  equipment.value = data
}

async function create() {
  await api.post('/equipment', form.value)
  form.value = { title: '', type: 'excavator', daily_rate: 0, location: '', description: '' }
  showForm.value = false
  load()
}

onMounted(load)
</script>
