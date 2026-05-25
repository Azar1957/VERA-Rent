<template>
  <div>
    <h2 class="mb-1">Профиль</h2>
    <div class="card" v-if="auth.user">
      <p><strong>Email:</strong> {{ auth.user.email }}</p>
      <p><strong>Роль:</strong> {{ auth.user.role === 'owner' ? 'Владелец' : 'Арендатор' }}</p>
      <p v-if="auth.user.company"><strong>Компания:</strong> {{ auth.user.company }}</p>
      <p><strong>KYC:</strong> <span :class="kycBadge">{{ auth.user.kyc_status }}</span></p>
    </div>

    <div class="card mt-1">
      <h3>Мой рейтинг</h3>
      <div v-if="rating">
        <div class="rating-overview">
          <div class="rating-score-circle">
            <span class="score-value">{{ rating.overall_score ?? rating.final_score }}</span>
            <span class="score-max">/100</span>
          </div>
          <div class="rating-factor" v-if="rating.stability_factor">
            <small>K<sub>стабильности</sub>: {{ rating.stability_factor }}</small>
          </div>
        </div>

        <div class="rating-components">
          <div class="rating-bar">
            <label>🔧 Аккуратность (Acc)</label>
            <div class="progress-bar">
              <div class="progress-fill acc" :style="{ width: accPercent + '%' }"></div>
            </div>
            <span>{{ accValue }}</span>
          </div>
          <div class="rating-bar">
            <label>💰 Финансовая дисциплина (Fin)</label>
            <div class="progress-bar">
              <div class="progress-fill fin" :style="{ width: finPercent + '%' }"></div>
            </div>
            <span>{{ finValue }}</span>
          </div>
          <div class="rating-bar">
            <label>📋 Исполнение обязательств (Perf)</label>
            <div class="progress-bar">
              <div class="progress-fill perf" :style="{ width: perfPercent + '%' }"></div>
            </div>
            <span>{{ perfValue }}</span>
          </div>
        </div>

        <p class="rating-meta">
          Аренд завершено: <strong>{{ rating.num_rentals }}</strong>
          <span v-if="rating.updated_at"> | Обновлено: {{ new Date(rating.updated_at).toLocaleString() }}</span>
        </p>

        <details class="mt-1" v-if="audit.length">
          <summary>История изменений рейтинга ({{ audit.length }})</summary>
          <table class="audit-table">
            <thead>
              <tr><th>Дата</th><th>Было</th><th>Стало</th><th>Причина</th></tr>
            </thead>
            <tbody>
              <tr v-for="(a, i) in audit" :key="i">
                <td>{{ a.timestamp ? new Date(a.timestamp).toLocaleDateString() : '—' }}</td>
                <td>{{ a.old_score }}</td>
                <td>{{ a.new_score }}</td>
                <td>{{ a.reason }}</td>
              </tr>
            </tbody>
          </table>
        </details>
      </div>
      <p v-else>Нет истории аренд</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/api'

const auth = useAuthStore()
const rating = ref(null)
const audit = ref([])

const kycBadge = computed(() => {
  const m = { approved: 'badge badge-success', pending: 'badge badge-warning', rejected: 'badge badge-danger' }
  return m[auth.user?.kyc_status] || 'badge badge-warning'
})

const accValue = computed(() => {
  if (!rating.value) return 0
  return rating.value.components?.accuracy ?? rating.value.acc ?? 50
})
const finValue = computed(() => {
  if (!rating.value) return 0
  return rating.value.components?.financial ?? rating.value.fin ?? 70
})
const perfValue = computed(() => {
  if (!rating.value) return 0
  return rating.value.components?.performance ?? rating.value.perf ?? 80
})
const accPercent = computed(() => Math.min(100, Math.max(0, accValue.value)))
const finPercent = computed(() => Math.min(100, Math.max(0, finValue.value)))
const perfPercent = computed(() => Math.min(100, Math.max(0, perfValue.value)))

onMounted(async () => {
  try {
    const { data } = await api.get('/rating/me')
    rating.value = data
  } catch {}
  try {
    const uid = auth.user?.id
    if (uid) {
      const { data } = await api.get(`/rating/${uid}/audit`)
      audit.value = data
    }
  } catch {}
})
</script>

<style scoped>
.rating-overview {
  text-align: center;
  margin-bottom: 1.5rem;
}
.rating-score-circle {
  display: inline-block;
  padding: 1rem 1.5rem;
  border-radius: 50%;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}
.score-value {
  font-size: 2.5rem;
  font-weight: bold;
}
.score-max {
  font-size: 1rem;
  opacity: 0.7;
}
.rating-factor {
  margin-top: 0.5rem;
  color: #666;
}
.rating-components {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  margin: 1.5rem 0;
}
.rating-bar {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}
.rating-bar label {
  min-width: 260px;
  font-size: 0.9rem;
}
.progress-bar {
  flex: 1;
  height: 12px;
  background: #e0e0e0;
  border-radius: 6px;
  overflow: hidden;
}
.progress-fill {
  height: 100%;
  border-radius: 6px;
  transition: width 0.5s ease;
}
.progress-fill.acc { background: #4caf50; }
.progress-fill.fin { background: #2196f3; }
.progress-fill.perf { background: #ff9800; }
.rating-bar span {
  min-width: 40px;
  text-align: right;
  font-weight: bold;
}
.rating-meta {
  color: #666;
  font-size: 0.85rem;
  margin-top: 1rem;
}
.audit-table {
  width: 100%;
  border-collapse: collapse;
  margin-top: 0.5rem;
  font-size: 0.85rem;
}
.audit-table th, .audit-table td {
  padding: 0.4rem 0.6rem;
  border-bottom: 1px solid #eee;
  text-align: left;
}
.audit-table th {
  background: #f5f5f5;
}
</style>
