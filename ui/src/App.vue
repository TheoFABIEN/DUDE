<script setup>
import { ref } from 'vue'
import { uploadZip } from './services/api'
import HeaderBar from '@/components/HeaderBar.vue'
import UploadZone from '@/components/UploadZone.vue'
import ResultsPanel from '@/components/ResultsPanel.vue'
import DownloadModal from '@/components/DownloadModal.vue'
import SettingsModal from '@/components/SettingsModal.vue'
import ClassifOptions from './components/ClassifOptions.vue'
import SpecialistModal from './components/SpecialistModal.vue'

const results = ref(null)
const isDownloadModalOpen = ref(false)
const isSettingsModalOpen = ref(false)
const isSpecialistModalOpen = ref(false)

async function handleUpload(file) {
  results.value = { status: 'uploading' }
  const response = await uploadZip(file)
  results.value = response
}

function openDownloadModal() {isDownloadModalOpen.value = true}
function closeDownloadModal() {isDownloadModalOpen.value = false}

function openSettingsModal() {isSettingsModalOpen.value = true}
function closeSettingsModal() {isSettingsModalOpen.value = false}

function openSpecialistModal() {isSpecialistModalOpen.value = true}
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
        <ClassifOptions @openSpecialistModal="openSpecialistModal"/>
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
      @close="closeSpecialistModal">
    </SpecialistModal>
  </div>
</template>


<style scoped>
.app-container {
  max-width: 1300px;
  margin: auto;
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
