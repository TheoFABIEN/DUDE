<script setup>
import { ref, computed } from 'vue'
import { uploadZip, getSpecialists, loadSpecialist, getRequestState } from './services/api'
import HeaderBar from '@/components/HeaderBar.vue'
import UploadZone from '@/components/UploadZone.vue'
import ResultsPanel from '@/components/ResultsPanel.vue'
import DownloadModal from '@/components/DownloadModal.vue'
import SettingsModal from '@/components/SettingsModal.vue'
import ClassifOptions from './components/ClassifOptions.vue'
import SpecialistModal from './components/SpecialistModal.vue'

const isSpecialistLoading = ref(false)
const specialists = ref([])
const specialistId = ref(null)
const results = ref(null)
const isDownloadModalOpen = ref(false)
const isSettingsModalOpen = ref(false)
const isSpecialistModalOpen = ref(false)
const selectedSpecialist = computed(
  () => specialists.value.find(s => s.id === specialistId.value) ?? null
)

function makeRequestId() {
  return Math.random().toString(36).slice(2) + Date.now().toString(36)
}

async function handleUpload(file) {
  const requestId = makeRequestId()
  let finished = false
  results.value = { status: 'uploading' }
  const poll = setInterval(async () => {
    try {
      const state = await getRequestState(requestId)
      if (finished) return
      results.value = { status: state === 'queued' ? 'waiting' : 'uploading' }
    } catch {
      // ignore polling errors, the upload itself reports its own
    }
  }, 1500)
  try {
    results.value = await uploadZip(file, specialistId.value, requestId)
  } finally {
    finished = true
    clearInterval(poll)
  }
}

async function selectSpecialist(id) {
  specialistId.value = id
  closeSpecialistModal()
  isSpecialistLoading.value = true
  try {
    await loadSpecialist(id)
  } catch (error) {
    console.error('Could not load specialist', error)
    specialistId.value = null
  } finally {
    isSpecialistLoading.value = false
  }
}

async function loadSpecialists() {
  try {
    specialists.value = await getSpecialists()
  } catch (error) {
    console.error('Could not load specialists', error)
    specialists.value = []
  }
}

async function resetSpecialist() {
  specialistId.value = null
  isSpecialistLoading.value = false
}

function openDownloadModal() {isDownloadModalOpen.value = true}
function closeDownloadModal() {isDownloadModalOpen.value = false}

function openSettingsModal() {isSettingsModalOpen.value = true}
function closeSettingsModal() {isSettingsModalOpen.value = false}

function openSpecialistModal() {
  loadSpecialists()
  isSpecialistModalOpen.value = true
}
function closeSpecialistModal() {isSpecialistModalOpen.value = false}
</script>


<template>
  <div class="app-container">
    <HeaderBar :results="results" @openDownloadModal="openDownloadModal"/>
    <div id="upload-options-container">
      <div class="upload-options-child">
        <UploadZone @files-uploaded="handleUpload"/>
      </div>
      <div class="upload-options-child" id="textbox-for-classif-options">
        <ClassifOptions 
          @openSpecialistModal="openSpecialistModal"
          @reset="resetSpecialist"
          :specialist="selectedSpecialist"
          :is-loading="isSpecialistLoading"
        />
      </div>
    </div>
    <ResultsPanel :results="results" @openSettingsModal="openSettingsModal"/>
    <DownloadModal 
      v-if="isDownloadModalOpen" 
      :results="results"
      @close="closeDownloadModal">
    </DownloadModal>
    <SettingsModal
      v-if="isSettingsModalOpen"
      @close="closeSettingsModal">
    </SettingsModal>
    <SpecialistModal
      v-if="isSpecialistModalOpen"
      :specialists="specialists"
      @select="selectSpecialist"
      @close="closeSpecialistModal">
    </SpecialistModal>
  </div>
</template>


<style scoped>
.app-container {
  max-width: 1300px;
  margin: auto;
  padding-left: 20px;
  padding-right: 20px;
}
#upload-options-container {
  padding: 20px;
  display: flex;
  gap: 30px;
  padding-bottom: 30px;
}
.upload-options-child {
  flex: 1;
  width: 50%;
}

#textbox-for-classif-options {
  border-radius: 12px;
  padding: 0px;
}

@media (max-width: 768px) {
  #upload-options-container {
    flex-direction: column;
    align-items: center;
  }
  .upload-options-child {
    width: 80%; 
  }
  .upload-options-child:first-child { order: 2; }
  .upload-options-child:last-child { order: 1; }
}
</style>
