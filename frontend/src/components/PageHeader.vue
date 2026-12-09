<template>
  <div class="page-header">
    <entity-icon v-if="icon" :type="icon" :size="34" />
    <div class="text">
      <h2>{{ title }}</h2>
      <p v-if="intro">{{ intro }}</p>
      <p v-else-if="$slots.sub" class="sub"><slot name="sub" /></p>
    </div>
    <div class="actions">
      <a class="help" :href="helpUrl" target="_blank" rel="noopener"
         :title="t('common.help')" :aria-label="t('common.help')">?</a>
      <slot name="actions" />
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { useRoute } from "vue-router";
import { locale, t } from "../i18n";
import EntityIcon from "./EntityIcon.vue";

const route = useRoute();
const BASE = "https://github.com/CildCo/weft/blob/main/docs/";
const SECTIONS = {
  "/dashboard": "2-overview",
  "/ops": "3-operations-centre",
  "/datasources": "4-data-sources",
  "/catalog": "5-catalog",
  "/lakehouse": "28-lakehouse-tables",
  "/workbench": "6-sql-workbench",
  "/files": "7-files",
  "/pipelines": "8-pipelines",
  "/engines": "9-engines",
  "/cdc": "10-change-data-capture",
  "/datasets": "12-data-models",
  "/metrics": "12-data-models",
  "/models": "12-data-models",
  "/dashboards": "13-dashboards",
  "/apps": "14-apps",
  "/grants": "16-access-control",
  "/webhooks": "17-webhooks",
  "/quality": "18-data-quality",
  "/alerts": "19-alerts",
  "/changes": "20-changes",
  "/tools": "21-ai-tools",
  "/users": "22-users-and-members",
  "/workspace": "23-workspace-settings",
  "/security": "24-account-security",
  "/audit": "25-audit",
};

const helpUrl = computed(() => {
  const entry = Object.keys(SECTIONS)
    .sort((a, b) => b.length - a.length)
    .find((path) => route.path === path || route.path.startsWith(path + "/"));
  if (locale.value === "zh") {
    return BASE + "USER_GUIDE.zh-CN.md";
  }
  const section = entry ? SECTIONS[entry] : "";
  return BASE + "USER_GUIDE.md" + (section ? "#" + section : "");
});

defineProps({
  icon: { type: String, default: "" },
  title: { type: String, required: true },
  intro: { type: String, default: "" },
});
</script>

<style scoped>
.page-header {
  display: flex;
  align-items: flex-start;
  gap: var(--space-3);
  padding: 0 0 var(--space-4);
  border-bottom: 1px solid var(--odf-rule-soft);
  margin-bottom: var(--space-4);
  flex-wrap: wrap;
}
.text { min-width: 0; padding-top: 2px; }
h2 {
  margin: 0;
  font-size: var(--text-lg);
  font-weight: 600;
  line-height: 1.3;
  color: var(--odf-ink);
  letter-spacing: -0.01em;
}
p {
  margin: var(--space-1) 0 0;
  color: var(--odf-muted);
  font-size: var(--text-sm);
  line-height: var(--leading);
}
.actions { margin-left: auto; display: flex; align-items: center;
           gap: var(--space-2); flex: none; }
.help {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  border: 1px solid var(--odf-rule-soft);
  color: var(--odf-muted);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: var(--text-xs);
  text-decoration: none;
}
.help:hover { border-color: var(--odf-accent); color: var(--odf-accent); }
</style>
