<script setup>
import SpecialistElement from './SpecialistElement.vue';

defineProps({
    specialists: {
        type: Array,
        default: () => []
    }
})

const emits = defineEmits(['close', 'select'])

function close() {
    emits('close')
}

function select(id) {
    emits('select', id)
}

</script>


<template>
    <div class="modal-overlay" @click.self="close">
        <div class="modal">
            <h2>D.U.D.E. specialists</h2>
            <div v-if="specialists.length === 0">No specialists found...</div>
            <SpecialistElement
              v-for="specialist in specialists"
              :key="specialist.id"
              :specialist="specialist"
              @click="select(specialist.id)"
            />
            <div style="text-align: right; margin-top: 10px;">
              <button id="close-button" @click="close">Cancel</button>
            </div>
        </div>
    </div>
</template>


<style scoped>
.modal {
    padding: 20px;
    width: 380px;
    text-align: center;
}
.modal-actions {
    margin-top: 15px;
    display: flex;
    justify-content: space-around;
}
#close-button {
    opacity: 0.4;
    background: none;
    &:hover {
        opacity: 0.8; 
        color: var(--ui-amber);
    }
}
</style>