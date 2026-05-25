<template>
  <div class="photo-manager">
    <div class="pm-header">
      <div class="pm-title">
        <router-link to="/showcase" class="back-link">← Витрина</router-link>
        <h2>📷 Управление фотографиями</h2>
        <p v-if="equipment" class="pm-subtitle">{{ equipment.title }} (ID: {{ equipmentId }})</p>
      </div>
      <div class="pm-actions" v-if="equipment">
        <router-link :to="`/showcase/${equipmentId}`" class="btn-secondary">👁 Просмотр</router-link>
        <router-link :to="`/showcase/edit/${equipmentId}`" class="btn-secondary">✏️ Редактировать</router-link>
      </div>
    </div>

    <div v-if="loading" class="loading-state">
      <div class="spinner"></div>
      <p>Загрузка...</p>
    </div>

    <div v-else-if="!equipment" class="empty-state">
      <p>❌ Техника не найдена</p>
      <router-link to="/showcase" class="btn-primary">Вернуться к витрине</router-link>
    </div>

    <template v-else>
      <!-- Upload section -->
      <div class="card upload-section">
        <h3>📤 Загрузка изображений</h3>
        <div class="upload-info">
          <div class="info-badges">
            <span class="badge" :class="images.length >= 3 ? 'badge-success' : 'badge-warning'">
              {{ images.length }}/12 фото
            </span>
            <span class="badge badge-info">Мин. 3 для публикации</span>
            <span class="badge" :class="missingAngles.length === 0 ? 'badge-success' : 'badge-warning'">
              {{ missingAngles.length === 0 ? 'Все ракурсы' : `Не хватает: ${missingAngles.length}` }}
            </span>
          </div>
        </div>

        <!-- Required angles indicator -->
        <div class="angles-grid">
          <div v-for="a in angleOptions" :key="a.value" class="angle-indicator"
               :class="{ filled: hasAngle(a.value), required: a.required }">
            <span class="angle-icon">{{ a.icon }}</span>
            <span class="angle-name">{{ a.label }}</span>
            <span v-if="hasAngle(a.value)" class="angle-check">✅</span>
            <span v-else-if="a.required" class="angle-missing">⚠️</span>
          </div>
        </div>

        <!-- Tips -->
        <div class="tips-box">
          <p>💡 <strong>Советы для качественных фото:</strong></p>
          <ul>
            <li>Фотографируйте при дневном свете с расстояния 2-3 метра</li>
            <li>Убедитесь, что техника чистая и хорошо видна</li>
            <li>Избегайте посторонних объектов в кадре</li>
            <li>Форматы: JPG, PNG, WebP, HEIC (макс. 20 МБ)</li>
          </ul>
        </div>

        <!-- Drop zone -->
        <div class="drop-zone"
             :class="{ active: isDragging, disabled: images.length >= 12 }"
             @dragover.prevent="isDragging = true"
             @dragleave="isDragging = false"
             @drop.prevent="handleDrop"
             @click="triggerFileInput">
          <input type="file" ref="fileInput" multiple accept="image/*"
                 @change="handleFileSelect" style="display:none" />
          <div class="drop-content">
            <span class="drop-icon">{{ images.length >= 12 ? '🚫' : '📁' }}</span>
            <p v-if="images.length >= 12">Достигнут лимит (12 фото)</p>
            <p v-else>Перетащите файлы сюда или <strong>нажмите для выбора</strong></p>
            <small>Поддерживаемые форматы: JPG, PNG, WebP, HEIC</small>
          </div>
        </div>

        <!-- Upload queue -->
        <div v-if="uploadQueue.length" class="upload-queue">
          <h4>📋 Очередь загрузки ({{ uploadQueue.length }})</h4>
          <div class="queue-grid">
            <div v-for="(item, idx) in uploadQueue" :key="idx" class="queue-item"
                 :class="{ uploading: item.status === 'uploading', done: item.status === 'done', error: item.status === 'error' }">
              <img :src="item.preview" class="queue-thumb" />
              <div class="queue-info">
                <p class="queue-name">{{ item.file.name }}</p>
                <p class="queue-size">{{ formatSize(item.file.size) }}</p>
                <select v-model="item.angle" class="queue-angle">
                  <option v-for="a in angleOptions" :key="a.value" :value="a.value">{{ a.label }}</option>
                </select>
              </div>
              <div class="queue-status">
                <span v-if="item.status === 'pending'">⏳</span>
                <span v-else-if="item.status === 'uploading'" class="spinner-small"></span>
                <span v-else-if="item.status === 'done'">✅</span>
                <span v-else-if="item.status === 'error'" :title="item.error">❌</span>
              </div>
              <button v-if="item.status === 'pending'" @click="removeFromQueue(idx)" class="btn-icon" title="Убрать">🗑️</button>
            </div>
          </div>
          <div class="queue-actions">
            <button @click="uploadAll" class="btn-primary" :disabled="uploading || !uploadQueue.some(q => q.status === 'pending')">
              {{ uploading ? '⏳ Загрузка...' : '🚀 Загрузить все' }}
            </button>
            <button @click="clearQueue" class="btn-secondary" :disabled="uploading">🗑️ Очистить</button>
          </div>
          <div v-if="uploadProgress" class="progress-bar">
            <div class="progress-fill" :style="{ width: uploadProgress + '%' }"></div>
          </div>
        </div>
      </div>

      <!-- Existing images -->
      <div class="card images-section">
        <div class="section-header">
          <h3>🖼️ Загруженные изображения ({{ images.length }})</h3>
          <div class="section-actions">
            <button @click="saveOrder" class="btn-secondary" :disabled="!orderChanged">
              💾 Сохранить порядок
            </button>
          </div>
        </div>

        <div v-if="!images.length" class="empty-images">
          <p>📷 Нет загруженных изображений</p>
          <p>Используйте форму выше для загрузки фотографий</p>
        </div>

        <div v-else class="images-grid">
          <div v-for="(img, idx) in images" :key="img.id || idx"
               class="image-card" :class="{ main: img.is_main, dragging: dragIdx === idx }"
               draggable="true"
               @dragstart="startDrag(idx)"
               @dragover.prevent
               @drop.prevent="dropImage(idx)"
               @dragend="dragIdx = -1">
            
            <div class="image-preview">
              <img :src="getImageUrl(img)" :alt="img.angle" @click="openFullscreen(idx)" />
              <div class="image-badges">
                <span v-if="img.is_main" class="badge badge-primary">⭐ Главное</span>
                <span class="badge badge-dark">{{ idx + 1 }}</span>
              </div>
              <div class="image-zoom" @click="openFullscreen(idx)">🔍</div>
            </div>

            <div class="image-controls">
              <div class="control-row">
                <label>Ракурс:</label>
                <select v-model="img.angle" @change="markOrderChanged" class="angle-select">
                  <option v-for="a in angleOptions" :key="a.value" :value="a.value">{{ a.label }}</option>
                </select>
              </div>
              <div class="control-row actions">
                <button @click="setMainImage(idx)" class="btn-mini"
                        :class="{ active: img.is_main }" :disabled="img.is_main"
                        title="Сделать главным">⭐</button>
                <button @click="moveImage(idx, -1)" class="btn-mini" :disabled="idx === 0" title="Влево">◀</button>
                <button @click="moveImage(idx, 1)" class="btn-mini" :disabled="idx === images.length - 1" title="Вправо">▶</button>
                <button @click="confirmDelete(img)" class="btn-mini btn-danger" title="Удалить">🗑️</button>
              </div>
            </div>

            <div class="image-meta">
              <small>{{ img.width || '?' }}×{{ img.height || '?' }} | {{ getAngleLabel(img.angle) }}</small>
            </div>
          </div>
        </div>
      </div>

      <!-- Fullscreen viewer -->
      <div v-if="fullscreenIdx >= 0" class="fullscreen-overlay" @click.self="fullscreenIdx = -1">
        <div class="fullscreen-viewer">
          <button class="fs-close" @click="fullscreenIdx = -1">✕</button>
          <button class="fs-prev" @click="fullscreenIdx = Math.max(0, fullscreenIdx - 1)" :disabled="fullscreenIdx === 0">‹</button>
          <img :src="getImageUrl(images[fullscreenIdx], 'full')" class="fs-image" />
          <button class="fs-next" @click="fullscreenIdx = Math.min(images.length - 1, fullscreenIdx + 1)" :disabled="fullscreenIdx === images.length - 1">›</button>
          <div class="fs-info">
            {{ fullscreenIdx + 1 }} / {{ images.length }} — {{ getAngleLabel(images[fullscreenIdx]?.angle) }}
          </div>
        </div>
      </div>

      <!-- Delete confirmation -->
      <div v-if="deleteTarget" class="modal-overlay" @click.self="deleteTarget = null">
        <div class="modal-box">
          <h3>🗑️ Удалить изображение?</h3>
          <p>Ракурс: <strong>{{ getAngleLabel(deleteTarget.angle) }}</strong></p>
          <img :src="getImageUrl(deleteTarget)" class="modal-preview" />
          <div class="modal-actions">
            <button @click="deleteTarget = null" class="btn-secondary">Отмена</button>
            <button @click="deleteImage(deleteTarget)" class="btn-danger" :disabled="deleting">
              {{ deleting ? '...' : '🗑️ Удалить' }}
            </button>
          </div>
        </div>
      </div>
    </template>

    <p v-if="error" class="error-msg">{{ error }}</p>
    <p v-if="success" class="success-msg">{{ success }}</p>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/api'

const route = useRoute()
const equipmentId = computed(() => route.params.id)

const loading = ref(true)
const equipment = ref(null)
const images = ref([])
const error = ref('')
const success = ref('')
const uploading = ref(false)
const deleting = ref(false)
const isDragging = ref(false)
const dragIdx = ref(-1)
const fullscreenIdx = ref(-1)
const deleteTarget = ref(null)
const orderChanged = ref(false)
const uploadQueue = ref([])
const uploadProgress = ref(0)
const fileInput = ref(null)

const angleOptions = [
  { value: 'front', label: 'Спереди', icon: '🔲', required: true },
  { value: 'rear', label: 'Сзади', icon: '🔲', required: true },
  { value: 'left', label: 'Слева', icon: '🔲', required: true },
  { value: 'right', label: 'Справа', icon: '🔲', required: true },
  { value: 'cabin', label: 'Кабина', icon: '🪟', required: false },
  { value: 'bucket', label: 'Ковш/Рабочий орган', icon: '🪣', required: false },
  { value: 'panel', label: 'Панель управления', icon: '🎛️', required: false },
  { value: 'tires', label: 'Шины/Гусеницы', icon: '⚙️', required: false },
  { value: 'label', label: 'Маркировка', icon: '🏷️', required: false },
  { value: 'other', label: 'Другое', icon: '📷', required: false },
]

const missingAngles = computed(() => {
  const required = angleOptions.filter(a => a.required).map(a => a.value)
  return required.filter(a => !images.value.some(img => img.angle === a))
})

function hasAngle(angle) {
  return images.value.some(img => img.angle === angle)
}

function getAngleLabel(angle) {
  return angleOptions.find(a => a.value === angle)?.label || angle || 'Другое'
}

function getImageUrl(img, size = 'preview') {
  if (!img) return ''
  if (size === 'full') return img.url || img.file_path || ''
  return img.preview_url || img.thumb_url || img.url || img.file_path || ''
}

function formatSize(bytes) {
  if (!bytes) return ''
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

function triggerFileInput() {
  if (images.value.length >= 12) return
  fileInput.value?.click()
}

// --- Load data ---
async function loadData() {
  loading.value = true
  error.value = ''
  try {
    let eq
    try { eq = (await api.get(`/v1/showcase/equipment/${equipmentId.value}`)).data }
    catch { eq = (await api.get(`/equipment/${equipmentId.value}`)).data }
    equipment.value = eq

    try {
      const imgs = (await api.get(`/v1/showcase/equipment/${equipmentId.value}/images`)).data
      images.value = Array.isArray(imgs) ? imgs : []
    } catch {
      images.value = eq.images || []
    }
  } catch (e) {
    error.value = 'Не удалось загрузить данные'
    console.error(e)
  } finally {
    loading.value = false
  }
}

// --- File handling ---
function handleDrop(e) {
  isDragging.value = false
  addFilesToQueue(e.dataTransfer.files)
}

function handleFileSelect(e) {
  addFilesToQueue(e.target.files)
  e.target.value = ''
}

function addFilesToQueue(files) {
  const remaining = 12 - images.value.length - uploadQueue.value.filter(q => q.status !== 'done').length
  let added = 0

  for (const file of files) {
    if (added >= remaining) break
    if (!file.type.startsWith('image/')) continue
    if (file.size > 20 * 1024 * 1024) {
      error.value = `Файл ${file.name} превышает 20 МБ`
      continue
    }

    const usedAngles = [
      ...images.value.map(i => i.angle),
      ...uploadQueue.value.map(q => q.angle),
    ]
    const defaultAngles = ['front', 'rear', 'left', 'right', 'cabin', 'bucket', 'panel', 'tires', 'label', 'other']
    const nextAngle = defaultAngles.find(a => !usedAngles.includes(a)) || 'other'

    const reader = new FileReader()
    reader.onload = (ev) => {
      uploadQueue.value.push({
        file,
        preview: ev.target.result,
        angle: nextAngle,
        status: 'pending',
        error: null,
      })
    }
    reader.readAsDataURL(file)
    added++
  }
}

function removeFromQueue(idx) {
  uploadQueue.value.splice(idx, 1)
}

function clearQueue() {
  uploadQueue.value = uploadQueue.value.filter(q => q.status === 'done')
}

async function uploadAll() {
  uploading.value = true
  error.value = ''
  success.value = ''
  const pending = uploadQueue.value.filter(q => q.status === 'pending')
  let done = 0

  for (const item of pending) {
    item.status = 'uploading'
    uploadProgress.value = Math.round((done / pending.length) * 100)

    try {
      const fd = new FormData()
      fd.append('file', item.file)
      fd.append('angle', item.angle)
      fd.append('sort_order', String(images.value.length + done))

      const res = await api.post(
        `/v1/showcase/equipment/${equipmentId.value}/images`,
        fd,
        { headers: { 'Content-Type': undefined } }
      )

      item.status = 'done'
      images.value.push(res.data)
      done++
    } catch (e) {
      item.status = 'error'
      item.error = e.response?.data?.error || 'Ошибка загрузки'
      console.error('Upload error:', e)
    }
  }

  uploadProgress.value = 100
  uploading.value = false

  if (done > 0) {
    success.value = `✅ Загружено ${done} изображений`
    setTimeout(() => { success.value = '' }, 3000)
    await loadData()
  }

  setTimeout(() => {
    uploadQueue.value = uploadQueue.value.filter(q => q.status !== 'done')
    uploadProgress.value = 0
  }, 2000)
}

// --- Image management ---
function setMainImage(idx) {
  images.value.forEach((img, i) => { img.is_main = i === idx })
  orderChanged.value = true
}

function moveImage(idx, direction) {
  const newIdx = idx + direction
  if (newIdx < 0 || newIdx >= images.value.length) return
  const temp = images.value[idx]
  images.value[idx] = images.value[newIdx]
  images.value[newIdx] = temp
  images.value.forEach((img, i) => { img.sort_order = i })
  orderChanged.value = true
}

function startDrag(idx) {
  dragIdx.value = idx
}

function dropImage(idx) {
  if (dragIdx.value < 0 || dragIdx.value === idx) return
  const item = images.value.splice(dragIdx.value, 1)[0]
  images.value.splice(idx, 0, item)
  images.value.forEach((img, i) => { img.sort_order = i })
  dragIdx.value = -1
  orderChanged.value = true
}

function markOrderChanged() {
  orderChanged.value = true
}

async function saveOrder() {
  error.value = ''
  try {
    const orderData = images.value.map((img, idx) => ({
      id: img.id,
      sort_order: idx,
      angle: img.angle,
      is_main: img.is_main || false,
    }))
    await api.patch(`/v1/showcase/equipment/${equipmentId.value}/images/reorder`, { images: orderData })
    orderChanged.value = false
    success.value = '✅ Порядок сохранён'
    setTimeout(() => { success.value = '' }, 2000)
  } catch (e) {
    error.value = 'Ошибка сохранения порядка'
    console.error(e)
  }
}

function confirmDelete(img) {
  deleteTarget.value = img
}

async function deleteImage(img) {
  deleting.value = true
  error.value = ''
  try {
    await api.delete(`/v1/showcase/equipment/${equipmentId.value}/images/${img.id}`)
    images.value = images.value.filter(i => i.id !== img.id)
    if (img.is_main && images.value.length) {
      images.value[0].is_main = true
    }
    deleteTarget.value = null
    success.value = '✅ Изображение удалено'
    setTimeout(() => { success.value = '' }, 2000)
  } catch (e) {
    error.value = 'Ошибка удаления'
    console.error(e)
  } finally {
    deleting.value = false
  }
}

function openFullscreen(idx) {
  fullscreenIdx.value = idx
}

function handleKeydown(e) {
  if (fullscreenIdx.value < 0) return
  if (e.key === 'Escape') fullscreenIdx.value = -1
  if (e.key === 'ArrowLeft') fullscreenIdx.value = Math.max(0, fullscreenIdx.value - 1)
  if (e.key === 'ArrowRight') fullscreenIdx.value = Math.min(images.value.length - 1, fullscreenIdx.value + 1)
}

onMounted(() => {
  loadData()
  window.addEventListener('keydown', handleKeydown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeydown)
})
</script>

<style scoped>
.photo-manager { max-width: 1100px; margin: 0 auto; padding: 1rem; }
.pm-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 1.5rem; flex-wrap: wrap; gap: 1rem; }
.pm-title h2 { margin: 0.3rem 0; }
.pm-subtitle { color: var(--gray-600); font-size: 0.9rem; }
.back-link { color: var(--primary); text-decoration: none; font-size: 0.85rem; }
.back-link:hover { text-decoration: underline; }
.pm-actions { display: flex; gap: 0.5rem; }

.loading-state { text-align: center; padding: 3rem; }
.empty-state { text-align: center; padding: 3rem; }

.card { background: white; border-radius: var(--radius, 8px); box-shadow: 0 1px 3px rgba(0,0,0,0.1); padding: 1.5rem; margin-bottom: 1.5rem; }

.upload-info { margin-bottom: 1rem; }
.info-badges { display: flex; gap: 0.5rem; flex-wrap: wrap; }
.badge { padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; font-weight: 500; }
.badge-success { background: #dcfce7; color: #166534; }
.badge-warning { background: #fef3c7; color: #92400e; }
.badge-info { background: #dbeafe; color: #1e40af; }
.badge-primary { background: var(--primary, #2563eb); color: white; }
.badge-dark { background: rgba(0,0,0,0.6); color: white; }

.angles-grid { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 1rem; }
.angle-indicator { display: flex; align-items: center; gap: 0.3rem; padding: 0.4rem 0.7rem; border: 2px dashed var(--gray-300, #d1d5db); border-radius: 8px; font-size: 0.8rem; color: var(--gray-600, #4b5563); transition: all 0.2s; }
.angle-indicator.filled { border-color: #16a34a; border-style: solid; color: #16a34a; background: #f0fdf4; }
.angle-indicator.required:not(.filled) { border-color: #f59e0b; }

.tips-box { background: #eff6ff; padding: 1rem; border-radius: 8px; margin-bottom: 1rem; font-size: 0.85rem; }
.tips-box ul { margin: 0.5rem 0 0 1.2rem; padding: 0; }
.tips-box li { margin-bottom: 0.3rem; }

.drop-zone { border: 2px dashed var(--gray-300, #d1d5db); border-radius: 8px; padding: 2.5rem; text-align: center; cursor: pointer; transition: all 0.2s; margin-bottom: 1rem; }
.drop-zone:hover, .drop-zone.active { border-color: var(--primary, #2563eb); background: #eff6ff; }
.drop-zone.disabled { opacity: 0.5; cursor: not-allowed; }
.drop-content { display: flex; flex-direction: column; align-items: center; gap: 0.5rem; }
.drop-icon { font-size: 3rem; }

.upload-queue { margin-top: 1rem; }
.upload-queue h4 { margin-bottom: 0.75rem; }
.queue-grid { display: flex; flex-direction: column; gap: 0.5rem; margin-bottom: 1rem; }
.queue-item { display: flex; align-items: center; gap: 0.75rem; padding: 0.5rem; border: 1px solid var(--gray-200, #e5e7eb); border-radius: 8px; background: white; }
.queue-item.uploading { background: #eff6ff; border-color: var(--primary, #2563eb); }
.queue-item.done { background: #f0fdf4; border-color: #16a34a; }
.queue-item.error { background: #fef2f2; border-color: #dc2626; }
.queue-thumb { width: 50px; height: 50px; object-fit: cover; border-radius: 4px; }
.queue-info { flex: 1; }
.queue-name { font-size: 0.85rem; font-weight: 500; margin: 0; }
.queue-size { font-size: 0.75rem; color: var(--gray-500, #6b7280); margin: 0; }
.queue-angle { font-size: 0.8rem; padding: 0.2rem; border-radius: 4px; border: 1px solid var(--gray-300, #d1d5db); margin-top: 0.2rem; }
.queue-status { font-size: 1.2rem; }
.queue-actions { display: flex; gap: 0.5rem; }

.progress-bar { height: 6px; background: var(--gray-200, #e5e7eb); border-radius: 3px; margin-top: 0.75rem; overflow: hidden; }
.progress-fill { height: 100%; background: var(--primary, #2563eb); border-radius: 3px; transition: width 0.3s; }

.section-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; flex-wrap: wrap; gap: 0.5rem; }
.section-header h3 { margin: 0; }

.empty-images { text-align: center; padding: 2rem; color: var(--gray-500, #6b7280); }

.images-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 1rem; }
.image-card { border: 2px solid var(--gray-200, #e5e7eb); border-radius: 8px; overflow: hidden; transition: all 0.2s; cursor: grab; background: white; }
.image-card:hover { box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
.image-card.main { border-color: var(--primary, #2563eb); }
.image-card.dragging { opacity: 0.5; }

.image-preview { position: relative; aspect-ratio: 4/3; overflow: hidden; background: var(--gray-100, #f3f4f6); }
.image-preview img { width: 100%; height: 100%; object-fit: cover; cursor: zoom-in; }
.image-badges { position: absolute; top: 6px; left: 6px; display: flex; gap: 4px; }
.image-zoom { position: absolute; top: 6px; right: 6px; background: rgba(0,0,0,0.5); color: white; width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; cursor: pointer; opacity: 0; transition: opacity 0.2s; font-size: 0.8rem; }
.image-card:hover .image-zoom { opacity: 1; }

.image-controls { padding: 0.5rem; }
.control-row { display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.3rem; }
.control-row label { font-size: 0.75rem; color: var(--gray-600, #4b5563); white-space: nowrap; }
.angle-select { flex: 1; font-size: 0.8rem; padding: 0.2rem; border-radius: 4px; border: 1px solid var(--gray-300, #d1d5db); }
.control-row.actions { justify-content: flex-end; gap: 0.3rem; }

.btn-mini { padding: 0.25rem 0.4rem; border: none; border-radius: 4px; cursor: pointer; font-size: 0.8rem; background: var(--gray-100, #f3f4f6); transition: all 0.15s; }
.btn-mini:hover { background: var(--gray-200, #e5e7eb); }
.btn-mini.active { background: #fbbf24; color: #000; }
.btn-mini:disabled { opacity: 0.4; cursor: not-allowed; }
.btn-danger { background: #fee2e2; color: #dc2626; }
.btn-danger:hover { background: #fecaca; }
.btn-icon { background: none; border: none; cursor: pointer; font-size: 1rem; padding: 0.2rem; }

.image-meta { padding: 0 0.5rem 0.5rem; }
.image-meta small { color: var(--gray-500, #6b7280); font-size: 0.7rem; }

.spinner { width: 32px; height: 32px; border: 3px solid var(--gray-200, #e5e7eb); border-top-color: var(--primary, #2563eb); border-radius: 50%; animation: spin 0.8s linear infinite; margin: 0 auto; }
.spinner-small { display: inline-block; width: 16px; height: 16px; border: 2px solid var(--gray-200, #e5e7eb); border-top-color: var(--primary, #2563eb); border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.fullscreen-overlay { position: fixed; inset: 0; background: rgba(0,0,0,0.92); z-index: 1000; display: flex; align-items: center; justify-content: center; }
.fullscreen-viewer { position: relative; max-width: 95vw; max-height: 95vh; display: flex; align-items: center; }
.fs-image { max-width: 85vw; max-height: 85vh; object-fit: contain; border-radius: 4px; }
.fs-close { position: fixed; top: 1rem; right: 1rem; background: rgba(255,255,255,0.2); color: white; border: none; font-size: 1.5rem; width: 40px; height: 40px; border-radius: 50%; cursor: pointer; z-index: 1001; }
.fs-close:hover { background: rgba(255,255,255,0.3); }
.fs-prev, .fs-next { background: rgba(255,255,255,0.15); color: white; border: none; font-size: 2.5rem; padding: 1rem 0.8rem; cursor: pointer; border-radius: 8px; }
.fs-prev:hover, .fs-next:hover { background: rgba(255,255,255,0.25); }
.fs-prev:disabled, .fs-next:disabled { opacity: 0.3; cursor: not-allowed; }
.fs-info { position: fixed; bottom: 1.5rem; left: 50%; transform: translateX(-50%); color: white; background: rgba(0,0,0,0.6); padding: 0.5rem 1rem; border-radius: 20px; font-size: 0.9rem; }

.modal-overlay { position: fixed; inset: 0; background: rgba(0,0,0,0.5); z-index: 900; display: flex; align-items: center; justify-content: center; }
.modal-box { background: white; border-radius: 12px; padding: 1.5rem; max-width: 400px; width: 90%; text-align: center; }
.modal-box h3 { margin-top: 0; }
.modal-preview { width: 200px; height: 150px; object-fit: cover; border-radius: 8px; margin: 1rem auto; display: block; }
.modal-actions { display: flex; gap: 0.75rem; justify-content: center; margin-top: 1rem; }

.btn-primary { padding: 0.5rem 1.2rem; background: var(--primary, #2563eb); color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: 500; }
.btn-primary:hover { opacity: 0.9; }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-secondary { padding: 0.5rem 1rem; background: var(--gray-100, #f3f4f6); border: 1px solid var(--gray-300, #d1d5db); border-radius: 8px; cursor: pointer; font-weight: 500; text-decoration: none; color: inherit; }
.btn-secondary:hover { background: var(--gray-200, #e5e7eb); }
.btn-secondary:disabled { opacity: 0.5; cursor: not-allowed; }

.error-msg { color: #dc2626; font-weight: 500; margin-top: 1rem; }
.success-msg { color: #16a34a; font-weight: 500; margin-top: 1rem; }

@media (max-width: 768px) {
  .pm-header { flex-direction: column; }
  .images-grid { grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); }
  .angles-grid { gap: 0.3rem; }
  .angle-indicator { padding: 0.3rem 0.5rem; font-size: 0.7rem; }
}
</style>