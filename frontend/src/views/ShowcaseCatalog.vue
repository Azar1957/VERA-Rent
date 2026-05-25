<template>
  <div class="showcase">
    <div class="showcase-header">
      <h2>🏗️ Витрина техники</h2>
      <p class="subtitle">Найдите строительную технику для аренды</p>
    </div>

    <!-- Search bar -->
    <div class="search-bar card">
      <div class="search-row">
        <div class="search-input-wrap">
          <span class="search-icon">🔍</span>
          <input
            v-model="searchQuery"
            type="text"
            placeholder="Поиск по названию, описанию..."
            @keyup.enter="doSearch"
            class="search-input"
          />
        </div>
        <button @click="doSearch" class="btn-primary btn-search">Найти</button>
        <button @click="showFilters = !showFilters" class="btn-filter" :class="{ active: showFilters }">
          ⚙️ Фильтры {{ activeFilterCount ? `(${activeFilterCount})` : '' }}
        </button>
      </div>
    </div>

    <!-- Filters panel -->
    <transition name="slide">
      <div v-if="showFilters" class="filters-panel card">
        <div class="filters-grid">
          <div class="form-group">
            <label>Категория</label>
            <select v-model="filters.category">
              <option value="">Все категории</option>
              <option v-for="cat in categories" :key="cat.value" :value="cat.value">{{ cat.label }}</option>
            </select>
          </div>
          <div class="form-group">
            <label>Цена за день (€)</label>
            <div class="range-inputs">
              <input v-model.number="filters.min_price" type="number" placeholder="от" min="0" />
              <span>—</span>
              <input v-model.number="filters.max_price" type="number" placeholder="до" min="0" />
            </div>
          </div>
          <div class="form-group">
            <label>Год выпуска (от)</label>
            <input v-model.number="filters.min_year" type="number" placeholder="2015" min="1950" max="2030" />
          </div>
          <div class="form-group">
            <label>Локация</label>
            <input v-model="filters.location" placeholder="Город, страна..." />
          </div>
          <div class="form-group">
            <label>Радиус поиска (км)</label>
            <input v-model.number="filters.radius_km" type="number" placeholder="100" min="0" max="1000" />
          </div>
          <div class="form-group">
            <label>Сортировка</label>
            <select v-model="filters.sort_by">
              <option value="created_at">По новизне</option>
              <option value="price_asc">Цена ↑</option>
              <option value="price_desc">Цена ↓</option>
              <option value="year_desc">Год ↓</option>
              <option value="views">По популярности</option>
            </select>
          </div>
          <div class="form-group checkbox-group">
            <label class="checkbox-label">
              <input type="checkbox" v-model="filters.has_gps" />
              <span>GPS-трекер</span>
            </label>
            <label class="checkbox-label">
              <input type="checkbox" v-model="filters.has_telematics" />
              <span>Телеметрия</span>
            </label>
          </div>
        </div>
        <div class="filters-actions">
          <button @click="doSearch" class="btn-primary">Применить</button>
          <button @click="resetFilters" class="btn-secondary">Сбросить</button>
        </div>
      </div>
    </transition>

    <!-- Results info -->
    <div class="results-info" v-if="!loading">
      <span>Найдено: <strong>{{ total }}</strong> единиц техники</span>
      <div class="view-toggle">
        <button @click="viewMode = 'grid'" :class="{ active: viewMode === 'grid' }" title="Сетка">▦</button>
        <button @click="viewMode = 'list'" :class="{ active: viewMode === 'list' }" title="Список">☰</button>
      </div>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="loading-state">
      <div class="spinner"></div>
      <p>Загрузка техники...</p>
    </div>

    <!-- Equipment grid -->
    <div v-else :class="viewMode === 'grid' ? 'equipment-grid' : 'equipment-list'">
      <div
        v-for="eq in equipment"
        :key="eq.id"
        class="equipment-card card"
        :class="{ 'list-card': viewMode === 'list' }"
      >
        <!-- Image -->
        <div class="card-image" @click="goToDetail(eq.id)">
          <img
            v-if="eq.main_image || (eq.photos && eq.photos.length)"
            :src="eq.main_image || eq.photos[0]"
            :alt="eq.title"
            loading="lazy"
          />
          <div v-else class="no-image">
            <span>📷</span>
            <small>Нет фото</small>
          </div>
          <div class="card-badges">
            <span v-if="eq.has_gps" class="badge badge-info" title="GPS-трекер">📍 GPS</span>
            <span v-if="eq.insurance_included" class="badge badge-success" title="Страхование включено">🛡️</span>
            <span v-if="eq.delivery === 'included'" class="badge badge-info" title="Доставка включена">🚚</span>
          </div>
          <div v-if="eq.image_count" class="image-count">📷 {{ eq.image_count }}</div>
        </div>

        <!-- Content -->
        <div class="card-content">
          <div class="card-header-row">
            <span class="badge badge-info category-badge">{{ getCategoryLabel(eq.category || eq.type) }}</span>
            <span v-if="eq.year" class="year-tag">{{ eq.year }} г.</span>
          </div>
          <h3 class="card-title" @click="goToDetail(eq.id)">{{ eq.title }}</h3>
          <p class="card-location" v-if="eq.location">📍 {{ eq.location }}</p>
          <p class="card-location" v-if="eq._distance_km">🗺️ {{ eq._distance_km }} км от вас</p>

          <div class="card-specs" v-if="eq.power_kw || eq.weight_kg || eq.hours">
            <span v-if="eq.power_kw" title="Мощность">⚡ {{ eq.power_kw }} кВт</span>
            <span v-if="eq.weight_kg" title="Масса">⚖️ {{ (eq.weight_kg / 1000).toFixed(1) }} т</span>
            <span v-if="eq.hours" title="Моточасы">🕐 {{ eq.hours }} ч</span>
          </div>

          <div class="card-price">
            <span class="price-main">€{{ formatPrice(eq.price_day || eq.daily_rate) }}</span>
            <span class="price-period">/день</span>
          </div>

          <div class="card-actions">
            <router-link :to="`/showcase/${eq.id}`" class="btn-primary btn-sm">Подробнее</router-link>
            <button
              @click.stop="toggleCompare(eq)"
              class="btn-compare"
              :class="{ active: isInCompare(eq.id) }"
              title="Добавить к сравнению"
            >
              ⚖️
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Empty state -->
    <div v-if="!loading && !equipment.length" class="empty-state card">
      <p>🔍 Техника не найдена</p>
      <p class="subtitle">Попробуйте изменить параметры поиска</p>
    </div>

    <!-- Pagination -->
    <div v-if="hasMore && !loading" class="pagination">
      <button @click="loadMore" class="btn-secondary btn-load-more">
        Показать ещё ({{ total - equipment.length }} осталось)
      </button>
    </div>

    <!-- Compare bar -->
    <transition name="slide-up">
      <div v-if="compareList.length > 0" class="compare-bar">
        <div class="compare-bar-content">
          <span>Сравнение: {{ compareList.length }} / 4</span>
          <div class="compare-items">
            <span v-for="item in compareList" :key="item.id" class="compare-chip">
              {{ item.title.substring(0, 20) }}
              <button @click="removeFromCompare(item.id)">✕</button>
            </span>
          </div>
          <router-link
            :to="{ path: '/showcase/compare', query: { ids: compareList.map(i => i.id).join(',') } }"
            class="btn-primary btn-sm"
          >
            Сравнить
          </router-link>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api'

const router = useRouter()

const equipment = ref([])
const loading = ref(false)
const total = ref(0)
const hasMore = ref(false)
const showFilters = ref(false)
const viewMode = ref('grid')
const searchQuery = ref('')
const compareList = ref(JSON.parse(localStorage.getItem('showcase_compare') || '[]'))

const categories = [
  { value: 'excavator', label: '🏗️ Экскаватор' },
  { value: 'loader', label: '🚜 Погрузчик' },
  { value: 'bulldozer', label: '🚧 Бульдозер' },
  { value: 'crane', label: '🏗️ Кран' },
  { value: 'dump_truck', label: '🚛 Самосвал' },
  { value: 'vibroplate', label: '📳 Виброплита' },
  { value: 'aerial_platform', label: '🔝 Вышка' },
  { value: 'generator', label: '⚡ Генератор' },
  { value: 'concrete_mixer', label: '🔄 Бетоносмеситель' },
  { value: 'roller', label: '🛞 Каток' },
  { value: 'grader', label: '🛣️ Грейдер' },
  { value: 'telehandler', label: '📦 Телескопический погрузчик' },
  { value: 'mini_excavator', label: '🔧 Мини-экскаватор' },
  { value: 'other', label: '📋 Другое' },
]

const filters = ref({
  category: '',
  min_price: null,
  max_price: null,
  min_year: null,
  location: '',
  radius_km: null,
  sort_by: 'created_at',
  has_gps: false,
  has_telematics: false,
})

const currentOffset = ref(0)
const pageLimit = 20

const activeFilterCount = computed(() => {
  let count = 0
  if (filters.value.category) count++
  if (filters.value.min_price) count++
  if (filters.value.max_price) count++
  if (filters.value.min_year) count++
  if (filters.value.location) count++
  if (filters.value.radius_km) count++
  if (filters.value.has_gps) count++
  if (filters.value.has_telematics) count++
  return count
})

function getCategoryLabel(cat) {
  const found = categories.find(c => c.value === cat)
  return found ? found.label : cat || 'Другое'
}

function formatPrice(price) {
  return Number(price || 0).toLocaleString('de-DE')
}

async function loadEquipment(append = false) {
  loading.value = true
  try {
    const params = {
      offset: currentOffset.value,
      limit: pageLimit,
      sort_by: filters.value.sort_by,
    }
    if (searchQuery.value) params.q = searchQuery.value
    if (filters.value.category) params.category = filters.value.category
    if (filters.value.min_price) params.min_price = filters.value.min_price
    if (filters.value.max_price) params.max_price = filters.value.max_price
    if (filters.value.min_year) params.min_year = filters.value.min_year
    if (filters.value.location) params.location = filters.value.location
    if (filters.value.radius_km) params.radius_km = filters.value.radius_km
    if (filters.value.has_gps) params.has_gps = true
    if (filters.value.has_telematics) params.has_telematics = true

    // Try showcase API first, fallback to legacy
    let data
    try {
      const res = await api.get('/v1/showcase/equipment', { params })
      data = res.data
    } catch {
      // Fallback to legacy API
      const legacyParams = {}
      if (filters.value.category) legacyParams.type = filters.value.category
      if (filters.value.location) legacyParams.location = filters.value.location
      if (filters.value.max_price) legacyParams.max_daily_rate = filters.value.max_price
      const res = await api.get('/equipment', { params: legacyParams })
      data = { items: res.data, total: res.data.length, has_more: false }
    }

    if (append) {
      equipment.value.push(...(data.items || data))
    } else {
      equipment.value = data.items || data
    }
    total.value = data.total || equipment.value.length
    hasMore.value = data.has_more || false
  } catch (e) {
    console.error('Failed to load equipment:', e)
  }
  loading.value = false
}

function doSearch() {
  currentOffset.value = 0
  loadEquipment(false)
}

function loadMore() {
  currentOffset.value += pageLimit
  loadEquipment(true)
}

function resetFilters() {
  filters.value = {
    category: '',
    min_price: null,
    max_price: null,
    min_year: null,
    location: '',
    radius_km: null,
    sort_by: 'created_at',
    has_gps: false,
    has_telematics: false,
  }
  searchQuery.value = ''
  doSearch()
}

function goToDetail(id) {
  router.push(`/showcase/${id}`)
}

// Compare functionality
function toggleCompare(eq) {
  const idx = compareList.value.findIndex(i => i.id === eq.id)
  if (idx >= 0) {
    compareList.value.splice(idx, 1)
  } else if (compareList.value.length < 4) {
    compareList.value.push({ id: eq.id, title: eq.title })
  }
  localStorage.setItem('showcase_compare', JSON.stringify(compareList.value))
}

function isInCompare(id) {
  return compareList.value.some(i => i.id === id)
}

function removeFromCompare(id) {
  compareList.value = compareList.value.filter(i => i.id !== id)
  localStorage.setItem('showcase_compare', JSON.stringify(compareList.value))
}

onMounted(() => {
  loadEquipment()
})
</script>

<style scoped>
.showcase-header {
  text-align: center;
  margin-bottom: 1.5rem;
}
.showcase-header h2 {
  font-size: 1.8rem;
  margin-bottom: 0.3rem;
}
.subtitle {
  color: var(--gray-600);
  font-size: 0.95rem;
}

/* Search bar */
.search-bar {
  padding: 1rem;
}
.search-row {
  display: flex;
  gap: 0.75rem;
  align-items: center;
}
.search-input-wrap {
  flex: 1;
  position: relative;
}
.search-icon {
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 1.1rem;
}
.search-input {
  width: 100%;
  padding: 0.7rem 0.8rem 0.7rem 2.5rem;
  border: 2px solid var(--gray-200);
  border-radius: var(--radius);
  font-size: 1rem;
  transition: border-color 0.2s;
}
.search-input:focus {
  outline: none;
  border-color: var(--primary);
}
.btn-search {
  padding: 0.7rem 1.5rem;
  white-space: nowrap;
}
.btn-filter {
  padding: 0.7rem 1rem;
  background: var(--gray-100);
  border: 1px solid var(--gray-300);
  border-radius: var(--radius);
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.2s;
}
.btn-filter.active {
  background: var(--primary);
  color: white;
  border-color: var(--primary);
}

/* Filters panel */
.filters-panel {
  padding: 1.5rem;
}
.filters-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 1rem;
}
.range-inputs {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}
.range-inputs input {
  width: 100%;
  padding: 0.5rem;
  border: 1px solid var(--gray-300);
  border-radius: var(--radius);
}
.checkbox-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  justify-content: center;
}
.checkbox-label {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
  font-weight: 400 !important;
  color: var(--gray-800) !important;
}
.checkbox-label input[type="checkbox"] {
  width: auto;
}
.filters-actions {
  display: flex;
  gap: 0.75rem;
  margin-top: 1rem;
  justify-content: flex-end;
}
.btn-secondary {
  padding: 0.5rem 1rem;
  background: var(--gray-100);
  border: 1px solid var(--gray-300);
  border-radius: var(--radius);
  cursor: pointer;
  font-weight: 500;
  transition: background 0.2s;
}
.btn-secondary:hover {
  background: var(--gray-200);
}

/* Results info */
.results-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin: 1rem 0;
  color: var(--gray-600);
}
.view-toggle {
  display: flex;
  gap: 0.25rem;
}
.view-toggle button {
  padding: 0.4rem 0.6rem;
  border: 1px solid var(--gray-300);
  background: white;
  cursor: pointer;
  font-size: 1.1rem;
  border-radius: var(--radius);
}
.view-toggle button.active {
  background: var(--primary);
  color: white;
  border-color: var(--primary);
}

/* Loading */
.loading-state {
  text-align: center;
  padding: 3rem;
  color: var(--gray-600);
}
.spinner {
  width: 40px;
  height: 40px;
  border: 4px solid var(--gray-200);
  border-top-color: var(--primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin: 0 auto 1rem;
}
@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Equipment grid */
.equipment-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 1.5rem;
}
.equipment-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

/* Equipment card */
.equipment-card {
  padding: 0;
  overflow: hidden;
  transition: transform 0.2s, box-shadow 0.2s;
  cursor: default;
}
.equipment-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12);
}
.list-card {
  display: flex;
  flex-direction: row;
}
.list-card .card-image {
  width: 280px;
  min-height: 200px;
  flex-shrink: 0;
}

/* Card image */
.card-image {
  position: relative;
  height: 200px;
  overflow: hidden;
  cursor: pointer;
  background: var(--gray-100);
}
.card-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s;
}
.card-image:hover img {
  transform: scale(1.05);
}
.no-image {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--gray-600);
  font-size: 2rem;
}
.no-image small {
  font-size: 0.85rem;
  margin-top: 0.3rem;
}
.card-badges {
  position: absolute;
  top: 8px;
  left: 8px;
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}
.card-badges .badge {
  font-size: 0.7rem;
  padding: 0.15rem 0.4rem;
}
.image-count {
  position: absolute;
  bottom: 8px;
  right: 8px;
  background: rgba(0, 0, 0, 0.6);
  color: white;
  padding: 0.2rem 0.5rem;
  border-radius: 4px;
  font-size: 0.75rem;
}

/* Card content */
.card-content {
  padding: 1rem;
}
.card-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.4rem;
}
.category-badge {
  font-size: 0.75rem;
}
.year-tag {
  font-size: 0.8rem;
  color: var(--gray-600);
}
.card-title {
  font-size: 1.1rem;
  margin-bottom: 0.3rem;
  cursor: pointer;
  transition: color 0.2s;
}
.card-title:hover {
  color: var(--primary);
}
.card-location {
  font-size: 0.85rem;
  color: var(--gray-600);
  margin-bottom: 0.2rem;
}
.card-specs {
  display: flex;
  gap: 0.75rem;
  font-size: 0.8rem;
  color: var(--gray-600);
  margin: 0.5rem 0;
  flex-wrap: wrap;
}
.card-price {
  margin: 0.5rem 0;
}
.price-main {
  font-size: 1.3rem;
  font-weight: 700;
  color: var(--primary);
}
.price-period {
  font-size: 0.85rem;
  color: var(--gray-600);
}
.card-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 0.5rem;
}
.btn-sm {
  padding: 0.4rem 0.8rem;
  font-size: 0.85rem;
}
.btn-compare {
  padding: 0.4rem 0.6rem;
  border: 1px solid var(--gray-300);
  background: white;
  border-radius: var(--radius);
  cursor: pointer;
  font-size: 1rem;
  transition: all 0.2s;
}
.btn-compare.active {
  background: #fef3c7;
  border-color: var(--warning);
}

/* Empty state */
.empty-state {
  text-align: center;
  padding: 3rem;
  color: var(--gray-600);
  font-size: 1.1rem;
}

/* Pagination */
.pagination {
  text-align: center;
  margin: 2rem 0;
}
.btn-load-more {
  padding: 0.7rem 2rem;
}

/* Compare bar */
.compare-bar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  background: white;
  box-shadow: 0 -2px 10px rgba(0, 0, 0, 0.15);
  padding: 0.75rem 2rem;
  z-index: 50;
}
.compare-bar-content {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  gap: 1rem;
}
.compare-items {
  display: flex;
  gap: 0.5rem;
  flex: 1;
  flex-wrap: wrap;
}
.compare-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  background: var(--gray-100);
  padding: 0.3rem 0.6rem;
  border-radius: 16px;
  font-size: 0.8rem;
}
.compare-chip button {
  background: none;
  border: none;
  cursor: pointer;
  font-size: 0.9rem;
  color: var(--gray-600);
  padding: 0;
}

/* Transitions */
.slide-enter-active, .slide-leave-active {
  transition: all 0.3s ease;
}
.slide-enter-from, .slide-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}
.slide-up-enter-active, .slide-up-leave-active {
  transition: all 0.3s ease;
}
.slide-up-enter-from, .slide-up-leave-to {
  transform: translateY(100%);
}

/* Responsive */
@media (max-width: 768px) {
  .search-row {
    flex-wrap: wrap;
  }
  .search-input-wrap {
    width: 100%;
  }
  .equipment-grid {
    grid-template-columns: 1fr;
  }
  .list-card {
    flex-direction: column;
  }
  .list-card .card-image {
    width: 100%;
  }
  .filters-grid {
    grid-template-columns: 1fr;
  }
  .compare-bar-content {
    flex-wrap: wrap;
    font-size: 0.85rem;
  }
}
</style>
