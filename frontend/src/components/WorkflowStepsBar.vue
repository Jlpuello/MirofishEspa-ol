<template>
  <div v-if="shouldShow" class="workflow-steps-bar">
    <div class="steps-container">
      <!-- Paso 1: Grafo -->
      <button 
        class="step-btn" 
        :class="{ active: currentStep === 1, disabled: !projectId }"
        @click="navigateToStep(1)"
        :title="projectId ? 'Ver Paso 1: Construcción del Grafo RAG' : 'Crea un proyecto para habilitar'"
      >
        <span class="step-num">1</span>
        <span class="step-label">📊 Grafo</span>
        <span class="step-badge" :class="step1BadgeClass">{{ step1BadgeText }}</span>
      </button>

      <div class="step-arrow">›</div>

      <!-- Paso 2: Entorno -->
      <button 
        class="step-btn" 
        :class="{ active: currentStep === 2, disabled: !projectId }"
        @click="navigateToStep(2)"
        :title="projectId ? 'Ver Paso 2: Configuración del Entorno' : 'Requiere proyecto activo'"
      >
        <span class="step-num">2</span>
        <span class="step-label">⚙️ Entorno</span>
        <span class="step-badge" :class="step2BadgeClass">{{ step2BadgeText }}</span>
      </button>

      <div class="step-arrow">›</div>

      <!-- Paso 3: Simulación -->
      <button 
        class="step-btn" 
        :class="{ active: currentStep === 3, disabled: !simulationId }"
        @click="navigateToStep(3)"
        :title="simulationId ? 'Ver Paso 3: Ejecución de la Simulación OASIS' : 'Inicia una simulación para habilitar'"
      >
        <span class="step-num">3</span>
        <span class="step-label">🔮 Simulación</span>
        <span class="step-badge" :class="step3BadgeClass">{{ step3BadgeText }}</span>
      </button>

      <div class="step-arrow">›</div>

      <!-- Paso 4: Reporte -->
      <button 
        class="step-btn" 
        :class="{ active: currentStep === 4, disabled: !reportId && !simulationId }"
        @click="navigateToStep(4)"
        :title="reportId || simulationId ? 'Ver Paso 4: Informe de Predicción' : 'Requiere simulación'"
      >
        <span class="step-num">4</span>
        <span class="step-label">📄 Reporte</span>
        <span class="step-badge" :class="step4BadgeClass">{{ step4BadgeText }}</span>
      </button>

      <div class="step-arrow">›</div>

      <!-- Paso 5: Interacción -->
      <button 
        class="step-btn" 
        :class="{ active: currentStep === 5, disabled: !reportId }"
        @click="navigateToStep(5)"
        :title="reportId ? 'Ver Paso 5: Interacción y Preguntas al Informe' : 'Genera un informe para habilitar'"
      >
        <span class="step-num">5</span>
        <span class="step-label">💬 Interacción</span>
        <span class="step-badge" :class="step5BadgeClass">{{ step5BadgeText }}</span>
      </button>
    </div>

    <!-- Botón de Reanudación Directa si hay un paso en pausa -->
    <button v-if="resumableStep" class="btn-resume-action" @click="resumeStep(resumableStep)">
      <span class="pulse-dot"></span>
      <svg class="resume-icon" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
        <polygon points="5 3 19 12 5 21 5 3"></polygon>
      </svg>
      Reanudar Paso {{ resumableStep }}: {{ resumableLabel }}
    </button>
  </div>
</template>

<script setup>
import { computed, ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { generateReport } from '../api/report'

const route = useRoute()
const router = useRouter()

const projectId = ref('')
const simulationId = ref('')
const reportId = ref('')
const isResuming = ref(false)

const shouldShow = computed(() => {
  return route.path !== '/login'
})

const updateStoredIds = () => {
  projectId.value = route.params.projectId || localStorage.getItem('current_project_id') || ''
  simulationId.value = route.params.simulationId || localStorage.getItem('current_simulation_id') || ''
  reportId.value = route.params.reportId || localStorage.getItem('current_report_id') || ''
}

onMounted(() => {
  updateStoredIds()
})

watch(() => route.fullPath, () => {
  updateStoredIds()
})

const currentStep = computed(() => {
  const path = route.path
  if (path.includes('/interaction')) return 5
  if (path.includes('/report')) return 4
  if (path.includes('/simulation')) return 3
  if (path.includes('/process')) {
    // Si estamos en proceso, verificar si es paso 1 o 2 por parámetro/estado
    return 1
  }
  return 1
})

const step1BadgeClass = computed(() => projectId.value ? 'badge-ok' : 'badge-idle')
const step1BadgeText = computed(() => projectId.value ? '✓' : '1')

const step2BadgeClass = computed(() => projectId.value ? 'badge-ok' : 'badge-idle')
const step2BadgeText = computed(() => projectId.value ? '✓' : '2')

const step3BadgeClass = computed(() => simulationId.value ? 'badge-ok' : 'badge-idle')
const step3BadgeText = computed(() => simulationId.value ? '✓' : '3')

const step4BadgeClass = computed(() => reportId.value ? 'badge-ok' : 'badge-idle')
const step4BadgeText = computed(() => reportId.value ? '✓' : '4')

const step5BadgeClass = computed(() => reportId.value ? 'badge-ok' : 'badge-idle')
const step5BadgeText = computed(() => reportId.value ? '✓' : '5')

// Identificar si hay un paso que necesita reanudación
const resumableStep = computed(() => {
  if (reportId.value || simulationId.value) {
    return 4 // Paso 4: Generación de informe
  }
  return null
})

const resumableLabel = computed(() => {
  if (resumableStep.value === 4) return 'Informe RAG'
  return ''
})

const navigateToStep = (step) => {
  if (step === 1 && projectId.value) {
    router.push(`/process/${projectId.value}`)
  } else if (step === 2 && projectId.value) {
    router.push(`/process/${projectId.value}`)
  } else if (step === 3 && simulationId.value) {
    router.push(`/simulation/${simulationId.value}/start`)
  } else if (step === 4 && reportId.value) {
    router.push(`/report/${reportId.value}`)
  } else if (step === 4 && simulationId.value) {
    router.push(`/simulation/${simulationId.value}`)
  } else if (step === 5 && reportId.value) {
    router.push(`/interaction/${reportId.value}`)
  }
}

const resumeStep = async (step) => {
  if (isResuming.value) return
  isResuming.value = true

  try {
    if (step === 4 && simulationId.value) {
      // Reanudar la generación del informe conservando Checkpoints
      await generateReport({ simulation_id: simulationId.value })
      if (reportId.value) {
        router.push(`/report/${reportId.value}`)
      } else {
        router.push(`/simulation/${simulationId.value}`)
      }
    }
  } catch (err) {
    console.error('Error al reanudar paso:', err)
  } finally {
    isResuming.value = false
  }
}
</script>

<style scoped>
.workflow-steps-bar {
  background: #0f172a;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  padding: 0.4rem 1.5rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.steps-container {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.step-btn {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.35rem 0.75rem;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 6px;
  color: #94a3b8;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.step-btn:hover:not(.disabled) {
  background: rgba(99, 102, 241, 0.15);
  border-color: rgba(99, 102, 241, 0.4);
  color: #ffffff;
}

.step-btn.active {
  background: rgba(99, 102, 241, 0.25);
  border-color: #6366f1;
  color: #ffffff;
  box-shadow: 0 0 10px rgba(99, 102, 241, 0.3);
}

.step-btn.disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.step-num {
  font-size: 0.75rem;
  font-weight: 800;
  color: #818cf8;
}

.step-badge {
  font-size: 0.7rem;
  padding: 0.1rem 0.35rem;
  border-radius: 999px;
  font-weight: 700;
}

.badge-ok {
  background: rgba(16, 185, 129, 0.2);
  color: #34d399;
  border: 1px solid rgba(16, 185, 129, 0.4);
}

.badge-idle {
  background: rgba(255, 255, 255, 0.1);
  color: #64748b;
}

.step-arrow {
  color: rgba(255, 255, 255, 0.2);
  font-size: 1rem;
  font-weight: 700;
}

.btn-resume-action {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.4rem 0.9rem;
  background: linear-gradient(135deg, #f59e0b, #d97706);
  border: none;
  border-radius: 6px;
  color: #ffffff;
  font-size: 0.8rem;
  font-weight: 700;
  cursor: pointer;
  box-shadow: 0 2px 8px rgba(245, 158, 11, 0.3);
  transition: all 0.2s ease;
}

.btn-resume-action:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(245, 158, 11, 0.4);
}

.pulse-dot {
  width: 8px;
  height: 8px;
  background: #ffffff;
  border-radius: 50%;
  animation: pulse 1.5s infinite;
}

.resume-icon {
  width: 14px;
  height: 14px;
}

@keyframes pulse {
  0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(255, 255, 255, 0.7); }
  70% { transform: scale(1); box-shadow: 0 0 0 6px rgba(255, 255, 255, 0); }
  100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(255, 255, 255, 0); }
}
</style>
