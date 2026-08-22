<template>
  <div class="app-layout">
    <!-- Navbar de Usuario Autenticado -->
    <header v-if="currentUser && route.path !== '/login'" class="user-navbar">
      <div class="nav-left">
        <router-link to="/" class="brand-link">
          <svg class="brand-icon" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/>
          </svg>
          <span class="brand-name">MiroFish</span>
        </router-link>
        <span class="unitecnar-pill">Unitecnar</span>
      </div>

      <div class="nav-right">
        <div class="user-profile">
          <img v-if="currentUser.photoURL" :src="currentUser.photoURL" class="user-avatar" alt="Avatar" />
          <div v-else class="user-avatar-placeholder">{{ userInitial }}</div>
          <div class="user-details">
            <span class="user-name">{{ currentUser.displayName || 'Estudiante' }}</span>
            <span class="user-email">{{ currentUser.email }}</span>
          </div>
        </div>

        <button @click="showSettingsModal = true" class="btn-nav btn-keys">
          <svg class="btn-icon" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/>
          </svg>
          API Keys
        </button>

        <button @click="resetCurrentProcess" class="btn-nav btn-reset" title="Detener y restablecer el proceso actual en caso de error o bloqueo">
          <svg class="btn-icon" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/>
            <path d="M3 3v5h5"/>
          </svg>
          Restablecer Proceso
        </button>

        <button @click="handleLogout" class="btn-nav btn-logout">
          <svg class="btn-icon" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>
          </svg>
          Salir
        </button>
      </div>
    </header>

    <!-- Barra de Navegación del Flujo de 5 Pasos -->
    <WorkflowStepsBar v-if="currentUser && route.path !== '/login'" />

    <main class="app-main">
      <router-view />
    </main>

    <!-- Modal de Configuración de API Keys -->
    <UserSettingsModal :visible="showSettingsModal" @close="showSettingsModal = false" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { auth } from './firebase'
import { onAuthStateChanged, signOut } from 'firebase/auth'
import UserSettingsModal from './components/UserSettingsModal.vue'
import WorkflowStepsBar from './components/WorkflowStepsBar.vue'

const route = useRoute()
const router = useRouter()

const currentUser = ref(null)
const showSettingsModal = ref(false)

onMounted(() => {
  onAuthStateChanged(auth, (user) => {
    currentUser.value = user
  })
})

const userInitial = computed(() => {
  if (!currentUser.value || !currentUser.value.email) return 'U'
  return currentUser.value.email.charAt(0).toUpperCase()
})

const handleLogout = async () => {
  await signOut(auth)
  router.push('/login')
}

const resetCurrentProcess = () => {
  if (confirm('¿Deseas restablecer el proceso actual y limpiar cualquier estado de error o bloqueo en pantalla?')) {
    localStorage.removeItem('current_project_id')
    localStorage.removeItem('current_simulation_id')
    localStorage.removeItem('mirofish_pending_upload')
    sessionStorage.clear()
    
    if (route.path !== '/') {
      router.push('/').then(() => {
        window.location.reload()
      })
    } else {
      window.location.reload()
    }
  }
}
</script>

<style>
/* Estilos globales */
.app-layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.user-navbar {
  height: 60px;
  background: #0f172a;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 1.5rem;
  z-index: 100;
}

.nav-left {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.brand-link {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  text-decoration: none;
  color: #ffffff;
  font-size: 1.15rem;
  font-weight: 800;
}

.brand-icon {
  width: 24px;
  height: 24px;
  color: #818cf8;
}

.unitecnar-pill {
  background: rgba(99, 102, 241, 0.2);
  border: 1px solid rgba(99, 102, 241, 0.4);
  color: #a5b4fc;
  font-size: 0.725rem;
  font-weight: 700;
  padding: 0.15rem 0.5rem;
  border-radius: 9999px;
}

.nav-right {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.user-profile {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.user-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  object-fit: cover;
  border: 1px solid rgba(255, 255, 255, 0.2);
}

.user-avatar-placeholder {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: linear-gradient(135deg, #6366f1, #a855f7);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 0.85rem;
}

.user-details {
  display: flex;
  flex-direction: column;
}

.user-name {
  font-size: 0.825rem;
  font-weight: 600;
  color: #f8fafc;
  line-height: 1.1;
}

.user-email {
  font-size: 0.725rem;
  color: #94a3b8;
}

.btn-nav {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.45rem 0.85rem;
  border-radius: 8px;
  font-size: 0.825rem;
  font-weight: 600;
  cursor: pointer;
  border: none;
  transition: all 0.2s;
}

.btn-icon {
  width: 16px;
  height: 16px;
}

.btn-keys {
  background: rgba(99, 102, 241, 0.15);
  border: 1px solid rgba(99, 102, 241, 0.3);
  color: #c7d2fe;
}

.btn-keys:hover {
  background: rgba(99, 102, 241, 0.3);
}

.btn-reset {
  background: rgba(245, 158, 11, 0.15);
  border: 1px solid rgba(245, 158, 11, 0.3);
  color: #fcd34d;
}

.btn-reset:hover {
  background: rgba(245, 158, 11, 0.3);
}

.btn-logout {
  background: rgba(239, 68, 68, 0.15);
  border: 1px solid rgba(239, 68, 68, 0.3);
  color: #fca5a5;
}

.btn-logout:hover {
  background: rgba(239, 68, 68, 0.3);
}

.app-main {
  flex: 1;
}
</style>

<style>
/* 全局样式重置 */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

#app {
  font-family: 'JetBrains Mono', 'Space Grotesk', 'Noto Sans SC', monospace;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  color: #000000;
  background-color: #ffffff;
}

/* 滚动条样式 */
::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

::-webkit-scrollbar-track {
  background: #f1f1f1;
}

::-webkit-scrollbar-thumb {
  background: #000000;
}

::-webkit-scrollbar-thumb:hover {
  background: #333333;
}

/* 全局按钮样式 */
button {
  font-family: inherit;
}
</style>
