<template>
  <div class="compare-page">
    <div class="compare-header">
      <h2>⚖️ Сравнение техники</h2>
      <p class="subtitle" v-if="items.length">{{ items.length }} единиц техники</p>
      <router-link to="/showcase" class="btn-secondary">← Вернуться к каталогу</router-link>
    </div>

    <div v-if="loading" class="loading-state"><div class="spinner"></div><p>Загрузка...</p></div>

    <div v-else-if="!items.length" class="empty-state card">
      <p>Нет техники для сравнения</p>
      <p class="subtitle">Добавьте технику из каталога, нажав кнопку ⚖️</p>
      <router-link to="/showcase" class="btn-primary mt-1" style="display:inline-block">Перейти к каталогу</router-link>
    </div>

    <div v-else class="compare-table-wrap">
      <table class="compare-table">
        <thead>
          <tr>
            <th class="label-col">Параметр</th>
            <th v-for="item in items" :key="item.id" class="item-col">
              <div class="item-header">
                <div class="item-image">
                  <img v-if="item.main_image || (item.photos && item.photos.length)" :src="item.main_image || item.photos[0]" />
                  <div v-else class="no-img">📷</div>
                </div>
                <h4>{{ item.title }}</h4>
                <router-link :to="`/showcase/${item.id}`" class="btn-link">Подробнее →</router-link>
                <button @click="removeItem(item.id)" class="btn-remove" title="Убрать">✕</button>
              </div>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in compareRows" :key="row.key" :class="{ highlight: row.highlight }">
            <td class="label-col">{{ row.label }}</td>
            <td v-for="item in items" :key="item.id" class="item-col" :class="{ best: row.bestIds && row.bestIds.includes(item.id) }">
              <span v-html="getDisplayValue(item, row)"></span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Add more button -->
    <div v-if="items.length && items.length < 4" class="add-more">
      <router-link to="/showcase" class="btn-secondary">+ Добавить ещё технику</router-link>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api'

const route = useRoute()
const router = useRouter()
const items = ref([])
const loading = ref(true)

const compareRows = computed(() => {
  if (!items.value.length) return []
  const rows = [
    { key: 'price_day', label: '💰 Цена/день (€)', type: 'price', field: 'price_day', altField: 'daily_rate', best: 'min' },
    { key: 'price_week', label: '💰 Цена/неделя (€)', type: 'price', field: 'price_week' },
    { key: 'price_month', label: '💰 Цена/месяц (€)', type: 'price', field: 'price_month', altField: 'monthly_rate' },
    { key: 'deposit', label: '🏦 Депозит (€)', type: 'price', field: 'deposit' },
    { key: 'category', label: '📂 Категория', type: 'category', field: 'category', altField: 'type' },
    { key: 'year', label: '📅 Год выпуска', type: 'number', field: 'year', best: 'max', highlight: true },
    { key: 'hours', label: '🕐 Моточасы', type: 'number', field: 'hours', best: 'min' },
    { key: 'power_kw', label: '⚡ Мощность (кВт)', type: 'number', field: 'power_kw', best: 'max', highlight: true },
    { key: 'weight_kg', label: '⚖️ Масса (кг)', type: 'weight', field: 'weight_kg' },
    { key: 'engine_type', label: '🔧 Двигатель', type: 'engine', field: 'engine_type' },
    { key: 'depth_capacity', label: '📏 Глубина/Грузоподъёмность', type: 'number', field: 'depth_capacity', best: 'max' },
    { key: 'has_gps', label: '📍 GPS-трекер', type: 'bool', field: 'has_gps' },
    { key: 'has_telematics', label: '📡 Телеметрия', type: 'bool', field: 'has_telematics' },
    { key: 'insurance', label: '🛡️ Страхование', type: 'bool', field: 'insurance_included' },
    { key: 'delivery', label: '🚚 Доставка', type: 'delivery', field: 'delivery' },
    { key: 'delivery_radius', label: '📍 Радиус доставки (км)', type: 'number', field: 'delivery_radius_km', best: 'max' },
    { key: 'location', label: '📍 Локация', type: 'text', field: 'location' },
    { key: 'image_count', label: '📷 Фотографий', type: 'number', field: 'image_count' },
  ]

  // Calculate best values
  rows.forEach(row => {
    if (row.best) {
      const vals = items.value.map(i => {
        const v = i[row.field] || i[row.altField] || 0
        return { id: i.id, val: Number(v) || 0 }
      }).filter(v => v.val > 0)
      if (vals.length > 1) {
        const bestVal = row.best === 'min' ? Math.min(...vals.map(v => v.val)) : Math.max(...vals.map(v => v.val))
        row.bestIds = vals.filter(v => v.val === bestVal).map(v => v.id)
      }
    }
  })

  return rows
})

const categoryLabels = {
  excavator: 'Экскаватор', loader: 'Погрузчик', bulldozer: 'Бульдозер', crane: 'Кран',
  dump_truck: 'Самосвал', vibroplate: 'Виброплита', aerial_platform: 'Вышка',
  generator: 'Генератор', other: 'Другое'
}
const engineLabels = { diesel: 'Дизель', electric: 'Электрический', hybrid: 'Гибрид', hydrogen: 'Водородный' }
const deliveryLabels = { included: 'Включена', separate: 'Отдельно', negotiable: 'По договорённости' }

function getDisplayValue(item, row) {
  const val = item[row.field] ?? item[row.altField] ?? ''
  switch (row.type) {
    case 'price': return val ? `€${Number(val).toLocaleString('de-DE')}` : '—'
    case 'number': return val || val === 0 ? String(val) : '—'
    case 'category': return categoryLabels[val] || val || '—'
    case 'engine': return engineLabels[val] || val || '—'
    case 'delivery': return deliveryLabels[val] || val || '—'
    case 'bool': return val ? '<span class="yes">✅ Да</span>' : '<span class="no">❌ Нет</span>'
    case 'weight': return val ? `${(val / 1000).toFixed(1)} т` : '—'
    case 'text': return val || '—'
    default: return val || '—'
  }
}

function removeItem(id) {
  items.value = items.value.filter(i => i.id !== id)
  const list = JSON.parse(localStorage.getItem('showcase_compare') || '[]')
  localStorage.setItem('showcase_compare', JSON.stringify(list.filter(i => i.id !== id)))
  if (!items.value.length) router.push('/showcase')
}

onMounted(async () => {
  const idsParam = route.query.ids
  let ids = []
  if (idsParam) {
    ids = idsParam.split(',').map(Number).filter(Boolean)
  } else {
    const list = JSON.parse(localStorage.getItem('showcase_compare') || '[]')
    ids = list.map(i => i.id)
  }

  if (!ids.length) { loading.value = false; return }

  try {
    // Try compare API
    try {
      const res = await api.post('/v1/showcase/compare', { ids })
      items.value = res.data.items || []
    } catch {
      // Fallback: load individually
      for (const id of ids.slice(0, 4)) {
        try {
          const res = await api.get(`/equipment/${id}`)
          items.value.push(res.data)
        } catch { /* skip */ }
      }
    }
  } catch (e) { console.error(e) }
  loading.value = false
})
</script>

<style scoped>
.compare-page { max-width: 1200px; margin: 0 auto; }
.compare-header { display: flex; align-items: center; gap: 1rem; margin-bottom: 1.5rem; flex-wrap: wrap; }
.compare-header h2 { margin: 0; }
.subtitle { color: var(--gray-600); font-size: .9rem; }
.btn-secondary { padding: .4rem .8rem; background: var(--gray-100); border: 1px solid var(--gray-300); border-radius: var(--radius); cursor: pointer; text-decoration: none; color: var(--gray-800); font-size: .85rem; }
.btn-link { color: var(--primary); text-decoration: none; font-size: .8rem; }

.loading-state { text-align: center; padding: 3rem; color: var(--gray-600); }
.spinner { width: 40px; height: 40px; border: 4px solid var(--gray-200); border-top-color: var(--primary); border-radius: 50%; animation: spin .8s linear infinite; margin: 0 auto 1rem; }
@keyframes spin { to { transform: rotate(360deg); } }

.empty-state { text-align: center; padding: 3rem; }

.compare-table-wrap { overflow-x: auto; }
.compare-table { width: 100%; border-collapse: collapse; background: white; border-radius: var(--radius); overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,.08); }
.compare-table th, .compare-table td { padding: .75rem 1rem; text-align: left; border-bottom: 1px solid var(--gray-100); font-size: .9rem; }
.label-col { width: 200px; min-width: 180px; font-weight: 500; color: var(--gray-600); background: var(--gray-50); position: sticky; left: 0; z-index: 1; }
.item-col { min-width: 200px; }
.item-header { text-align: center; }
.item-image { width: 120px; height: 90px; margin: 0 auto .5rem; border-radius: var(--radius); overflow: hidden; background: var(--gray-100); }
.item-image img { width: 100%; height: 100%; object-fit: cover; }
.no-img { display: flex; align-items: center; justify-content: center; height: 100%; font-size: 1.5rem; }
.item-header h4 { margin: .3rem 0; font-size: .95rem; }
.btn-remove { position: absolute; top: 4px; right: 4px; background: none; border: none; cursor: pointer; font-size: 1rem; color: var(--gray-600); }
.item-col { position: relative; }

tr.highlight td { background: #fffbeb; }
td.best { font-weight: 700; color: var(--success); background: #dcfce7 !important; }

.yes { color: var(--success); }
.no { color: var(--gray-600); }

.add-more { text-align: center; margin-top: 1.5rem; }

@media (max-width: 768px) {
  .label-col { min-width: 140px; font-size: .8rem; }
  .item-col { min-width: 160px; }
}
</style>
