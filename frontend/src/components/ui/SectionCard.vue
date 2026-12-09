<template>
  <section class="section-card" :class="{ flush }">
    <header v-if="title || $slots.actions" class="section-head">
      <div class="section-title">
        <h3>{{ title }}</h3>
        <p v-if="description">{{ description }}</p>
      </div>
      <div class="section-actions">
        <slot name="actions" />
      </div>
    </header>
    <div class="section-body">
      <slot />
    </div>
  </section>
</template>

<script setup>
defineProps({
  title: { type: String, default: "" },
  description: { type: String, default: "" },
  flush: Boolean,
});
</script>

<style scoped>
.section-card {
  background: var(--odf-surface);
  border: 1px solid var(--odf-rule-soft);
  border-radius: var(--radius-md);
  overflow: hidden;
}
.section-head {
  display: flex;
  align-items: flex-start;
  gap: var(--space-4);
  padding: var(--space-4) var(--space-4) 0;
}
.section-title { min-width: 0; }
h3 {
  margin: 0;
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--odf-ink);
}
p {
  margin: var(--space-1) 0 0;
  font-size: var(--text-xs);
  color: var(--odf-muted);
  line-height: var(--leading);
}
.section-actions { margin-left: auto; display: flex; gap: var(--space-2); }
.section-body { padding: var(--space-4); }
.flush .section-body { padding: 0; }
</style>
