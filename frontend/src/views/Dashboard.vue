<template>
  <div>
    <h2 class="mb-1">📊 Дашборд рейтингов (тестовые данные)</h2>

    <div v-if="loading" class="card">Загрузка данных...</div>

    <div v-else>
      <!-- Summary cards -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-value">{{ users.length }}</div>
          <div class="stat-label">Пользователей</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{{ avgScore }}</div>
          <div class="stat-label">Средний рейтинг</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{{ totalRentals }}</div>
          <div class="stat-label">Всего аренд</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{{ excellentCount }}</div>
          <div class="stat-label">Отличных (>80)</div>
        </div>
      </div>

      <!-- Bar chart: scores by user -->
      <div class="card mt-1">
        <h3>Итоговый рейтинг по пользователям</h3>
        <div class="chart-container">
          <div v-for="u in sortedUsers" :key="u.email" class="chart-row">
            <span class="chart-label">{{ u.email.split('@')[0] }}</span>
            <div class="chart-bar-wrapper">
              <div class="chart-bar" :style="{ width: u.score + '%', background: scoreColor(u.score) }">
                {{ u.score.toFixed(1) }}
              </div>
            </div>
            <span class="chart-profile">{{ profileLabel(u.profile) }}</span>
          </div>
        </div>
      </div>

      <!-- Component comparison -->
      <div class="card mt-1">
        <h3>Компоненты рейтинга (Acc / Fin / Perf)</h3>
        <div class="components-chart">
          <div v-for="u in sortedUsers" :key="u.email + '-comp'" class="comp-row">
            <span class="comp-label">{{ u.email.split('@')[0] }}</span>
            <div class="comp-bars">
              <div class="comp-bar acc" :style="{ width: u.acc + '%' }" :title="'Acc: ' + u.acc.toFixed(1)"></div>
              <div class="comp-bar fin" :style="{ width: u.fin + '%' }" :title="'Fin: ' + u.fin.toFixed(1)"></div>
              <div class="comp-bar perf" :style="{ width: u.perf + '%' }" :title="'Perf: ' + u.perf.toFixed(1)"></div>
            </div>
          </div>
          <div class="legend">
            <span class="legend-item"><span class="dot acc"></span> Аккуратность</span>
            <span class="legend-item"><span class="dot fin"></span> Финансы</span>
            <span class="legend-item"><span class="dot perf"></span> Исполнение</span>
          </div>
        </div>
      </div>

      <!-- Distribution -->
      <div class="card mt-1">
        <h3>Распределение по категориям</h3>
        <div class="distribution">
          <div v-for="cat in categories" :key="cat.label" class="dist-item">
            <div class="dist-bar" :style="{ height: (cat.count / users.length * 100) + '%', background: cat.color }"></div>
            <div class="dist-label">{{ cat.label }}</div>
            <div class="dist-count">{{ cat.count }}</div>
          </div>
        </div>
      </div>

      <!-- K_stability chart -->
      <div class="card mt-1">
        <h3>Коэффициент стабильности (K) vs Количество аренд</h3>
        <div class="scatter-chart">
          <div v-for="u in users" :key="u.email + '-k'"
               class="scatter-point"
               :style="{ left: (u.rentals / maxRentals * 90) + '%', bottom: ((u.k - 0.5) / 0.7 * 80) + '%' }"
               :title="u.email.split('@')[0] + ': K=' + u.k.toFixed(3) + ', N=' + u.rentals">
          </div>
          <div class="scatter-x-label">Количество аренд →</div>
          <div class="scatter-y-label">K_stability →</div>
        </div>
      </div>

      <!-- Data table -->
      <div class="card mt-1">
        <h3>Таблица данных</h3>
        <table class="data-table">
          <thead>
            <tr>
              <th>Пользователь</th>
              <th>Профиль</th>
              <th>Рейтинг</th>
              <th>Acc</th>
              <th>Fin</th>
              <th>Perf</th>
              <th>K</th>
              <th>Аренд</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="u in sortedUsers" :key="u.email + '-tbl'">
              <td>{{ u.email.split('@')[0] }}</td>
              <td><span class="badge" :class="'badge-' + u.profile">{{ profileLabel(u.profile) }}</span></td>
              <td><strong :style="{ color: scoreColor(u.score) }">{{ u.score.toFixed(1) }}</strong></td>
              <td>{{ u.acc.toFixed(1) }}</td>
              <td>{{ u.fin.toFixed(1) }}</td>
              <td>{{ u.perf.toFixed(1) }}</td>
              <td>{{ u.k.toFixed(3) }}</td>
              <td>{{ u.rentals }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'

const users = ref([])
const loading = ref(true)

onMounted(async () => {
  try {
    const resp = await fetch('/seed_ratings.json')
    if (resp.ok) {
      users.value = await resp.json()
    }
  } catch (e) {
    console.error('Failed to load seed data:', e)
  }
  loading.value = false
})

const sortedUsers = computed(() => [...users.value].sort((a, b) => b.score - a.score))
const avgScore = computed(() => {
  if (!users.value.length) return 0
  return (users.value.reduce((s, u) => s + u.score, 0) / users.value.length).toFixed(1)
})
const totalRentals = computed(() => users.value.reduce((s, u) => s + u.rentals, 0))
const excellentCount = computed(() => users.value.filter(u => u.score > 80).length)
const maxRentals = computed(() => Math.max(...users.value.map(u => u.rentals), 1))

const categories = computed(() => [
  { label: 'Отлично (>80)', count: users.value.filter(u => u.score > 80).length, color: '#4caf50' },
  { label: 'Хорошо (60-80)', count: users.value.filter(u => u.score > 60 && u.score <= 80).length, color: '#8bc34a' },
  { label: 'Средне (40-60)', count: users.value.filter(u => u.score > 40 && u.score <= 60).length, color: '#ff9800' },
  { label: 'Плохо (<40)', count: users.value.filter(u => u.score <= 40).length, color: '#f44336' },
])

function scoreColor(score) {
  if (score > 80) return '#4caf50'
  if (score > 60) return '#8bc34a'
  if (score > 40) return '#ff9800'
  return '#f44336'
}

function profileLabel(p) {
  const m = {
    excellent: 'Отличный', good: 'Хороший', average: 'Средний',
    below_average: 'Ниже среднего', poor: 'Плохой', new_user: 'Новичок',
    improving: 'Растущий', declining: 'Падающий', volatile: 'Нестабильный'
  }
  return m[p] || p
}
</script>

<style scoped>
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 1rem;
  margin-bottom: 1rem;
}
.stat-card {
  background: white;
  border-radius: 8px;
  padding: 1.2rem;
  text-align: center;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}
.stat-value { font-size: 2rem; font-weight: bold; color: #667eea; }
.stat-label { font-size: 0.85rem; color: #666; margin-top: 0.3rem; }

.chart-container { margin-top: 1rem; }
.chart-row { display: flex; align-items: center; margin-bottom: 0.4rem; gap: 0.5rem; }
.chart-label { min-width: 80px; font-size: 0.8rem; text-align: right; }
.chart-bar-wrapper { flex: 1; background: #f0f0f0; border-radius: 4px; height: 22px; }
.chart-bar {
  height: 100%; border-radius: 4px; color: white; font-size: 0.75rem;
  display: flex; align-items: center; padding-left: 6px; min-width: 30px;
  transition: width 0.5s ease;
}
.chart-profile { min-width: 100px; font-size: 0.75rem; color: #888; }

.components-chart { margin-top: 1rem; }
.comp-row { display: flex; align-items: center; margin-bottom: 0.5rem; gap: 0.5rem; }
.comp-label { min-width: 80px; font-size: 0.8rem; text-align: right; }
.comp-bars { flex: 1; display: flex; flex-direction: column; gap: 2px; }
.comp-bar { height: 6px; border-radius: 3px; transition: width 0.5s ease; }
.comp-bar.acc { background: #4caf50; }
.comp-bar.fin { background: #2196f3; }
.comp-bar.perf { background: #ff9800; }
.legend { display: flex; gap: 1.5rem; margin-top: 1rem; justify-content: center; }
.legend-item { display: flex; align-items: center; gap: 0.3rem; font-size: 0.8rem; }
.dot { width: 10px; height: 10px; border-radius: 50%; }
.dot.acc { background: #4caf50; }
.dot.fin { background: #2196f3; }
.dot.perf { background: #ff9800; }

.distribution {
  display: flex; justify-content: space-around; align-items: flex-end;
  height: 200px; padding: 1rem 0; border-bottom: 2px solid #eee;
}
.dist-item { display: flex; flex-direction: column; align-items: center; flex: 1; }
.dist-bar { width: 40px; border-radius: 4px 4px 0 0; transition: height 0.5s ease; min-height: 4px; }
.dist-label { font-size: 0.75rem; margin-top: 0.5rem; text-align: center; }
.dist-count { font-weight: bold; font-size: 1.1rem; }

.scatter-chart {
  position: relative; height: 250px; background: #fafafa;
  border-left: 2px solid #ccc; border-bottom: 2px solid #ccc;
  margin: 1rem 0; padding: 1rem;
}
.scatter-point {
  position: absolute; width: 12px; height: 12px; border-radius: 50%;
  background: #667eea; opacity: 0.8; transform: translate(-50%, 50%);
  cursor: pointer;
}
.scatter-point:hover { opacity: 1; transform: translate(-50%, 50%) scale(1.5); }
.scatter-x-label { position: absolute; bottom: -25px; right: 10px; font-size: 0.75rem; color: #888; }
.scatter-y-label { position: absolute; top: 5px; left: 10px; font-size: 0.75rem; color: #888; }

.data-table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
.data-table th, .data-table td { padding: 0.5rem; border-bottom: 1px solid #eee; text-align: left; }
.data-table th { background: #f5f5f5; font-weight: 600; }
.badge { padding: 2px 8px; border-radius: 4px; font-size: 0.75rem; }
.badge-excellent { background: #e8f5e9; color: #2e7d32; }
.badge-good { background: #f1f8e9; color: #558b2f; }
.badge-average { background: #fff3e0; color: #e65100; }
.badge-below_average { background: #fbe9e7; color: #bf360c; }
.badge-poor { background: #ffebee; color: #c62828; }
.badge-new_user { background: #e3f2fd; color: #1565c0; }
.badge-improving { background: #e8f5e9; color: #1b5e20; }
.badge-declining { background: #fce4ec; color: #880e4f; }
.badge-volatile { background: #f3e5f5; color: #6a1b9a; }
</style>
