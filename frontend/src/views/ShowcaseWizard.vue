<template>
  <div class="wizard">
    <div class="wizard-header">
      <h2>{{ isEdit ? '✏️ Редактирование техники' : '➕ Добавление техники' }}</h2>
      <div class="progress-bar"><div class="progress-fill" :style="{ width: progressPercent + '%' }"></div></div>
      <div class="steps">
        <div v-for="(s, i) in steps" :key="i" class="step" :class="{ active: step === i, done: step > i }" @click="goStep(i)">
          <span class="step-num">{{ step > i ? '✓' : i + 1 }}</span>
          <span class="step-label">{{ s }}</span>
        </div>
      </div>
    </div>

    <!-- Step 1: Basic info -->
    <div v-if="step === 0" class="wizard-step card">
      <h3>📋 Основная информация</h3>
      <div class="form-grid">
        <div class="form-group"><label>Название *</label><input v-model="form.title" maxlength="100" placeholder="Экскаватор Hitachi ZX130" /><small>{{ form.title.length }}/100</small></div>
        <div class="form-group"><label>Категория *</label>
          <select v-model="form.category">
            <option value="">Выберите</option>
            <option v-for="c in categories" :key="c.value" :value="c.value">{{ c.label }}</option>
          </select>
        </div>
        <div class="form-group"><label>Тип двигателя</label>
          <select v-model="form.engine_type">
            <option value="diesel">Дизель</option><option value="electric">Электрический</option>
            <option value="hybrid">Гибрид</option><option value="hydrogen">Водородный</option>
          </select>
        </div>
        <div class="form-group"><label>Год выпуска</label><input v-model.number="form.year" type="number" min="1950" max="2030" /></div>
        <div class="form-group"><label>Моточасы</label><input v-model.number="form.hours" type="number" min="0" /></div>
        <div class="form-group"><label>Масса (кг)</label><input v-model.number="form.weight_kg" type="number" min="0" /></div>
        <div class="form-group"><label>Мощность (кВт)</label><input v-model.number="form.power_kw" type="number" min="0" /></div>
        <div class="form-group"><label>Глубина/Грузоподъёмность (м)</label><input v-model.number="form.depth_capacity" type="number" min="0" step="0.1" /></div>
      </div>
      <div class="form-grid">
        <div class="form-group cbi"><label class="cbl"><input type="checkbox" v-model="form.has_gps" /><span>GPS-трекер</span></label></div>
        <div class="form-group cbi"><label class="cbl"><input type="checkbox" v-model="form.has_telematics" /><span>Телеметрия</span></label></div>
      </div>
      <div class="form-group"><label>Сертификаты (через запятую)</label><input v-model="certificatesStr" placeholder="CE, TÜV" /></div>
      <div class="form-group"><label>Описание</label><textarea v-model="form.description" rows="4" maxlength="5000"></textarea><small>{{ form.description.length }}/5000</small></div>
      <div class="form-group"><label>Комплектация</label><textarea v-model="form.features" rows="2" placeholder="Ковши, гидромолот..."></textarea></div>
      <div class="form-group"><label>Особые условия</label><input v-model="form.special_conditions" /></div>
      <div class="form-group"><label>Видео (YouTube/Vimeo)</label><input v-model="form.video_url" placeholder="https://..." /></div>
    </div>

    <!-- Step 2: Images -->
    <div v-if="step === 1" class="wizard-step card">
      <h3>📷 Изображения (от 3 до 12)</h3>
      <div class="hint-box">
        <p>💡 <strong>Советы:</strong> Фотографируйте с 2-3 м при дневном свете. Обязательно: спереди, сзади, слева, справа. Форматы: JPG, PNG, WebP (макс. 20 МБ).</p>
      </div>
      <div class="angle-guide">
        <div v-for="a in requiredAngles" :key="a.value" class="angle-slot" :class="{ filled: hasAngle(a.value) }">
          <span>{{ a.icon }}</span><span>{{ a.label }}</span><span v-if="hasAngle(a.value)">✓</span>
        </div>
      </div>
      <div class="drop-zone" @dragover.prevent="dragOver=true" @dragleave="dragOver=false" @drop.prevent="handleDrop" :class="{active:dragOver}">
        <input type="file" ref="fileInput" multiple accept="image/*" @change="handleFileSelect" style="display:none" />
        <div class="drop-content" @click="$refs.fileInput.click()">
          <span class="drop-icon">📁</span>
          <p>Перетащите файлы или <strong>нажмите</strong></p>
          <small>{{ uploadedImages.length }}/12</small>
        </div>
      </div>
      <div class="uploaded-grid" v-if="uploadedImages.length">
        <div v-for="(img, idx) in uploadedImages" :key="idx" class="uploaded-item" :class="{main:img.is_main}" draggable="true" @dragstart="dragIdx=idx" @dragover.prevent @drop.prevent="dropReorder(idx)">
          <img :src="img.preview||img.url||img.file_path" />
          <div class="uploaded-overlay">
            <select v-model="img.angle" class="angle-select">
              <option v-for="a in allAngles" :key="a.value" :value="a.value">{{ a.label }}</option>
            </select>
            <div class="uploaded-actions">
              <button @click="setMain(idx)" class="btn-mini" :class="{active:img.is_main}" title="Главное">⭐</button>
              <button @click="removeImg(idx)" class="btn-mini btn-del" title="Удалить">🗑️</button>
            </div>
          </div>
          <span v-if="img.is_main" class="main-badge">Главное</span>
          <span class="order-badge">{{ idx+1 }}</span>
        </div>
      </div>
      <p v-if="uploadedImages.length < 3" class="warning-msg">⚠️ Минимум 3 изображения для публикации</p>
    </div>

    <!-- Step 3: Pricing -->
    <div v-if="step === 2" class="wizard-step card">
      <h3>💰 Цены и доступность</h3>
      <div class="form-grid">
        <div class="form-group"><label>Цена/час (€)</label><input v-model.number="form.price_hour" type="number" min="0" step="0.01" /></div>
        <div class="form-group"><label>Цена/день (€) *</label><input v-model.number="form.price_day" type="number" min="0" step="0.01" /></div>
        <div class="form-group"><label>Цена/неделя (€)</label><input v-model.number="form.price_week" type="number" min="0" step="0.01" /></div>
        <div class="form-group"><label>Цена/месяц (€)</label><input v-model.number="form.price_month" type="number" min="0" step="0.01" /></div>
        <div class="form-group"><label>Депозит (€)</label><input v-model.number="form.deposit" type="number" min="0" step="0.01" /></div>
        <div class="form-group"><label>Доставка</label>
          <select v-model="form.delivery">
            <option value="included">Включена</option><option value="separate">Отдельно</option><option value="negotiable">По договорённости</option>
          </select>
        </div>
        <div class="form-group"><label>Радиус доставки (км)</label><input v-model.number="form.delivery_radius_km" type="number" min="0" max="1000" /></div>
        <div class="form-group cbi"><label class="cbl"><input type="checkbox" v-model="form.insurance_included" /><span>Страхование включено</span></label></div>
      </div>
      <h4 class="mt-1">📍 Локация</h4>
      <div class="form-grid">
        <div class="form-group span2"><label>Адрес</label><input v-model="form.location" placeholder="Berlin, Germany" /></div>
        <div class="form-group"><label>Широта</label><input v-model.number="form.lat" type="number" step="0.0001" /></div>
        <div class="form-group"><label>Долгота</label><input v-model.number="form.lon" type="number" step="0.0001" /></div>
      </div>
    </div>

    <!-- Step 4: Preview -->
    <div v-if="step === 3" class="wizard-step card">
      <h3>👁️ Предпросмотр</h3>
      <div class="preview-card card">
        <div class="preview-image">
          <img v-if="mainPreview" :src="mainPreview" />
          <div v-else class="no-img-prev">📷</div>
        </div>
        <div class="preview-content">
          <span class="badge badge-info">{{ getCatLabel(form.category) }}</span>
          <h3>{{ form.title || 'Без названия' }}</h3>
          <p v-if="form.location">📍 {{ form.location }}</p>
          <div class="prev-specs">
            <span v-if="form.power_kw">⚡{{ form.power_kw }}кВт</span>
            <span v-if="form.weight_kg">⚖️{{ (form.weight_kg/1000).toFixed(1) }}т</span>
            <span v-if="form.hours">🕐{{ form.hours }}ч</span>
          </div>
          <div class="prev-price"><strong>€{{ form.price_day||0 }}</strong>/день</div>
        </div>
      </div>
      <div class="preview-summary">
        <p>📷 Изображений: {{ uploadedImages.length }} | 📂 {{ getCatLabel(form.category) }} | 💰 €{{ form.price_day||0 }}/день | 📍 {{ form.location||'—' }}</p>
      </div>
    </div>

    <!-- Nav -->
    <div class="wizard-nav">
      <button v-if="step>0" @click="step--" class="btn-secondary">← Назад</button>
      <div style="flex:1"></div>
      <button v-if="step<3" @click="nextStep" class="btn-primary">Далее →</button>
      <button v-if="step===3" @click="saveDraft" class="btn-secondary" :disabled="saving">💾 Черновик</button>
      <button v-if="step===3" @click="publish" class="btn-primary" :disabled="saving||uploadedImages.length<3">🚀 {{ saving?'...':'Опубликовать' }}</button>
    </div>
    <p v-if="error" class="error-msg mt-1">{{ error }}</p>
    <p v-if="success" class="success-msg mt-1">{{ success }}</p>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api'

const route = useRoute()
const router = useRouter()
const isEdit = computed(() => !!route.params.id)
const step = ref(0)
const saving = ref(false)
const error = ref('')
const success = ref('')
const dragOver = ref(false)
const dragIdx = ref(-1)
const equipmentId = ref(null)

const steps = ['Информация', 'Изображения', 'Цены', 'Публикация']
const progressPercent = computed(() => ((step.value + 1) / steps.length) * 100)

const categories = [
  { value: 'excavator', label: 'Экскаватор' }, { value: 'loader', label: 'Погрузчик' },
  { value: 'bulldozer', label: 'Бульдозер' }, { value: 'crane', label: 'Кран' },
  { value: 'dump_truck', label: 'Самосвал' }, { value: 'vibroplate', label: 'Виброплита' },
  { value: 'aerial_platform', label: 'Вышка' }, { value: 'generator', label: 'Генератор' },
  { value: 'concrete_mixer', label: 'Бетоносмеситель' }, { value: 'roller', label: 'Каток' },
  { value: 'grader', label: 'Грейдер' }, { value: 'telehandler', label: 'Телескопический' },
  { value: 'mini_excavator', label: 'Мини-экскаватор' }, { value: 'other', label: 'Другое' },
]
const requiredAngles = [
  { value: 'front', label: 'Спереди', icon: '🔲' }, { value: 'rear', label: 'Сзади', icon: '🔲' },
  { value: 'left', label: 'Слева', icon: '🔲' }, { value: 'right', label: 'Справа', icon: '🔲' },
]
const allAngles = [
  { value: 'front', label: 'Спереди' }, { value: 'rear', label: 'Сзади' },
  { value: 'left', label: 'Слева' }, { value: 'right', label: 'Справа' },
  { value: 'cabin', label: 'Кабина' }, { value: 'bucket', label: 'Ковш' },
  { value: 'panel', label: 'Панель' }, { value: 'tires', label: 'Шины' },
  { value: 'label', label: 'Маркировка' }, { value: 'other', label: 'Другое' },
]

const form = ref({
  title: '', category: '', engine_type: 'diesel', description: '', year: 2020, hours: 0,
  weight_kg: 0, power_kw: 0, depth_capacity: 0, has_gps: false, has_telematics: false,
  certificates: [], price_hour: 0, price_day: 0, price_week: 0, price_month: 0,
  deposit: 0, delivery: 'negotiable', delivery_radius_km: 100, location: '',
  lat: 0, lon: 0, video_url: '', features: '', special_conditions: '', insurance_included: false,
})

const certificatesStr = computed({
  get: () => (form.value.certificates || []).join(', '),
  set: v => { form.value.certificates = v.split(',').map(s => s.trim()).filter(Boolean) }
})

const uploadedImages = ref([])
const mainPreview = computed(() => {
  const m = uploadedImages.value.find(i => i.is_main)
  return m ? (m.preview || m.url) : uploadedImages.value[0]?.preview || ''
})

function getCatLabel(c) { return categories.find(x => x.value === c)?.label || c || '—' }
function hasAngle(a) { return uploadedImages.value.some(i => i.angle === a) }
function goStep(i) { if (i <= step.value) step.value = i }
function nextStep() {
  if (step.value === 0 && (!form.value.title || !form.value.category)) { error.value = 'Заполните название и категорию'; return }
  error.value = ''; step.value++
}

function handleDrop(e) { dragOver.value = false; processFiles(e.dataTransfer.files) }
function handleFileSelect(e) { processFiles(e.target.files) }
function processFiles(files) {
  for (const f of files) {
    if (uploadedImages.value.length >= 12) break
    if (!f.type.startsWith('image/')) continue
    if (f.size > 20 * 1024 * 1024) continue
    const reader = new FileReader()
    reader.onload = e => {
      const angles = ['front','rear','left','right','cabin','bucket','panel','tires','label','other','other','other']
      uploadedImages.value.push({
        file: f, preview: e.target.result,
        angle: angles[uploadedImages.value.length] || 'other',
        is_main: uploadedImages.value.length === 0,
        sort_order: uploadedImages.value.length, uploaded: false,
      })
    }
    reader.readAsDataURL(f)
  }
}
function setMain(i) { uploadedImages.value.forEach((img, j) => { img.is_main = j === i }) }
function removeImg(i) {
  const was = uploadedImages.value[i].is_main
  uploadedImages.value.splice(i, 1)
  if (was && uploadedImages.value.length) uploadedImages.value[0].is_main = true
}
function dropReorder(i) {
  if (dragIdx.value < 0 || dragIdx.value === i) return
  const item = uploadedImages.value.splice(dragIdx.value, 1)[0]
  uploadedImages.value.splice(i, 0, item)
  uploadedImages.value.forEach((img, j) => { img.sort_order = j })
  dragIdx.value = -1
}

async function saveEquip() {
  error.value = ''; saving.value = true
  try {
    let data
    if (equipmentId.value) {
      try { data = (await api.put(`/v1/showcase/equipment/${equipmentId.value}`, form.value)).data }
      catch { data = (await api.put(`/equipment/${equipmentId.value}`, { ...form.value, type: form.value.category, daily_rate: form.value.price_day })).data }
    } else {
      try { data = (await api.post('/v1/showcase/equipment', form.value)).data }
      catch { data = (await api.post('/equipment', { ...form.value, type: form.value.category, daily_rate: form.value.price_day, hourly_rate: form.value.price_hour, monthly_rate: form.value.price_month })).data }
      equipmentId.value = data.id
    }
    for (const img of uploadedImages.value) {
      if (img.uploaded || !img.file) continue
      const fd = new FormData()
      fd.append('file', img.file); fd.append('angle', img.angle); fd.append('sort_order', String(img.sort_order))
      try {
        const r = await api.post(`/v1/showcase/equipment/${equipmentId.value}/images`, fd, { headers: { 'Content-Type': 'multipart/form-data' } })
        img.uploaded = true; img.url = r.data.url || r.data.file_path
      } catch (e) { console.warn('img upload err', e) }
    }
    return data
  } catch (e) { error.value = e.response?.data?.error || 'Ошибка сохранения'; return null }
  finally { saving.value = false }
}

async function saveDraft() { const d = await saveEquip(); if (d) success.value = 'Черновик сохранён!' }
async function publish() {
  const d = await saveEquip(); if (!d) return
  try { await api.post(`/v1/showcase/equipment/${equipmentId.value}/publish`); success.value = 'Опубликовано!'; setTimeout(() => router.push(`/showcase/${equipmentId.value}`), 1500) }
  catch { success.value = 'Сохранено как черновик (нужно мин. 3 фото).' }
}

onMounted(async () => {
  if (route.params.id) {
    equipmentId.value = parseInt(route.params.id)
    try {
      let d; try { d = (await api.get(`/v1/showcase/equipment/${route.params.id}`)).data } catch { d = (await api.get(`/equipment/${route.params.id}`)).data }
      Object.keys(form.value).forEach(k => { if (d[k] !== undefined) form.value[k] = d[k] })
      if (!form.value.category && d.type) form.value.category = d.type
      if (!form.value.price_day && d.daily_rate) form.value.price_day = d.daily_rate
      if (d.images?.length) uploadedImages.value = d.images.map(i => ({ ...i, preview: i.url || i.file_path, uploaded: true }))
      else if (d.photos?.length) uploadedImages.value = d.photos.map((p, i) => ({ url: p, preview: p, angle: 'other', is_main: i === 0, sort_order: i, uploaded: true }))
    } catch (e) { console.error(e) }
  }
})
</script>

<style scoped>
.wizard { max-width: 900px; margin: 0 auto; }
.wizard-header { margin-bottom: 1.5rem; }
.progress-bar { height: 6px; background: var(--gray-200); border-radius: 3px; margin: 1rem 0; overflow: hidden; }
.progress-fill { height: 100%; background: var(--primary); border-radius: 3px; transition: width .3s; }
.steps { display: flex; gap: .5rem; justify-content: space-between; }
.step { display: flex; align-items: center; gap: .4rem; cursor: pointer; font-size: .85rem; color: var(--gray-600); padding: .3rem .6rem; border-radius: 16px; }
.step.active { color: var(--primary); font-weight: 600; background: #eff6ff; }
.step.done { color: var(--success); }
.step-num { width: 24px; height: 24px; border-radius: 50%; background: var(--gray-200); display: flex; align-items: center; justify-content: center; font-size: .75rem; font-weight: 700; }
.step.active .step-num { background: var(--primary); color: white; }
.step.done .step-num { background: var(--success); color: white; }
.wizard-step { padding: 1.5rem; }
.wizard-step h3 { margin-bottom: 1rem; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-bottom: 1rem; }
.span2 { grid-column: span 2; }
.hint-box { background: #eff6ff; padding: 1rem; border-radius: var(--radius); margin-bottom: 1rem; font-size: .85rem; }
.cbi { display: flex; align-items: center; }
.cbl { display: flex; align-items: center; gap: .5rem; cursor: pointer; font-weight: 400 !important; color: var(--gray-800) !important; }
.cbl input[type="checkbox"] { width: auto; }
.angle-guide { display: flex; gap: .5rem; margin-bottom: 1rem; flex-wrap: wrap; }
.angle-slot { display: flex; align-items: center; gap: .3rem; padding: .4rem .8rem; border: 2px dashed var(--gray-300); border-radius: var(--radius); font-size: .8rem; color: var(--gray-600); }
.angle-slot.filled { border-color: var(--success); border-style: solid; color: var(--success); background: #dcfce7; }
.drop-zone { border: 2px dashed var(--gray-300); border-radius: var(--radius); padding: 2rem; text-align: center; cursor: pointer; transition: all .2s; margin-bottom: 1rem; }
.drop-zone.active, .drop-zone:hover { border-color: var(--primary); background: #eff6ff; }
.drop-icon { font-size: 2.5rem; }
.uploaded-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: .75rem; margin-bottom: 1rem; }
.uploaded-item { position: relative; border-radius: var(--radius); overflow: hidden; aspect-ratio: 1; cursor: grab; border: 2px solid transparent; }
.uploaded-item.main { border-color: var(--primary); }
.uploaded-item img { width: 100%; height: 100%; object-fit: cover; }
.uploaded-overlay { position: absolute; bottom: 0; left: 0; right: 0; background: rgba(0,0,0,.7); padding: .3rem; display: flex; flex-direction: column; gap: .2rem; }
.angle-select { width: 100%; font-size: .7rem; padding: .2rem; border-radius: 4px; border: none; }
.uploaded-actions { display: flex; gap: .3rem; }
.btn-mini { padding: .2rem .4rem; border: none; border-radius: 4px; cursor: pointer; font-size: .75rem; background: rgba(255,255,255,.2); color: white; }
.btn-mini.active { background: #fbbf24; color: #000; }
.btn-del { background: rgba(220,38,38,.6); }
.main-badge { position: absolute; top: 4px; left: 4px; background: var(--primary); color: white; font-size: .6rem; padding: .1rem .4rem; border-radius: 4px; }
.order-badge { position: absolute; top: 4px; right: 4px; background: rgba(0,0,0,.6); color: white; font-size: .65rem; padding: .1rem .3rem; border-radius: 4px; }
.warning-msg { color: var(--warning); font-size: .9rem; }
.preview-card { display: flex; gap: 1rem; padding: 1rem; }
.preview-image { width: 200px; height: 150px; border-radius: var(--radius); overflow: hidden; background: var(--gray-100); flex-shrink: 0; }
.preview-image img { width: 100%; height: 100%; object-fit: cover; }
.no-img-prev { display: flex; align-items: center; justify-content: center; height: 100%; font-size: 2rem; color: var(--gray-600); }
.preview-content { flex: 1; }
.prev-specs { display: flex; gap: .5rem; font-size: .8rem; color: var(--gray-600); margin: .5rem 0; }
.prev-price { font-size: 1.2rem; color: var(--primary); }
.preview-summary { margin-top: 1rem; padding: .75rem; background: var(--gray-50); border-radius: var(--radius); font-size: .9rem; }
.wizard-nav { display: flex; gap: .75rem; margin-top: 1.5rem; align-items: center; }
.btn-secondary { padding: .5rem 1rem; background: var(--gray-100); border: 1px solid var(--gray-300); border-radius: var(--radius); cursor: pointer; font-weight: 500; }
.btn-secondary:hover { background: var(--gray-200); }
.success-msg { color: var(--success); font-weight: 500; }
.error-msg { color: var(--danger); }
@media (max-width: 768px) { .form-grid { grid-template-columns: 1fr; } .steps { flex-wrap: wrap; } .step-label { display: none; } .preview-card { flex-direction: column; } .preview-image { width: 100%; } }
</style>
