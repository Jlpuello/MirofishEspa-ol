import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import Process from '../views/MainView.vue'
import SimulationView from '../views/SimulationView.vue'
import SimulationRunView from '../views/SimulationRunView.vue'
import ReportView from '../views/ReportView.vue'
import InteractionView from '../views/InteractionView.vue'

import LoginView from '../views/LoginView.vue'
import { auth, ALLOWED_DOMAIN } from '../firebase'
import { onAuthStateChanged } from 'firebase/auth'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: LoginView,
    meta: { public: true }
  },
  {
    path: '/',
    name: 'Home',
    component: Home
  },
  {
    path: '/process/:projectId',
    name: 'Process',
    component: Process,
    props: true
  },
  {
    path: '/simulation/:simulationId',
    name: 'Simulation',
    component: SimulationView,
    props: true
  },
  {
    path: '/simulation/:simulationId/start',
    name: 'SimulationRun',
    component: SimulationRunView,
    props: true
  },
  {
    path: '/report/:reportId',
    name: 'Report',
    component: ReportView,
    props: true
  },
  {
    path: '/interaction/:reportId',
    name: 'Interaction',
    component: InteractionView,
    props: true
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// Función helper para obtener el usuario autenticado
const getCurrentUser = () => {
  return new Promise((resolve) => {
    const unsubscribe = onAuthStateChanged(auth, (user) => {
      unsubscribe()
      resolve(user)
    })
  })
}

// Guardia de Navegación Global
router.beforeEach(async (to, from, next) => {
  const isPublicRoute = to.meta.public
  const currentUser = await getCurrentUser()

  if (!currentUser && !isPublicRoute) {
    // Redirigir a login si no hay usuario autenticado
    return next({ path: '/login', query: { redirect: to.fullPath } })
  }

  if (currentUser) {
    const email = currentUser.email || ''
    // Validar dominio institucional
    if (!email.toLowerCase().endsWith(ALLOWED_DOMAIN.toLowerCase())) {
      auth.signOut()
      if (to.path !== '/login') {
        return next('/login')
      }
    } else if (to.path === '/login') {
      return next('/')
    }
  }

  next()
})

export default router

