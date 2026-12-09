<template>
  <div class="page-shell" data-shell
       :data-archetype="archetype" :data-page="name">
    <slot />
  </div>
</template>

<script setup>
defineProps({
  archetype: { type: String, default: "detail" },
  name: { type: String, default: "" },
});
</script>

<style scoped>
.page-shell {
  box-sizing: border-box;
  min-height: 100%;
  padding: var(--page-y) var(--page-x);
}
@media (max-width: 800px) {
  .page-shell { padding: 14px 16px; }
}
@media (max-width: 640px) {
  .page-shell { padding: 12px; }
}
</style>
