<template>
  <div class="page-toolbar" :class="{ bordered }">
    <div class="zone left">
      <slot name="left" />
    </div>
    <div class="zone center">
      <slot name="center" />
    </div>
    <div class="zone right">
      <slot name="right" />
    </div>
  </div>
</template>

<script setup>
defineProps({
  bordered: { type: Boolean, default: true },
});
</script>

<style scoped>
.page-toolbar {
  height: var(--header-h);
  flex: none;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 0 var(--space-4);
  background: var(--odf-surface);
}
.page-toolbar.bordered {
  border-bottom: 1px solid var(--odf-rule-soft);
}
.zone { display: flex; align-items: center; gap: var(--space-2); }
.left { min-width: 0; }
.center { flex: 1; justify-content: center; min-width: 0; }
.right { margin-left: auto; flex: none; }
@media (max-width: 900px) {
  .page-toolbar {
    height: auto;
    min-height: var(--header-h);
    flex-wrap: wrap;
    padding: var(--space-2) var(--space-3);
  }
  .center { order: 3; flex-basis: 100%; justify-content: flex-start; }
}
</style>
