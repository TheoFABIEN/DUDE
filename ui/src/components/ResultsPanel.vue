<script setup>
import { ref, watch, onMounted, onUnmounted } from 'vue'
import ImageViewer from './ImageViewer.vue'
import DeleteModal from './deleteModal.vue'

const emits = defineEmits([
  'openSettingsModal'
])

const props = defineProps({
  results: Object
})

const currentIndex = ref(0)

watch(() => props.results, () => {
  currentIndex.value = 0
})

function showSettingsModal() {
  emits('openSettingsModal')
}

const showDeleteModal = ref(false)
const deleteTarget = ref(null)

function requestDelete(imgIndex, objIndex) {
  deleteTarget.value = { imgIndex, objIndex }
  showDeleteModal.value = true
}
function cancelDelete() {
  showDeleteModal.value = false
  deleteTarget.value = null
}
function confirmDelete() {
  const { imgIndex, objIndex } = deleteTarget.value
  props.results.pred_output[imgIndex].objects.splice(objIndex, 1)
  showDeleteModal.value = false
  deleteTarget.value = null
}

const direction = ref('next')

function prev() {
  if (currentIndex.value > 0) {
    direction.value = 'prev'
    currentIndex.value--
  }
}
function next() {
  if (currentIndex.value < props.results.pred_output.length - 1) {
    direction.value = 'next'
    currentIndex.value++
  }
}

function handleKey(e) {
  if (!props.results || props.results.status !== 'done') return

  if (e.key === 'ArrowRight') {
    next()
  }
  if (e.key === 'ArrowLeft') {
    prev()
  }
}
onMounted(() => {
  window.addEventListener('keydown', handleKey)
})
onUnmounted(() => {
  window.removeEventListener('keydown', handleKey)
})

</script>


<template>
  <div class="results-panel">
    <div class="header">
      <div class="header-left">
        <h2>Results</h2>
        <button id="settings-button" 
          @click="showSettingsModal">
          Settings
        </button>
      </div>

      <div v-if="results?.status === 'done'" class="nav-buttons">
        <button @click="prev">&lt;</button>
        <span>{{ currentIndex + 1 }} / {{ results.pred_output.length }}</span>
        <button @click="next">&gt;</button>
      </div>
    </div>

    <div v-if="!results">
      Nothing here yet...
    </div>

    <div class="loader" v-else-if="results?.status === 'uploading'">
    </div>
    <div class="loader loader-waiting" v-else-if="results?.status === 'waiting'">
    </div>

    <div v-else-if="results?.status === 'done'">
      <ImageViewer 
        :image="results.pred_output[currentIndex]" 
        :img-index="currentIndex"
        :direction="direction"
        @request-delete="requestDelete"
      />
    </div>

    <DeleteModal 
      v-if="showDeleteModal"
      @confirm="confirmDelete"
      @cancel="cancelDelete"
    />

    <div v-else-if="results?.status === 'novalidinput'">
      No valid images found.
    </div>
    <div v-else-if="results?.status === 'notzipformat'">
      Dropped file is in the wrong format. Please upload a .zip file. 
    </div>
  </div>
</template>

<style>
.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.header-left {
  display: flex;
  align-items: center;
  gap: 30px;
}
.nav-buttons {
  display: flex;
  gap: 10px;
  align-items: center;
  button {
    color: var(--ui-pearl);
    font-weight: bold;
    background-color: var(--ui-darkblue); 
    border: none;
  }
}
button {
  padding: 5px 10px;
  cursor: pointer;
}
.loader {
  width: fit-content;
  margin: 0 auto;
  font-weight: bold;
  font-family: sans-serif;
  padding-bottom: 8px;
  background: linear-gradient(currentColor 0 0) 0 100%/0% 3px no-repeat;
  animation: l2 2s linear infinite;
}
.loader:before {
  content:"Loading..."
}
.loader-waiting:before {
  content:"Waiting for other jobs to end...";
}
@keyframes l2 {to{background-size: 100% 3px}}

#settings-button {
  background-color: var(--ui-darkblue);
  color: var(--ui-grey);
  border: 2px dashed var(--ui-grey);
  &:hover {
    color: var(--ui-pearl);
    border-color: var(--ui-pearl);
  }
}
</style>
