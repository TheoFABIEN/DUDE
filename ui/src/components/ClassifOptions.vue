<script setup>
const emits = defineEmits([
  'openSpecialistModal'
])
function showSpecialistModal() {
  emits('openSpecialistModal')
}
</script>

<template>
    <div id="text-zone">
        <h1>Identification</h1>
        <button @click="showSpecialistModal">
            Select a specialist
        </button>
        to unlock improved performances for a given taxon.

        <div style="padding-top: 20px; text-align: right; font-style: italic;">
            No specialist selected.
        </div>
    </div>
</template>

<style scoped>
#text-zone {
    margin: 20px;
}
</style>