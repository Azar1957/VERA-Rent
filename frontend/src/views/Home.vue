<template>
  <div class="home-page">
    <!-- Hero Section -->
    <section class="hero">
      <div class="hero-container">
        <div class="hero-grid">
          <div class="hero-content">
            <div class="hero-badge">
              <span>&#9881;</span> Надёжный партнёр в аренде техники
            </div>
            <h1>Аренда строительной техники <br> по всей Европе</h1>
            <p class="hero-subtitle">
              Экскаваторы, бульдозеры, краны и погрузчики — доставим на объект в день заказа.
              Прозрачные цены и полное сопровождение.
            </p>

            <div class="search-card">
              <div class="search-form">
                <div class="search-group">
                  <label>&#128296; Техника</label>
                  <select v-model="searchCategory">
                    <option value="">Все категории</option>
                    <option value="excavator">Экскаватор</option>
                    <option value="loader">Погрузчик</option>
                    <option value="bulldozer">Бульдозер</option>
                    <option value="crane">Автокран</option>
                    <option value="dump_truck">Самосвал</option>
                    <option value="compactor">Виброплита</option>
                    <option value="aerial">Вышка</option>
                  </select>
                </div>
                <div class="search-group">
                  <label>&#128205; Локация</label>
                  <input type="text" v-model="searchLocation" placeholder="Город или объект">
                </div>
                <div class="search-group">
                  <label>&#128197; С</label>
                  <input type="date" v-model="searchDateFrom">
                </div>
                <div class="search-group">
                  <label>&#128198; По</label>
                  <input type="date" v-model="searchDateTo">
                </div>
                <button class="search-btn" @click="doSearch">
                  Найти технику &#8594;
                </button>
              </div>
            </div>

            <div class="hero-stats">
              <div class="stat-item">
                <h3>500+</h3>
                <p>единиц техники</p>
              </div>
              <div class="stat-item">
                <h3>98%</h3>
                <p>довольных клиентов</p>
              </div>
              <div class="stat-item">
                <h3>24/7</h3>
                <p>поддержка</p>
              </div>
            </div>
          </div>

          <div class="hero-image">
            <img
              src="https://images.unsplash.com/photo-1581092335456-fa742ba7e476?w=500&h=400&fit=crop"
              alt="строительная техника"
            >
          </div>
        </div>
      </div>
    </section>

    <!-- Категории -->
    <section class="categories-section">
      <div class="section-container">
        <h2 class="section-title">Техника по направлениям</h2>
        <div class="categories-grid">
          <div
            v-for="cat in categories"
            :key="cat.value"
            class="category-card"
            @click="goCategory(cat.value)"
          >
            <div class="cat-icon">{{ cat.icon }}</div>
            <h4>{{ cat.label }}</h4>
            <p>{{ cat.desc }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- Популярная техника -->
    <section class="popular-section">
      <div class="section-container">
        <h2 class="section-title">&#128293; Популярная техника</h2>
        <div class="equipment-grid" v-if="popularItems.length">
          <div
            v-for="item in popularItems"
            :key="item.id"
            class="equip-card"
            @click="$router.push(`/showcase/${item.id}`)"
          >
            <img
              class="equip-img"
              :src="item.main_image_url || 'https://images.unsplash.com/photo-1572855345990-8e09d33c6d2a?w=400&h=240&fit=crop'"
              :alt="item.title"
            >
            <div class="equip-info">
              <div class="equip-title">{{ item.title }}</div>
              <div class="equip-desc">{{ getCategoryLabel(item.category) }}</div>
              <div class="equip-price">
                {{ formatPrice(item.price_day) }} <span>/ день</span>
              </div>
              <button class="rent-btn" @click.stop="$router.push(`/showcase/${item.id}`)">
                Подробнее
              </button>
            </div>
          </div>
        </div>
        <div v-else class="loading-text">Загрузка каталога...</div>
        <div class="text-center mt-2">
          <router-link to="/showcase" class="view-all-btn">
            Смотреть весь каталог &#8594;
          </router-link>
        </div>
      </div>
    </section>

    <!-- Как арендовать -->
    <section class="steps-section">
      <div class="section-container">
        <h2 class="section-title">Как арендовать технику?</h2>
        <div class="steps-grid">
          <div class="step-item" v-for="(step, i) in steps" :key="i">
            <div class="step-number">{{ i + 1 }}</div>
            <h3>{{ step.title }}</h3>
            <p>{{ step.desc }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- Преимущества -->
    <section class="advantages-section">
      <div class="section-container">
        <h2 class="section-title">Почему VERA-Rent?</h2>
        <div class="advantages-grid">
          <div class="adv-card" v-for="(adv, i) in advantages" :key="i">
            <div class="adv-icon">{{ adv.icon }}</div>
            <h4>{{ adv.title }}</h4>
            <p>{{ adv.desc }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- CTA -->
    <section class="cta-section">
      <div class="section-container">
        <h2>Нужна консультация или подбор?</h2>
        <p>Оставьте заявку — наш специалист подберёт оптимальную технику под ваш бюджет и задачи</p>
        <router-link v-if="!auth.isLoggedIn" to="/register" class="cta-btn">
          Зарегистрироваться
        </router-link>
        <router-link v-else to="/showcase" class="cta-btn">
          Перейти в каталог
        </router-link>
      </div>
    </section>

    <!-- Footer -->
    <footer class="home-footer">
      <div class="section-container">
        <div class="footer-grid">
          <div class="footer-col">
            <div class="footer-logo">VERA-Rent</div>
            <p>&#128205; Berlin, Germany</p>
            <p>&#128222; +49 (30) 123-45-67</p>
            <p>&#9993; rent@vera-rent.com</p>
          </div>
          <div class="footer-col">
            <h4>Каталог</h4>
            <ul>
              <li><router-link to="/showcase?category=excavator">Экскаваторы</router-link></li>
              <li><router-link to="/showcase?category=loader">Погрузчики</router-link></li>
              <li><router-link to="/showcase?category=crane">Автокраны</router-link></li>
              <li><router-link to="/showcase?category=bulldozer">Бульдозеры</router-link></li>
            </ul>
          </div>
          <div class="footer-col">
            <h4>Клиентам</h4>
            <ul>
              <li><a href="#">Как арендовать</a></li>
              <li><a href="#">Документы</a></li>
              <li><a href="#">Частые вопросы</a></li>
              <li><a href="#">Отзывы</a></li>
            </ul>
          </div>
          <div class="footer-col">
            <h4>Платформа</h4>
            <ul>
              <li><router-link to="/showcase">Витрина</router-link></li>
              <li><router-link to="/equipment">Каталог</router-link></li>
              <li><router-link to="/login">Вход</router-link></li>
              <li><router-link to="/register">Регистрация</router-link></li>
            </ul>
          </div>
        </div>
        <div class="copyright">
          &copy; 2026 VERA-Rent. Аренда строительной техники. Все права защищены.
        </div>
      </div>
    </footer>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import api from '@/api'

const router = useRouter()
const auth = useAuthStore()

const searchCategory = ref('')
const searchLocation = ref('')
const searchDateFrom = ref('')
const searchDateTo = ref('')
const popularItems = ref([])

const categories = [
  { value: 'excavator', icon: '🏗️', label: 'Экскаваторы', desc: 'от 6т до 45т' },
  { value: 'bulldozer', icon: '🚜', label: 'Бульдозеры', desc: 'мощность до 400 л.с.' },
  { value: 'crane', icon: '🏗️', label: 'Автокраны', desc: 'грузоподъёмность 25-100т' },
  { value: 'loader', icon: '🚛', label: 'Погрузчики', desc: 'фронтальные / телескопические' },
  { value: 'dump_truck', icon: '🚚', label: 'Самосвалы', desc: 'объём кузова до 30 м³' },
  { value: 'compactor', icon: '⚙️', label: 'Виброплиты', desc: 'уплотнение грунта' },
  { value: 'aerial', icon: '🔧', label: 'Вышки', desc: 'высота подъёма до 40м' },
  { value: 'other', icon: '🔩', label: 'Другое', desc: 'спецтехника' }
]

const steps = [
  { title: 'Выберите технику', desc: 'Подберите модель из каталога или по параметрам' },
  { title: 'Оставьте заявку', desc: 'Укажите даты и локацию — мы свяжемся за 15 мин' },
  { title: 'Подпишите договор', desc: 'Электронно через eIDAS или у вас на объекте' },
  { title: 'Получите технику', desc: 'Доставка с инструктажем 24/7' }
]

const advantages = [
  { icon: '✅', title: 'Гарантия исправности', desc: 'Каждая единица проходит ТО перед выдачей' },
  { icon: '⏱️', title: 'Срочная доставка', desc: 'Приедем на объект в течение 3 часов' },
  { icon: '🛡️', title: 'Страховка включена', desc: 'Полная страховка техники без скрытых платежей' },
  { icon: '📞', title: '24/7 поддержка', desc: 'Механик на связи и замена при поломке' },
  { icon: '⭐', title: 'Рейтинг доверия', desc: 'Трёхфакторная система оценки арендаторов' },
  { icon: '🤖', title: 'ИИ-ассистент', desc: 'Умный подбор техники и консультации' }
]

const categoryMap = {}
categories.forEach(c => { categoryMap[c.value] = c.label })

function getCategoryLabel(val) {
  return categoryMap[val] || val || 'Техника'
}

function formatPrice(cents) {
  if (!cents) return '—'
  return (cents / 100).toLocaleString('de-DE', { style: 'currency', currency: 'EUR' })
}

function doSearch() {
  const q = new URLSearchParams()
  if (searchCategory.value) q.set('category', searchCategory.value)
  if (searchLocation.value) q.set('q', searchLocation.value)
  router.push('/showcase' + (q.toString() ? '?' + q.toString() : ''))
}

function goCategory(cat) {
  router.push(`/showcase?category=${cat}`)
}

onMounted(async () => {
  try {
    const { data } = await api.get('/v1/showcase/equipment', { params: { limit: 4, sort_by: 'created_at' } })
    popularItems.value = data.items || data || []
  } catch {
    popularItems.value = []
  }
})
</script>

<style scoped>
/* ===== Общие ===== */
.home-page {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  color: #1e293b;
  line-height: 1.5;
  margin: -2rem -1rem 0;
  width: calc(100% + 2rem);
}

.section-container {
  max-width: 1280px;
  margin: 0 auto;
  padding: 0 24px;
}

.section-title {
  font-size: 2rem;
  font-weight: 700;
  text-align: center;
  margin-bottom: 48px;
  color: #0f172a;
}

.text-center { text-align: center; }
.mt-2 { margin-top: 2rem; }

/* ===== Hero ===== */
.hero {
  background:
    linear-gradient(120deg, rgba(254,249,230,0.88) 0%, rgba(255,244,226,0.82) 50%, rgba(255,244,226,0.7) 100%),
    url('https://images.unsplash.com/photo-1504307651254-35680f356dfd?w=1920&q=80&fit=crop') center/cover no-repeat;
  padding: 60px 0 70px;
  position: relative;
}

.hero-container {
  max-width: 1280px;
  margin: 0 auto;
  padding: 0 24px;
}

.hero-grid {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 40px;
}

.hero-content {
  flex: 1.2;
  min-width: 320px;
}

.hero-badge {
  background: rgba(230, 126, 34, 0.15);
  color: #e67e22;
  display: inline-block;
  padding: 6px 16px;
  border-radius: 40px;
  font-weight: 600;
  font-size: 0.85rem;
  margin-bottom: 20px;
}

.hero-content h1 {
  font-size: 3rem;
  font-weight: 800;
  line-height: 1.2;
  margin-bottom: 20px;
  color: #1e293b;
}

.hero-subtitle {
  font-size: 1.1rem;
  color: #475569;
  max-width: 550px;
  margin-bottom: 32px;
}

.hero-image {
  flex: 0.9;
  text-align: center;
  min-width: 280px;
}

.hero-image img {
  max-width: 100%;
  border-radius: 32px;
  box-shadow: 0 25px 40px -12px rgba(0, 0, 0, 0.2);
  object-fit: cover;
}

/* Search Card */
.search-card {
  background: white;
  border-radius: 28px;
  box-shadow: 0 20px 35px -12px rgba(0, 0, 0, 0.1);
  padding: 24px 28px;
  margin-top: 20px;
}

.search-form {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  align-items: flex-end;
}

.search-group {
  flex: 1;
  min-width: 140px;
}

.search-group label {
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  color: #5b6e8c;
  display: block;
  margin-bottom: 6px;
}

.search-group input,
.search-group select {
  width: 100%;
  padding: 12px 14px;
  border-radius: 48px;
  border: 1px solid #e2e8f0;
  background: #f8fafc;
  font-family: inherit;
  font-size: 0.95rem;
  transition: 0.2s;
}

.search-group input:focus,
.search-group select:focus {
  outline: none;
  border-color: #e67e22;
  box-shadow: 0 0 0 3px rgba(230, 126, 34, 0.2);
}

.search-btn {
  background: #e67e22;
  border: none;
  padding: 12px 32px;
  border-radius: 48px;
  color: white;
  font-weight: 700;
  cursor: pointer;
  transition: 0.2s;
  font-size: 1rem;
  white-space: nowrap;
}

.search-btn:hover {
  background: #d35400;
  transform: scale(1.02);
}

/* Hero Stats */
.hero-stats {
  display: flex;
  gap: 32px;
  margin-top: 35px;
  flex-wrap: wrap;
}

.stat-item h3 {
  font-size: 1.8rem;
  font-weight: 800;
  color: #e67e22;
}

.stat-item p {
  color: #475569;
  font-size: 0.9rem;
}

/* ===== Categories ===== */
.categories-section {
  padding: 70px 0;
  background: #ffffff;
}

.categories-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 24px;
}

.category-card {
  background: #fef9f0;
  text-align: center;
  padding: 28px 16px;
  border-radius: 28px;
  transition: 0.25s;
  cursor: pointer;
  border: 1px solid #ffe2bf;
}

.category-card:hover {
  transform: translateY(-8px);
  box-shadow: 0 20px 25px -12px rgba(0, 0, 0, 0.1);
  background: white;
  border-color: #e67e22;
}

.cat-icon {
  font-size: 2.8rem;
  margin-bottom: 12px;
}

.category-card h4 {
  font-size: 1.2rem;
  font-weight: 600;
  margin-bottom: 4px;
}

.category-card p {
  font-size: 0.85rem;
  color: #5b6e8c;
}

/* ===== Popular Equipment ===== */
.popular-section {
  background: #f8fafc;
  padding: 70px 0;
}

.equipment-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 32px;
}

.equip-card {
  background: white;
  border-radius: 24px;
  overflow: hidden;
  transition: 0.3s ease;
  box-shadow: 0 6px 14px rgba(0, 0, 0, 0.03);
  border: 1px solid #edf2f7;
  cursor: pointer;
}

.equip-card:hover {
  transform: translateY(-6px);
  box-shadow: 0 24px 36px -12px rgba(0, 0, 0, 0.12);
  border-color: #ffd9b5;
}

.equip-img {
  width: 100%;
  height: 200px;
  object-fit: cover;
  display: block;
}

.equip-info {
  padding: 20px 20px 24px;
}

.equip-title {
  font-size: 1.3rem;
  font-weight: 700;
  margin-bottom: 6px;
}

.equip-desc {
  font-size: 0.85rem;
  color: #5b6e8c;
  margin-bottom: 10px;
}

.equip-price {
  font-weight: 800;
  font-size: 1.4rem;
  color: #e67e22;
  margin: 12px 0;
}

.equip-price span {
  font-size: 0.9rem;
  font-weight: 500;
  color: #475569;
}

.rent-btn {
  background: none;
  border: 2px solid #e67e22;
  color: #e67e22;
  padding: 10px 0;
  width: 100%;
  border-radius: 40px;
  font-weight: 700;
  cursor: pointer;
  transition: 0.2s;
  font-size: 1rem;
}

.rent-btn:hover {
  background: #e67e22;
  color: white;
}

.view-all-btn {
  display: inline-block;
  background: #e67e22;
  color: white;
  padding: 14px 40px;
  border-radius: 48px;
  font-weight: 700;
  font-size: 1rem;
  text-decoration: none;
  transition: 0.2s;
  margin-top: 16px;
}

.view-all-btn:hover {
  background: #d35400;
  transform: scale(1.02);
}

.loading-text {
  text-align: center;
  color: #5b6e8c;
  padding: 40px;
  font-size: 1.1rem;
}

/* ===== Steps ===== */
.steps-section {
  padding: 70px 0;
  background: white;
}

.steps-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 32px;
  text-align: center;
}

.step-item {
  background: #fffaf5;
  border-radius: 32px;
  padding: 32px 16px;
}

.step-number {
  width: 56px;
  height: 56px;
  background: #e67e22;
  color: white;
  font-size: 1.8rem;
  font-weight: 800;
  border-radius: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 20px;
}

.step-item h3 {
  font-size: 1.3rem;
  margin-bottom: 10px;
  color: #1e293b;
}

.step-item p {
  color: #475569;
  font-size: 0.95rem;
}

/* ===== Advantages ===== */
.advantages-section {
  background: #1e293b;
  color: white;
  padding: 70px 0;
}

.advantages-section .section-title {
  color: white;
}

.advantages-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 32px;
  text-align: center;
}

.adv-card {
  padding: 16px;
}

.adv-icon {
  font-size: 2.4rem;
  background: rgba(255, 255, 255, 0.1);
  width: 64px;
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 60px;
  margin: 0 auto 20px;
}

.adv-card h4 {
  font-size: 1.2rem;
  margin-bottom: 10px;
}

.adv-card p {
  color: #cbd5e1;
  font-size: 0.95rem;
}

/* ===== CTA ===== */
.cta-section {
  background: linear-gradient(110deg, #f39c12, #e67e22);
  padding: 56px 0;
  text-align: center;
}

.cta-section h2 {
  font-size: 2rem;
  font-weight: 700;
  color: white;
  margin-bottom: 16px;
}

.cta-section p {
  color: #fff5e6;
  max-width: 500px;
  margin: 0 auto 28px;
  font-size: 1.05rem;
}

.cta-btn {
  display: inline-block;
  background: white;
  color: #e67e22;
  border: none;
  padding: 14px 40px;
  border-radius: 60px;
  font-weight: 700;
  font-size: 1rem;
  cursor: pointer;
  transition: 0.2s;
  text-decoration: none;
}

.cta-btn:hover {
  transform: scale(1.02);
  box-shadow: 0 10px 20px rgba(0, 0, 0, 0.2);
}

/* ===== Footer ===== */
.home-footer {
  background: #0f172a;
  color: #e2e8f0;
  padding: 48px 0 28px;
}

.footer-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 40px;
  margin-bottom: 40px;
}

.footer-logo {
  font-size: 1.8rem;
  font-weight: 800;
  background: linear-gradient(135deg, #f39c12, #e67e22);
  background-clip: text;
  -webkit-background-clip: text;
  color: transparent;
  margin-bottom: 12px;
}

.footer-col p {
  margin: 8px 0;
  line-height: 1.6;
  font-size: 0.9rem;
}

.footer-col h4 {
  color: white;
  margin-bottom: 16px;
  font-size: 1.1rem;
}

.footer-col ul {
  list-style: none;
  padding: 0;
}

.footer-col ul li {
  margin-bottom: 10px;
}

.footer-col ul li a {
  color: #cbd5e1;
  text-decoration: none;
  transition: 0.2s;
  font-size: 0.9rem;
}

.footer-col ul li a:hover {
  color: #f39c12;
}

.copyright {
  border-top: 1px solid #334155;
  padding-top: 28px;
  text-align: center;
  font-size: 0.8rem;
  color: #94a3b8;
}

/* ===== Responsive ===== */
@media (max-width: 780px) {
  .hero-content h1 {
    font-size: 2.2rem;
  }

  .search-form {
    flex-direction: column;
  }

  .hero-grid {
    flex-direction: column;
  }

  .hero-stats {
    justify-content: center;
  }

  .section-title {
    font-size: 1.6rem;
  }

  .home-page {
    margin: -2rem -0.5rem 0;
    width: calc(100% + 1rem);
  }
}
</style>
