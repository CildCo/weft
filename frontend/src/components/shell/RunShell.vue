<template>
  <div class="run-shell" data-archetype="run" :data-page="name">
    <header v-if="!headerless" class="run-head">
      <el-button v-if="!backless" link :aria-label="t('common.back')"
                 @click="$router.push(back)">←</el-button>
      <slot name="prefix" />
      <h1 v-if="standalone">{{ title }}</h1>
      <div v-else class="run-title">{{ title }}</div>
      <slot name="status" />
      <div class="spacer" />
      <slot name="actions" />
    </header>
    <main class="run-canvas" :class="{ headerless }"><slot /></main>
  </div>
</template>

<script setup>
import { t } from "../../i18n";

defineProps({
  name: { type: String, required: true },
  title: { type: String, default: "" },
  back: { type: String, default: "/dashboard" },
  backless: Boolean,
  standalone: Boolean,
  headerless: Boolean,
});
</script>

<style scoped>
.run-shell {
  display: flex;
  flex-direction: column;
  min-height: 100%;
  padding: var(--page-y) var(--page-x);
  box-sizing: border-box;
}
.run-head {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--odf-rule-soft);
}
h1, .run-title {
  margin: 0;
  font-weight: 600;
  color: var(--odf-ink);
}
h1 { font-size: 26px; }
.run-title { font-size: var(--text-lg); }
.spacer { flex: 1; }
.run-canvas { flex: 1; min-height: 0; padding-top: var(--space-4); }
.run-canvas.headerless { padding-top: 0; }
@media (max-width: 800px) {
  .run-shell { padding: 14px 16px; }
}
@media (max-width: 640px) {
  .run-shell { padding: 12px; }
}
</style>
