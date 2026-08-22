<template>
  <div v-if="visible" class="modal-backdrop" @click.self="close">
    <div class="modal-card">
      <div class="modal-header">
        <div class="header-title">
          <svg xmlns="http://www.w3.org/2000/svg" class="header-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/>
          </svg>
          <h3>Configuración de API Keys</h3>
        </div>
        <button class="close-btn" @click="close">&times;</button>
      </div>

      <div class="modal-body">
        <p class="section-desc">
          Ingresa tus claves personales de API. Se guardarán en Firestore bajo tu perfil de estudiante.
        </p>

        <div v-if="statusMessage" :class="['status-alert', statusType]">
          {{ statusMessage }}
        </div>

        <form @submit.prevent="saveSettings">
          <div class="form-group">
            <label>LLM API Key (OpenAI / Qwen / Kimi)</label>
            <div class="input-wrapper">
              <input 
                v-model="apikeys.llm_api_key" 
                type="password" 
                placeholder="sk-..." 
                class="form-input"
              />
              <button 
                v-if="apikeys.llm_api_key" 
                type="button" 
                class="clear-field-btn"
                @click="apikeys.llm_api_key = ''"
                title="Limpiar campo"
              >
                &times;
              </button>
            </div>
          </div>

          <div class="form-group">
            <label>LLM Base URL</label>
            <div class="input-wrapper">
              <input 
                v-model="apikeys.llm_base_url" 
                type="text" 
                placeholder="https://api.openai.com/v1" 
                class="form-input"
              />
              <button 
                v-if="apikeys.llm_base_url" 
                type="button" 
                class="clear-field-btn"
                @click="apikeys.llm_base_url = ''"
                title="Limpiar campo"
              >
                &times;
              </button>
            </div>
          </div>

          <div class="form-group">
            <label>LLM Model Name</label>
            <div class="input-wrapper">
              <input 
                v-model="apikeys.llm_model_name" 
                type="text" 
                placeholder="gpt-4o-mini" 
                class="form-input"
              />
              <button 
                v-if="apikeys.llm_model_name" 
                type="button" 
                class="clear-field-btn"
                @click="apikeys.llm_model_name = ''"
                title="Limpiar campo"
              >
                &times;
              </button>
            </div>
          </div>

          <div class="form-group">
            <label>Zep API Key (GraphRAG)</label>
            <div class="input-wrapper">
              <input 
                v-model="apikeys.zep_api_key" 
                type="password" 
                placeholder="z_..." 
                class="form-input"
              />
              <button 
                v-if="apikeys.zep_api_key" 
                type="button" 
                class="clear-field-btn"
                @click="apikeys.zep_api_key = ''"
                title="Limpiar campo"
              >
                &times;
              </button>
            </div>
          </div>

          <div class="modal-actions">
            <button type="button" class="btn-cancel" @click="close">Cancelar</button>
            <button type="button" class="btn-test" @click="testConnection" :disabled="testing || saving">
              <span v-if="!testing">⚡ Probar Conexión</span>
              <span v-else>Probando...</span>
            </button>
            <button type="submit" class="btn-save" :disabled="saving || testing">
              <span v-if="!saving">Guardar Configuración</span>
              <span v-else>Guardando...</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { auth, db } from '../firebase'
import { doc, getDoc, setDoc } from 'firebase/firestore'
import service from '../api'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['close'])

const saving = ref(false)
const testing = ref(false)
const statusMessage = ref('')
const statusType = ref('success')

const apikeys = ref({
  llm_api_key: '',
  llm_base_url: 'https://api.openai.com/v1',
  llm_model_name: 'gpt-4o-mini',
  zep_api_key: ''
})

const testConnection = async () => {
  testing.value = true
  statusMessage.value = ''

  try {
    const res = await service.post('/api/auth/validate-keys', apikeys.value)
    statusType.value = 'success'
    statusMessage.value = res.message || '✓ Conexión exitosa con el modelo LLM y servicios.'
  } catch (error) {
    statusType.value = 'error'
    const errMsg = error.response?.data?.error || error.message || 'Error al conectar con la API del LLM.'
    statusMessage.value = '✖ ' + errMsg
  } finally {
    testing.value = false
  }
}

const loadUserApiKeys = async () => {
  const user = auth.currentUser
  if (!user) return

  try {
    const docRef = doc(db, 'users', user.uid, 'settings', 'apikeys')
    const docSnap = await getDoc(docRef)
    if (docSnap.exists()) {
      const data = docSnap.data()
      apikeys.value = {
        llm_api_key: data.llm_api_key || '',
        llm_base_url: data.llm_base_url || 'https://api.openai.com/v1',
        llm_model_name: data.llm_model_name || 'gpt-4o-mini',
        zep_api_key: data.zep_api_key || ''
      }
    }
  } catch (error) {
    console.error('Error al cargar API keys desde Firestore:', error)
  }
}

watch(() => props.visible, (newVal) => {
  if (newVal) {
    statusMessage.value = ''
    loadUserApiKeys()
  }
})

const saveSettings = async () => {
  const user = auth.currentUser
  if (!user) return

  saving.value = true
  statusMessage.value = ''

  try {
    const docRef = doc(db, 'users', user.uid, 'settings', 'apikeys')
    await setDoc(docRef, {
      ...apikeys.value,
      updated_at: new Date().toISOString()
    }, { merge: true })

    statusType.value = 'success'
    statusMessage.value = 'Claves de API guardadas exitosamente en Firestore.'
    setTimeout(() => {
      close()
    }, 1200)
  } catch (error) {
    console.error('Error al guardar API keys:', error)
    statusType.value = 'error'
    statusMessage.value = 'Error al guardar en Firestore: ' + error.message
  } finally {
    saving.value = false
  }
}

const close = () => {
  emit('close')
}
</script>

<style scoped>
.modal-backdrop {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(6px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-card {
  width: 90%;
  max-width: 500px;
  background: #111827;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 16px;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
  color: #f3f4f6;
  overflow: hidden;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1.25rem 1.5rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(31, 41, 55, 0.4);
}

.header-title {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.header-icon {
  width: 22px;
  height: 22px;
  color: #818cf8;
}

.header-title h3 {
  margin: 0;
  font-size: 1.1rem;
  font-weight: 700;
}

.close-btn {
  background: none;
  border: none;
  color: #9ca3af;
  font-size: 1.5rem;
  cursor: pointer;
}

.modal-body {
  padding: 1.5rem;
}

.section-desc {
  font-size: 0.85rem;
  color: #9ca3af;
  margin-bottom: 1.25rem;
}

.status-alert {
  padding: 0.75rem 1rem;
  border-radius: 8px;
  font-size: 0.85rem;
  margin-bottom: 1rem;
}

.status-alert.success {
  background: rgba(16, 185, 129, 0.15);
  border: 1px solid rgba(16, 185, 129, 0.3);
  color: #34d399;
}

.status-alert.error {
  background: rgba(239, 68, 68, 0.15);
  border: 1px solid rgba(239, 68, 68, 0.3);
  color: #fca5a5;
}

.form-group {
  margin-bottom: 1.1rem;
}

.form-group label {
  display: block;
  font-size: 0.825rem;
  font-weight: 600;
  color: #d1d5db;
  margin-bottom: 0.35rem;
}

.input-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}

.form-input {
  width: 100%;
  padding: 0.65rem 2.2rem 0.65rem 0.85rem;
  background: #1f2937;
  border: 1px solid #374151;
  border-radius: 8px;
  color: #ffffff;
  font-size: 0.9rem;
  box-sizing: border-box;
}

.form-input:focus {
  outline: none;
  border-color: #6366f1;
}

.clear-field-btn {
  position: absolute;
  right: 0.65rem;
  background: rgba(255, 255, 255, 0.1);
  border: none;
  border-radius: 50%;
  color: #9ca3af;
  width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.1rem;
  cursor: pointer;
  line-height: 1;
  transition: all 0.2s;
}

.clear-field-btn:hover {
  background: rgba(239, 68, 68, 0.3);
  color: #fca5a5;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
  margin-top: 1.5rem;
}

.btn-cancel {
  padding: 0.6rem 1.1rem;
  background: transparent;
  border: 1px solid #374151;
  border-radius: 8px;
  color: #d1d5db;
  cursor: pointer;
}

.btn-test {
  padding: 0.6rem 1.1rem;
  background: rgba(99, 102, 241, 0.15);
  border: 1px solid rgba(99, 102, 241, 0.4);
  border-radius: 8px;
  color: #818cf8;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-test:hover:not(:disabled) {
  background: rgba(99, 102, 241, 0.25);
  color: #a5b4fc;
}

.btn-test:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-save {
  padding: 0.6rem 1.25rem;
  background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
  border: none;
  border-radius: 8px;
  color: #ffffff;
  font-weight: 600;
  cursor: pointer;
}

.btn-save:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
</style>
