<template>
  <div class="admin-shell-page" data-archetype="admin" :data-page="name">
    <slot />
  </div>
</template>

<script setup>
defineProps({
  name: { type: String, required: true },
});
</script>

<style scoped>
.admin-shell-page {
  box-sizing: border-box;
  padding: var(--page-y) var(--page-x);
}
@media (max-width: 800px) {
  .admin-shell-page { padding: 14px 16px; }
}
@media (max-width: 640px) {
  .admin-shell-page { padding: 12px; }
}
</style>
