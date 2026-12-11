<script setup>
defineProps({
    specialist: {
        type: Object,
        default: null
    },
    isLoading: {
        type: Boolean,
        default: false
    }
})

const emits = defineEmits(['openSpecialistModal', 'reset'])
function showSpecialistModal() {emits('openSpecialistModal')}
function reset() {emits('reset')}
</script>


<template>
    <div id="text-zone">
        <h1>Identification</h1>
        <button @click="showSpecialistModal">
            Select a specialist
        </button>
        to unlock improved performances for a given taxon.

        <div class="specialist-selection">
            <template v-if="isLoading">
                Loading {{ specialist?.name }} specialist...
            </template>
            <template v-else-if="specialist">
                Selected specialist: {{ specialist.name }}
                <button 
                  @click="reset" 
                  style="background: none; opacity: 0.4; &:hover {opacity: 0.8;}"
                >
                  Reset
                </button>
            </template>
            <template v-else>
                No specialist selected.
            </template>
        </div>
    </div>
</template>


<style scoped>
#text-zone {
    margin: 20px;
}
.specialist-selection {
    padding-top: 20px;
    text-align: right;
    font-style: italic;
}
</style>