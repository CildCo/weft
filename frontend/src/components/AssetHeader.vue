<template>
  <div class="asset-header">
    <div class="main">
      <div class="title-row">
        <h2>{{ title }}</h2>
        <slot name="badges" />
      </div>
      <div v-if="subtitle" class="subtitle">{{ subtitle }}</div>
      <p v-if="description" class="description">{{ description }}</p>
      <div class="meta">
        <el-tag v-if="domain" size="small" type="success">{{ domain }}</el-tag>
        <el-tag v-if="certified" size="small" type="success" effect="plain">
          {{ t("asset.certified") }}
        </el-tag>
        <slot name="meta" />
      </div>
    </div>
    <div class="actions">
      <slot name="actions" />
    </div>
  </div>
</template>

<script setup>
import { t } from "../i18n";

defineProps({
  title: { type: String, default: "" },
  subtitle: { type: String, default: "" },
  description: { type: String, default: "" },
  domain: { type: String, default: "" },
  certified: Boolean,
});
</script>

<style scoped>
.asset-header { display: flex; gap: var(--space-4); align-items: flex-start;
                justify-content: space-between; padding: var(--space-4);
                background: var(--odf-surface);
                border: 1px solid var(--odf-rule-soft);
                border-radius: var(--radius-md); margin-bottom: var(--space-3); }
.main { min-width: 0; }
.title-row { display: flex; align-items: center; gap: 8px;
             flex-wrap: wrap; }
h2 { margin: 0; font-size: var(--text-lg); color: var(--odf-ink); }
.subtitle { margin-top: 4px; color: var(--odf-muted);
            font-size: var(--text-xs); }
.description { margin: 8px 0 0; color: var(--odf-ink);
               font-size: var(--text-sm); }
.meta { display: flex; align-items: center; gap: 6px; flex-wrap: wrap;
        margin-top: 10px; font-size: var(--text-xs); }
.actions { display: flex; gap: 8px; flex: none; }
</style>
