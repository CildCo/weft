<template>
  <div class="stat-tile" :class="tone">
    <div class="head">
      <entity-icon v-if="icon" :type="icon" :size="18" />
      <span class="label">{{ label }}</span>
    </div>
    <div class="body">
      <strong class="value">{{ value }}</strong>
      <span v-if="delta !== null && delta !== undefined" class="delta"
            :class="delta >= 0 ? 'up' : 'down'">
        {{ delta >= 0 ? "▲" : "▼" }} {{ Math.abs(delta) }}%
      </span>
    </div>
    <div class="foot">
      <span v-if="hint" class="hint">{{ hint }}</span>
      <sparkline v-if="values.length" :values="values" :tone="sparkTone"
                 :width="96" :height="26" />
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import EntityIcon from "./EntityIcon.vue";
import Sparkline from "./Sparkline.vue";

const props = defineProps({
  label: { type: String, required: true },
  value: { type: [String, Number], default: "-" },
  hint: { type: String, default: "" },
  delta: { type: Number, default: null },
  tone: { type: String, default: "" },
  icon: { type: String, default: "" },
  values: { type: Array, default: () => [] },
});

const sparkTone = computed(() => (
  { danger: "danger", warning: "warning", success: "success" }[props.tone]
  || "primary"));
</script>

<style scoped>
.stat-tile {
  background: var(--odf-surface);
  border: 1px solid var(--odf-rule-soft);
  border-radius: 10px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}
.head { display: flex; align-items: center; gap: 8px; }
.label { color: var(--odf-muted); font-size: var(--text-xs); letter-spacing: 0.02em; }
.body { display: flex; align-items: baseline; gap: 8px; }
.value { font-size: 26px; line-height: 1.1; color: var(--odf-ink); }
.delta { font-size: var(--text-xs); }
.delta.up { color: var(--odf-green); }
.delta.down { color: var(--odf-red); }
.foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-height: 26px;
}
.stat-tile.danger { border-color: var(--odf-danger-soft); }
.stat-tile.warning { border-color: var(--odf-warning-soft); }
.stat-tile.success { border-color: var(--odf-success-soft); }
</style>
