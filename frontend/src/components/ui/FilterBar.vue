<template>
  <div class="filter-bar">
    <div class="filters">
      <slot />
    </div>
    <div class="actions">
      <slot name="actions" />
    </div>
  </div>
</template>

<style scoped>
.filter-bar {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-3) 0;
  min-height: 56px;
}
.filters { display: flex; align-items: center; gap: var(--space-2);
           flex-wrap: wrap; min-width: 0; }
.actions { margin-left: auto; display: flex; align-items: center;
           gap: var(--space-2); flex: none; }
</style>
