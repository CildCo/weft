<template>
  <section class="form-section" :class="{ open }">
    <div class="form-section-head" role="button" tabindex="0"
         :aria-expanded="open" @click="toggle"
         @keydown.enter="toggle" @keydown.space.prevent="toggle">
      <span class="chevron" aria-hidden="true">›</span>
      <span class="title">{{ title }}</span>
      <span v-if="summary" class="summary">{{ summary }}</span>
      <slot name="actions" />
    </div>
    <div v-show="open" class="form-section-body">
      <slot />
    </div>
  </section>
</template>

<script setup>
import { ref } from "vue";

const props = defineProps({
  title: { type: String, required: true },
  summary: { type: String, default: "" },
  defaultOpen: { type: Boolean, default: true },
});
const open = ref(props.defaultOpen);

function toggle() {
  open.value = !open.value;
}
</script>

<style scoped>
.form-section { border-bottom: 1px solid var(--odf-rule-soft); }
.form-section:last-child { border-bottom: 0; }
.form-section-head {
  width: 100%;
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-3) 0;
  border: 0;
  background: transparent;
  cursor: pointer;
  text-align: left;
  color: var(--odf-ink);
}
.form-section-head:hover .title { color: var(--odf-accent); }
.chevron { display: inline-block; color: var(--odf-muted);
           transition: transform 0.15s; font-size: var(--text-sm); width: 12px; }
.open .chevron { transform: rotate(90deg); }
.title { font-size: var(--text-xs); font-weight: 600;
         letter-spacing: 0.04em; text-transform: uppercase; }
.summary { margin-left: auto; font-size: var(--text-xs);
           color: var(--odf-muted); }
.form-section-body { padding-bottom: var(--space-3); }
</style>
