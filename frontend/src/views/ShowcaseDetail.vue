<template>
  <div v-if="eq" class="showcase-detail">
    <div class="breadcrumb">
      <router-link to="/showcase">← Витрина</router-link>
      <span> / </span>
      <span>{{ eq.title }}</span>
    </div>

    <div class="detail-layout">
      <!-- Left: Gallery -->
      <div class="gallery-section">
        <div class="main-image-wrap" @click="openFullscreen">
          <img v-if="currentImage" :src="getImgSrc(currentImage)" :alt="eq.title" class="main-image" ref="mainImgRef" />
          <div v-else class="no-image-large"><span>📷</span><p>Нет изображений</p></div>
          <button v-if="allImages.length > 1" class="nav-arrow nav-prev" @click.stop="prevImage">‹</button>
          <button v-if="allImages.length > 1" class="nav-arrow nav-next" @click.stop="nextImage">›</button>
          <div class="image-counter" v-if="allImages.length">{{ currentIndex + 1 }} / {{ allImages.length }}</div>
          <div class="angle-label" v-if="currentImage?.angle && currentImage.angle !== 'other'">{{ getAngleLabel(currentImage.angle) }}</div>
        </div>

        <div class="thumbnails" v-if="allImages.length > 1">
          <div v-for="(img, idx) in allImages" :key="idx" class="thumb" :class="{ active: idx === currentIndex }" @click="currentIndex = idx">
            <img :src="getImgSrc(img)" :alt="`Ракурс ${idx + 1}`" />
            <span class="thumb-label" v-if="img.angle && img.angle !== 'other'">{{ getAngleShort(img.angle) }}</span>
          </div>
        </div>

        <div class="angle-nav" v-if="angleGroups.length > 1">
          <button v-for="ag in angleGroups" :key="ag.angle" @click="goToAngle(ag.angle)" class="angle-btn" :class="{ active: currentImage?.angle === ag.angle }">
            {{ getAngleLabel(ag.angle) }}
          </button>
        </div>
      </div>

      <!-- Right: Info -->
      <div class="info-section">
        <div class="info-header">
          <span class="badge badge-info">{{ getCategoryLabel(eq.category || eq.type) }}</span>
          <span v-if="eq.year" class="year-badge">{{ eq.year }} г.</span>
        </div>
        <h1 class="detail-title">{{ eq.title }}</h1>
        <div class="location-row" v-if="eq.location">
          <span>📍 {{ eq.location }}</span>
          <span v-if="eq.delivery_radius_km" class="delivery-info">🚚 Доставка до {{ eq.delivery_radius_km }} км</span>
        </div>

        <div class="price-block card">
          <div class="price-row" v-if="eq.price_hour || eq.hourly_rate"><span>За час</span><strong>€{{ formatPrice(eq.price_hour || eq.hourly_rate) }}</strong></div>
          <div class="price-row main-price"><span>За день</span><strong>€{{ formatPrice(eq.price_day || eq.daily_rate) }}</strong></div>
          <div class="price-row" v-if="eq.price_week"><span>За неделю</span><strong>€{{ formatPrice(eq.price_week) }}</strong></div>
          <div class="price-row" v-if="eq.price_month || eq.monthly_rate"><span>За месяц</span><strong>€{{ formatPrice(eq.price_month || eq.monthly_rate) }}</strong></div>
          <div class="price-row deposit" v-if="eq.deposit"><span>Депозит</span><strong>€{{ formatPrice(eq.deposit) }}</strong></div>
        </div>

        <div class="quick-specs">
          <div class="spec-item" v-if="eq.power_kw"><span class="spec-icon">⚡</span><div><small>Мощность</small><strong>{{ eq.power_kw }} кВт</strong></div></div>
          <div class="spec-item" v-if="eq.weight_kg"><span class="spec-icon">⚖️</span><div><small>Масса</small><strong>{{ (eq.weight_kg / 1000).toFixed(1) }} т</strong></div></div>
          <div class="spec-item" v-if="eq.hours"><span class="spec-icon">🕐</span><div><small>Моточасы</small><strong>{{ eq.hours }} ч</strong></div></div>
          <div class="spec-item" v-if="eq.engine_type"><span class="spec-icon">🔧</span><div><small>Двигатель</small><strong>{{ getEngineLabel(eq.engine_type) }}</strong></div></div>
        </div>

        <div class="feature-badges">
          <span v-if="eq.has_gps" class="badge badge-info">📍 GPS</span>
          <span v-if="eq.has_telematics" class="badge badge-info">📡 Телеметрия</span>
          <span v-if="eq.insurance_included" class="badge badge-success">🛡️ Страхование</span>
          <span v-if="eq.delivery === 'included'" class="badge badge-success">🚚 Доставка</span>
        </div>

        <div class="detail-actions">
          <button v-if="auth.isRenter" @click="showBooking = true" class="btn-primary btn-book">📅 Забронировать</button>
          <router-link :to="`/showcase/${route.params.id}/photos`" class="btn-photos">📷 Управление фото</router-link>
          <button @click="toggleCompare" class="btn-compare-detail" :class="{ active: isInCompare }">⚖️ {{ isInCompare ? 'В сравнении' : 'Сравнить' }}</button>
          <button @click="shareLink" class="btn-share">🔗 Поделиться</button>
        </div>
      </div>
    </div>

    <!-- Tabs -->
    <div class="detail-tabs">
      <div class="tab-headers">
        <button v-for="tab in tabs" :key="tab.id" @click="activeTab = tab.id" class="tab-btn" :class="{ active: activeTab === tab.id }">{{ tab.label }}</button>
      </div>
      <div class="tab-content card">
        <div v-if="activeTab === 'specs'">
          <table class="specs-table">
            <tbody>
              <tr v-if="eq.category || eq.type"><td>Категория</td><td>{{ getCategoryLabel(eq.category || eq.type) }}</td></tr>
              <tr v-if="eq.year"><td>Год выпуска</td><td>{{ eq.year }}</td></tr>
              <tr v-if="eq.engine_type"><td>Тип двигателя</td><td>{{ getEngineLabel(eq.engine_type) }}</td></tr>
              <tr v-if="eq.power_kw"><td>Мощность</td><td>{{ eq.power_kw }} кВт</td></tr>
              <tr v-if="eq.weight_kg"><td>Масса</td><td>{{ (eq.weight_kg / 1000).toFixed(1) }} т</td></tr>
              <tr v-if="eq.hours"><td>Моточасы</td><td>{{ eq.hours }}</td></tr>
              <tr v-if="eq.depth_capacity"><td>Глубина/Грузоподъёмность</td><td>{{ eq.depth_capacity }} м</td></tr>
              <tr><td>GPS-трекер</td><td>{{ eq.has_gps ? 'Да' : 'Нет' }}</td></tr>
              <tr><td>Телеметрия</td><td>{{ eq.has_telematics ? 'Да' : 'Нет' }}</td></tr>
              <tr v-if="eq.certificates && eq.certificates.length"><td>Сертификаты</td><td>{{ eq.certificates.join(', ') }}</td></tr>
            </tbody>
          </table>
        </div>
        <div v-if="activeTab === 'rental'">
          <div class="rental-info">
            <p v-if="eq.deposit"><strong>Депозит:</strong> €{{ formatPrice(eq.deposit) }}</p>
            <p><strong>Доставка:</strong> {{ eq.delivery === 'included' ? 'Включена' : eq.delivery === 'separate' ? 'Отдельно' : 'По договорённости' }}</p>
            <p v-if="eq.delivery_radius_km"><strong>Радиус доставки:</strong> {{ eq.delivery_radius_km }} км</p>
            <p v-if="eq.insurance_included"><strong>Страхование:</strong> Включено</p>
            <p v-if="eq.special_conditions"><strong>Особые условия:</strong> {{ eq.special_conditions }}</p>
          </div>
        </div>
        <div v-if="activeTab === 'description'">
          <p v-if="eq.description">{{ eq.description }}</p>
          <div v-if="eq.features"><h4>Комплектация:</h4><p>{{ eq.features }}</p></div>
          <div v-if="eq.video_url"><h4>Видео:</h4><a :href="eq.video_url" target="_blank">🎬 Смотреть</a></div>
          <p v-if="!eq.description && !eq.features" class="text-muted">Описание не добавлено</p>
        </div>
        <div v-if="activeTab === 'reviews'"><p class="text-muted">Отзывы пока отсутствуют</p></div>
      </div>
    </div>

    <!-- Booking modal -->
    <div v-if="showBooking" class="modal-overlay" @click.self="showBooking = false">
      <div class="modal card">
        <h3>📅 Бронирование</h3>
        <p class="modal-subtitle">{{ eq.title }}</p>
        <form @submit.prevent="book">
          <div class="form-group"><label>Дата начала</label><input v-model="bookForm.startDate" type="date" required /></div>
          <div class="form-group"><label>Дата окончания</label><input v-model="bookForm.endDate" type="date" required /></div>
          <div v-if="bookForm.startDate && bookForm.endDate" class="booking-summary">
            <p>Дней: <strong>{{ bookingDays }}</strong></p>
            <p>Итого: <strong>€{{ formatPrice(bookingTotal) }}</strong></p>
          </div>
          <p v-if="bookError" class="error-msg">{{ bookError }}</p>
          <p v-if="bookSuccess" style="color:var(--success)">{{ bookSuccess }}</p>
          <div class="modal-actions">
            <button type="submit" class="btn-primary">Подтвердить</button>
            <button type="button" @click="showBooking = false" class="btn-secondary">Отмена</button>
          </div>
        </form>
      </div>
    </div>

    <!-- Fullscreen gallery -->
    <div v-if="fullscreenOpen" class="fullscreen-overlay" @click.self="fullscreenOpen = false" @keydown.left="prevImage" @keydown.right="nextImage">
      <button class="fs-close" @click="fullscreenOpen = false">✕</button>
      <button v-if="allImages.length > 1" class="fs-nav fs-prev" @click="prevImage">‹</button>
      <button v-if="allImages.length > 1" class="fs-nav fs-next" @click="nextImage">›</button>
      <img v-if="currentImage" :src="getImgSrc(currentImage)" class="fs-image" @click.stop />
      <div class="fs-counter">{{ currentIndex + 1 }} / {{ allImages.length }}</div>
      <div class="fs-thumbs">
        <div v-for="(img, idx) in allImages" :key="idx" class="fs-thumb" :class="{ active: idx === currentIndex }" @click="currentIndex = idx">
          <img :src="getImgSrc(img)" />
        </div>
      </div>
    </div>
  </div>
  <div v-else class="loading-state"><div class="spinner"></div><p>Загрузка...</p></div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import api from '@/api'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const eq = ref(null)
const allImages = ref([])
const currentIndex = ref(0)
const activeTab = ref('specs')
const showBooking = ref(false)
const fullscreenOpen = ref(false)
const mainImgRef = ref(null)
const bookForm = ref({ startDate: '', endDate: '' })
const bookError = ref('')
const bookSuccess = ref('')

const tabs = [
  { id: 'specs', label: '📊 Характеристики' },
  { id: 'rental', label: '📋 Условия аренды' },
  { id: 'description', label: '📝 Описание' },
  { id: 'reviews', label: '⭐ Отзывы' },
]

const currentImage = computed(() => allImages.value[currentIndex.value] || null)
const angleGroups = computed(() => {
  const groups = {}
  allImages.value.forEach((img, idx) => {
    const angle = img.angle || 'other'
    if (!groups[angle]) groups[angle] = { angle, index: idx }
  })
  return Object.values(groups)
})
const bookingDays = computed(() => {
  if (!bookForm.value.startDate || !bookForm.value.endDate) return 0
  return Math.max(1, Math.ceil((new Date(bookForm.value.endDate) - new Date(bookForm.value.startDate)) / 86400000))
})
const bookingTotal = computed(() => bookingDays.value * (eq.value?.price_day || eq.value?.daily_rate || 0))
const isInCompare = computed(() => {
  const list = JSON.parse(localStorage.getItem('showcase_compare') || '[]')
  return list.some(i => i.id === eq.value?.id)
})

function getImgSrc(img) {
  if (typeof img === 'string') return img
  return img.url || img.preview_url || img.file_path || ''
}
function getAngleLabel(a) {
  return { front:'Спереди', rear:'Сзади', left:'Левый борт', right:'Правый борт', cabin:'Кабина', bucket:'Ковш', panel:'Панель', tires:'Шины', label:'Маркировка', other:'Другое' }[a] || a
}
function getAngleShort(a) {
  return { front:'Перед', rear:'Зад', left:'Лев.', right:'Прав.', cabin:'Кабина', bucket:'Ковш', panel:'Панель', tires:'Шины', label:'Шильд' }[a] || ''
}
function getCategoryLabel(c) {
  return { excavator:'Экскаватор', loader:'Погрузчик', bulldozer:'Бульдозер', crane:'Кран', dump_truck:'Самосвал', vibroplate:'Виброплита', aerial_platform:'Вышка', generator:'Генератор', other:'Другое' }[c] || c || 'Другое'
}
function getEngineLabel(t) {
  return { diesel:'Дизель', electric:'Электрический', hybrid:'Гибрид', hydrogen:'Водородный' }[t] || t
}
function formatPrice(p) { return Number(p || 0).toLocaleString('de-DE') }
function prevImage() { currentIndex.value = (currentIndex.value - 1 + allImages.value.length) % allImages.value.length }
function nextImage() { currentIndex.value = (currentIndex.value + 1) % allImages.value.length }
function goToAngle(angle) { const idx = allImages.value.findIndex(i => i.angle === angle); if (idx >= 0) currentIndex.value = idx }
function openFullscreen() { if (allImages.value.length) fullscreenOpen.value = true }
function toggleCompare() {
  const list = JSON.parse(localStorage.getItem('showcase_compare') || '[]')
  const idx = list.findIndex(i => i.id === eq.value.id)
  if (idx >= 0) list.splice(idx, 1)
  else if (list.length < 4) list.push({ id: eq.value.id, title: eq.value.title })
  localStorage.setItem('showcase_compare', JSON.stringify(list))
}
function shareLink() { navigator.clipboard?.writeText(window.location.href); alert('Ссылка скопирована!') }
async function book() {
  bookError.value = ''; bookSuccess.value = ''
  try {
    await api.post('/orders', { equipment_id: eq.value.id, start_date: bookForm.value.startDate, end_date: bookForm.value.endDate, total_price: bookingTotal.value })
    bookSuccess.value = `Заказ создан! €${formatPrice(bookingTotal.value)} за ${bookingDays.value} дн.`
  } catch (e) { bookError.value = e.response?.data?.error || 'Ошибка бронирования' }
}

function onKeydown(e) {
  if (e.key === 'ArrowLeft') prevImage()
  if (e.key === 'ArrowRight') nextImage()
  if (e.key === 'Escape') { fullscreenOpen.value = false; showBooking.value = false }
}

onMounted(async () => {
  window.addEventListener('keydown', onKeydown)
  const id = route.params.id
  try {
    let data
    try { data = (await api.get(`/v1/showcase/equipment/${id}`)).data } catch { data = (await api.get(`/equipment/${id}`)).data }
    eq.value = data
    if (data.images?.length) allImages.value = data.images
    else if (data.photos?.length) allImages.value = data.photos.map((p, i) => ({ url: p, file_path: p, angle: 'other', sort_order: i }))
  } catch (e) { console.error(e) }
})
onUnmounted(() => { window.removeEventListener('keydown', onKeydown) })
</script>

<style scoped>
.showcase-detail { max-width: 1200px; margin: 0 auto; }
.breadcrumb { margin-bottom: 1rem; font-size: .9rem; color: var(--gray-600); }
.breadcrumb a { color: var(--primary); text-decoration: none; }
.detail-layout { display: grid; grid-template-columns: 1.2fr 1fr; gap: 2rem; margin-bottom: 2rem; }
.main-image-wrap { position: relative; border-radius: var(--radius); overflow: hidden; background: var(--gray-100); cursor: zoom-in; aspect-ratio: 4/3; }
.main-image { width: 100%; height: 100%; object-fit: contain; background: var(--gray-100); }
.no-image-large { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; min-height: 300px; color: var(--gray-600); font-size: 3rem; }
.nav-arrow { position: absolute; top: 50%; transform: translateY(-50%); background: rgba(255,255,255,.9); border: none; font-size: 2rem; padding: .5rem .8rem; cursor: pointer; border-radius: var(--radius); z-index: 5; }
.nav-arrow:hover { background: white; }
.nav-prev { left: 8px; }
.nav-next { right: 8px; }
.image-counter { position: absolute; bottom: 8px; right: 8px; background: rgba(0,0,0,.6); color: white; padding: .2rem .6rem; border-radius: 4px; font-size: .8rem; }
.angle-label { position: absolute; top: 8px; left: 8px; background: rgba(0,0,0,.6); color: white; padding: .2rem .6rem; border-radius: 4px; font-size: .8rem; }
.thumbnails { display: flex; gap: .5rem; margin-top: .75rem; overflow-x: auto; padding-bottom: .5rem; }
.thumb { width: 70px; height: 70px; border-radius: 6px; overflow: hidden; cursor: pointer; border: 2px solid transparent; flex-shrink: 0; position: relative; }
.thumb.active { border-color: var(--primary); }
.thumb img { width: 100%; height: 100%; object-fit: cover; }
.thumb-label { position: absolute; bottom: 0; left: 0; right: 0; background: rgba(0,0,0,.6); color: white; font-size: .6rem; text-align: center; padding: 1px; }
.angle-nav { display: flex; gap: .4rem; margin-top: .75rem; flex-wrap: wrap; }
.angle-btn { padding: .3rem .6rem; border: 1px solid var(--gray-300); background: white; border-radius: 16px; cursor: pointer; font-size: .75rem; }
.angle-btn.active { background: var(--primary); color: white; border-color: var(--primary); }
.info-header { display: flex; gap: .5rem; align-items: center; margin-bottom: .5rem; }
.year-badge { font-size: .85rem; color: var(--gray-600); background: var(--gray-100); padding: .2rem .5rem; border-radius: 4px; }
.detail-title { font-size: 1.6rem; margin-bottom: .5rem; }
.location-row { display: flex; gap: 1rem; color: var(--gray-600); font-size: .9rem; margin-bottom: 1rem; flex-wrap: wrap; }
.delivery-info { color: var(--success); }
.price-block { padding: 1rem; margin-bottom: 1rem; }
.price-row { display: flex; justify-content: space-between; padding: .4rem 0; border-bottom: 1px solid var(--gray-100); }
.price-row:last-child { border-bottom: none; }
.main-price { font-size: 1.2rem; color: var(--primary); background: #eff6ff; margin: .3rem -1rem; padding: .6rem 1rem; }
.deposit { color: var(--warning); }
.quick-specs { display: grid; grid-template-columns: 1fr 1fr; gap: .75rem; margin-bottom: 1rem; }
.spec-item { display: flex; align-items: center; gap: .5rem; padding: .5rem; background: var(--gray-50); border-radius: var(--radius); }
.spec-icon { font-size: 1.3rem; }
.spec-item small { display: block; font-size: .75rem; color: var(--gray-600); }
.spec-item strong { font-size: .9rem; }
.feature-badges { display: flex; gap: .5rem; flex-wrap: wrap; margin-bottom: 1rem; }
.detail-actions { display: flex; gap: .75rem; flex-wrap: wrap; }
.btn-book { padding: .7rem 1.5rem; font-size: 1rem; }
.btn-photos { padding: .6rem 1rem; border: 1px solid var(--primary); background: #eff6ff; border-radius: var(--radius); cursor: pointer; font-size: .9rem; text-decoration: none; color: var(--primary); font-weight: 500; }
.btn-photos:hover { background: #dbeafe; }
.btn-compare-detail, .btn-share { padding: .6rem 1rem; border: 1px solid var(--gray-300); background: white; border-radius: var(--radius); cursor: pointer; font-size: .9rem; }
.btn-compare-detail.active { background: #fef3c7; border-color: var(--warning); }
.btn-secondary { padding: .5rem 1rem; background: var(--gray-100); border: 1px solid var(--gray-300); border-radius: var(--radius); cursor: pointer; }

/* Tabs */
.detail-tabs { margin-top: 2rem; }
.tab-headers { display: flex; gap: .25rem; border-bottom: 2px solid var(--gray-200); margin-bottom: 0; }
.tab-btn { padding: .7rem 1.2rem; border: none; background: none; cursor: pointer; font-size: .95rem; color: var(--gray-600); border-bottom: 2px solid transparent; margin-bottom: -2px; transition: all .2s; }
.tab-btn.active { color: var(--primary); border-bottom-color: var(--primary); font-weight: 600; }
.tab-content { border-radius: 0 0 var(--radius) var(--radius); }
.specs-table { width: 100%; border-collapse: collapse; }
.specs-table td { padding: .6rem .8rem; border-bottom: 1px solid var(--gray-100); }
.specs-table td:first-child { color: var(--gray-600); width: 40%; }
.rental-info p { margin-bottom: .5rem; }
.text-muted { color: var(--gray-600); }
.booking-summary { background: var(--gray-50); padding: .75rem; border-radius: var(--radius); margin: .75rem 0; }
.booking-summary p { margin-bottom: .3rem; }

/* Modal */
.modal-overlay { position: fixed; inset: 0; background: rgba(0,0,0,.5); display: flex; align-items: center; justify-content: center; z-index: 200; }
.modal { max-width: 450px; width: 90%; }
.modal-subtitle { color: var(--gray-600); margin-bottom: 1rem; }
.modal-actions { display: flex; gap: .75rem; margin-top: 1rem; }

/* Fullscreen */
.fullscreen-overlay { position: fixed; inset: 0; background: rgba(0,0,0,.95); display: flex; align-items: center; justify-content: center; z-index: 300; flex-direction: column; }
.fs-close { position: absolute; top: 20px; right: 20px; background: none; border: none; color: white; font-size: 2rem; cursor: pointer; z-index: 310; }
.fs-nav { position: absolute; top: 50%; transform: translateY(-50%); background: rgba(255,255,255,.2); border: none; color: white; font-size: 3rem; padding: .5rem 1rem; cursor: pointer; z-index: 310; border-radius: var(--radius); }
.fs-nav:hover { background: rgba(255,255,255,.3); }
.fs-prev { left: 20px; }
.fs-next { right: 20px; }
.fs-image { max-width: 90vw; max-height: 75vh; object-fit: contain; border-radius: var(--radius); }
.fs-counter { color: white; margin-top: 1rem; font-size: .9rem; }
.fs-thumbs { display: flex; gap: .5rem; margin-top: .75rem; overflow-x: auto; max-width: 90vw; padding: .5rem 0; }
.fs-thumb { width: 60px; height: 60px; border-radius: 4px; overflow: hidden; cursor: pointer; border: 2px solid transparent; flex-shrink: 0; opacity: .6; transition: all .2s; }
.fs-thumb.active { border-color: white; opacity: 1; }
.fs-thumb img { width: 100%; height: 100%; object-fit: cover; }

/* Loading */
.loading-state { text-align: center; padding: 3rem; color: var(--gray-600); }
.spinner { width: 40px; height: 40px; border: 4px solid var(--gray-200); border-top-color: var(--primary); border-radius: 50%; animation: spin .8s linear infinite; margin: 0 auto 1rem; }
@keyframes spin { to { transform: rotate(360deg); } }

@media (max-width: 768px) {
  .detail-layout { grid-template-columns: 1fr; }
  .quick-specs { grid-template-columns: 1fr; }
  .tab-headers { overflow-x: auto; }
}
</style>
