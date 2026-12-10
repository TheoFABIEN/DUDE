<script setup>
defineProps({
    specialist: {
        type: Object,
        required: true
    }
})
</script>


<template>
<div class="specialist-element">
    <div class="specialist-name"><h3>{{ specialist.name }}</h3></div>
    <div class="specialist-description">{{ specialist.description }}</div>
</div>
</template>


<style scoped>
.specialist-element {
    display: flex;
    gap: 30px;
    text-align: left;
    padding: 10px;
    border: 2px solid transparent;
    &:hover {
        border-color: var(--ui-grey);
        border-radius: 10px;
        cursor: pointer;
    }
}
.specialist-name {
    color: var(--ui-amber);
    font-weight: bold;
    margin-top: -20px;
}
.specialist-description {
    opacity: 0.8;
}
</style>