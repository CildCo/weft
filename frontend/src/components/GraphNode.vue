<template>
  <div class="graph-node" :class="{ active, highlight: data.highlight }">
    <handle type="target" :position="Position.Left" />
    <entity-icon :type="data.type" :size="22" />
    <div class="text">
      <div class="name">{{ data.label }}</div>
      <div v-if="data.subtitle" class="sub">{{ data.subtitle }}</div>
    </div>
    <handle type="source" :position="Position.Right" />
  </div>
</template>

<script setup>
import { Handle, Position } from "@vue-flow/core";
import EntityIcon from "./EntityIcon.vue";

defineProps({
  data: { type: Object, default: () => ({}) },
  active: { type: Boolean, default: false },
});
</script>

<style scoped>
.graph-node {
  width: 190px;
  min-height: 52px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  background: var(--odf-surface);
  border: 1px solid var(--odf-accent-soft);
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06);
  font-size: var(--text-xs);
  color: var(--odf-ink);
}
.graph-node.active { border-color: var(--odf-accent); box-shadow: 0 0 0 2px var(--odf-accent-soft); }
.graph-node.highlight { border-color: var(--odf-accent); border-width: 2px; }
.text { min-width: 0; }
.name {
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.sub {
  color: var(--odf-muted);
  font-size: var(--text-xs);
  margin-top: 2px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
