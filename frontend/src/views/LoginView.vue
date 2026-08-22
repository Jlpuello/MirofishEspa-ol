<template>
  <div class="login-container">
    <div class="login-background-overlay"></div>
    <div class="login-card">
      <div class="logo-wrapper">
        <div class="icon-circle">
          <svg xmlns="http://www.w3.org/2000/svg" class="hero-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/>
          </svg>
        </div>
        <h1 class="brand-title">MiroFish</h1>
        <p class="brand-subtitle">Simulador de Inteligencia de Enjambre y Predicción</p>
        <span class="institutional-badge">Unitecnar Academic Suite</span>
      </div>

      <div class="card-content">
        <div class="info-banner">
          <svg xmlns="http://www.w3.org/2000/svg" class="banner-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
          </svg>
          <span>Acceso exclusivo con correo institucional <strong>@unitecnar.edu.co</strong></span>
        </div>

        <div v-if="errorMessage" class="error-alert">
          <svg xmlns="http://www.w3.org/2000/svg" class="alert-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>
          </svg>
          <span>{{ errorMessage }}</span>
        </div>

        <button 
          @click="handleGoogleLogin" 
          class="google-btn" 
          :disabled="loading"
        >
          <svg class="google-icon" viewBox="0 0 24 24">
            <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
            <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
            <path fill="#FBBC05" d="M5.84 14.1c-.22-.66-.35-1.36-.35-2.1s.13-1.44.35-2.1V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.62z"/>
            <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"/>
          </svg>
          <span v-if="!loading">Iniciar sesión con Google Institucional</span>
          <span v-else class="spinner-text">
            <span class="dot-flashing"></span> Autenticando...
          </span>
        </button>
      </div>

      <div class="card-footer">
        <p>© 2026 Fundación Universitaria Tecnológico Comfenalco / Unitecnar</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { signInWithPopup, signOut } from 'firebase/auth'
import { auth, googleProvider, ALLOWED_DOMAIN } from '../firebase'

const router = useRouter()
const route = useRoute()

const loading = ref(false)
const errorMessage = ref('')

const handleGoogleLogin = async () => {
  loading.value = true
  errorMessage.value = ''

  try {
    const result = await signInWithPopup(auth, googleProvider)
    const user = result.user
    const email = user.email || ''

    // Validación estricta del dominio de la universidad (@unitecnar.edu.co)
    if (!email.toLowerCase().endsWith(ALLOWED_DOMAIN.toLowerCase())) {
      await signOut(auth)
      errorMessage.value = `Acceso denegado: El correo "${email}" no pertenece al dominio institucional ${ALLOWED_DOMAIN}.`
      loading.value = false
      return
    }

    // Redirigir al origen o al home
    const redirectPath = route.query.redirect || '/'
    router.push(redirectPath)
  } catch (error) {
    console.error('Error durante el inicio de sesión:', error)
    if (error.code !== 'auth/popup-closed-by-user') {
      errorMessage.value = error.message || 'Error de autenticación con Google.'
    }
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: radial-gradient(circle at 50% 30%, #1a233a 0%, #0b0f19 100%);
  position: relative;
  overflow: hidden;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  color: #f3f4f6;
}

.login-background-overlay {
  position: absolute;
  top: -20%;
  left: -20%;
  width: 140%;
  height: 140%;
  background: radial-gradient(circle at 30% 20%, rgba(99, 102, 241, 0.15) 0%, transparent 40%),
              radial-gradient(circle at 70% 80%, rgba(168, 85, 247, 0.12) 0%, transparent 40%);
  animation: pulseBg 12s ease-in-out infinite alternate;
}

@keyframes pulseBg {
  0% { transform: scale(1); }
  100% { transform: scale(1.08); }
}

.login-card {
  position: relative;
  z-index: 10;
  width: 100%;
  max-width: 440px;
  padding: 2.5rem 2rem;
  background: rgba(17, 24, 39, 0.75);
  backdrop-filter: blur(16px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 20px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.1);
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
}

.logo-wrapper {
  margin-bottom: 2rem;
}

.icon-circle {
  width: 64px;
  height: 64px;
  margin: 0 auto 1rem;
  background: linear-gradient(135deg, #6366f1 0%, #a855f7 100%);
  border-radius: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 10px 25px rgba(99, 102, 241, 0.4);
}

.hero-icon {
  width: 34px;
  height: 34px;
  color: #ffffff;
}

.brand-title {
  font-size: 2rem;
  font-weight: 800;
  letter-spacing: -0.025em;
  background: linear-gradient(to right, #ffffff, #c7d2fe);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  margin-bottom: 0.35rem;
}

.brand-subtitle {
  font-size: 0.9rem;
  color: #9ca3af;
  margin-bottom: 1rem;
}

.institutional-badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  background: rgba(99, 102, 241, 0.15);
  border: 1px solid rgba(99, 102, 241, 0.3);
  border-radius: 9999px;
  font-size: 0.75rem;
  font-weight: 600;
  color: #818cf8;
}

.card-content {
  width: 100%;
}

.info-banner {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.85rem 1rem;
  background: rgba(30, 41, 59, 0.6);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 12px;
  font-size: 0.825rem;
  color: #cbd5e1;
  text-align: left;
  margin-bottom: 1.5rem;
}

.banner-icon {
  width: 22px;
  height: 22px;
  color: #818cf8;
  flex-shrink: 0;
}

.error-alert {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.85rem 1rem;
  background: rgba(239, 68, 68, 0.15);
  border: 1px solid rgba(239, 68, 68, 0.3);
  border-radius: 12px;
  font-size: 0.825rem;
  color: #fca5a5;
  text-align: left;
  margin-bottom: 1.5rem;
}

.alert-icon {
  width: 22px;
  height: 22px;
  color: #ef4444;
  flex-shrink: 0;
}

.google-btn {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.85rem;
  padding: 0.9rem 1.25rem;
  background: #ffffff;
  color: #1f2937;
  font-weight: 600;
  font-size: 0.95rem;
  border: none;
  border-radius: 12px;
  cursor: pointer;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
  transition: all 0.2s ease-in-out;
}

.google-btn:hover:not(:disabled) {
  background: #f9fafb;
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.3);
}

.google-btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.google-icon {
  width: 20px;
  height: 20px;
}

.card-footer {
  margin-top: 2rem;
  font-size: 0.75rem;
  color: #6b7280;
}
</style>
