import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'Home', component: () => import('@/views/Home.vue') },
  { path: '/login', name: 'Login', component: () => import('@/views/Login.vue') },
  { path: '/register', name: 'Register', component: () => import('@/views/Register.vue') },
  // Legacy equipment routes
  { path: '/equipment', name: 'Equipment', component: () => import('@/views/Equipment.vue') },
  { path: '/equipment/:id', name: 'EquipmentDetail', component: () => import('@/views/EquipmentDetail.vue') },
  // Showcase (Витрина) routes
  { path: '/showcase', name: 'ShowcaseCatalog', component: () => import('@/views/ShowcaseCatalog.vue') },
  { path: '/showcase/compare', name: 'ShowcaseCompare', component: () => import('@/views/ShowcaseCompare.vue') },
  { path: '/showcase/add', name: 'ShowcaseAdd', component: () => import('@/views/ShowcaseWizard.vue'), meta: { auth: true } },
  { path: '/showcase/edit/:id', name: 'ShowcaseEdit', component: () => import('@/views/ShowcaseWizard.vue'), meta: { auth: true } },
  { path: '/showcase/:id/photos', name: 'PhotoManager', component: () => import('@/views/PhotoManager.vue'), meta: { auth: true } },
  { path: '/showcase/:id', name: 'ShowcaseDetail', component: () => import('@/views/ShowcaseDetail.vue') },
  // Other routes
  { path: '/dashboard', name: 'Dashboard', component: () => import('@/views/Dashboard.vue') },
  { path: '/orders', name: 'Orders', component: () => import('@/views/Orders.vue'), meta: { auth: true } },
  { path: '/profile', name: 'Profile', component: () => import('@/views/Profile.vue'), meta: { auth: true } },
  { path: '/chat', name: 'Chat', component: () => import('@/views/Chat.vue'), meta: { auth: true } },
  { path: '/my-equipment', name: 'MyEquipment', component: () => import('@/views/MyEquipment.vue'), meta: { auth: true } },
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  if (to.meta.auth && !localStorage.getItem('token')) {
    next('/login')
  } else {
    next()
  }
})

export default router
