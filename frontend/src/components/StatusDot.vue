<template>
  <span class="status-dot" :class="tone" :title="label || status">
    <i class="dot" />
    <span v-if="label !== ''" class="text">{{ label ?? status }}</span>
  </span>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  status: { type: [String, Number, Boolean], default: "" },
  label: { type: String, default: null },
  tone: { type: String, default: "" },
});

const TONES = {
  success: ["success", "pass", "passed", "ok", "running", "enabled",
            "active", "applied", "published", "1", "true", "running",
            "completed", "finished", "ready"],
  warning: ["pending", "queued", "acked", "paused", "waiting", "warning",
            "scheduled", "retrying", "in_progress"],
  danger: ["failed", "fail", "error", "critical", "rejected", "cancelled",
           "canceled", "timeout", "skipped"],
  info: ["closed", "disabled", "withdrawn", "unknown", "idle", "0", "false",
         "draft", "stopped"],
};

const tone = computed(() => {
  if (props.tone) return props.tone;
  const value = String(props.status).toLowerCase();
  for (const [name, values] of Object.entries(TONES)) {
    if (values.includes(value)) return name;
  }
  return "info";
});
</script>

<style scoped>
.status-dot {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: var(--text-xs);
  color: var(--odf-ink);
  line-height: 1;
}
.dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--odf-muted);
  flex: none;
}
.success .dot { background: var(--odf-green); }
.warning .dot { background: var(--odf-amber); }
.danger .dot { background: var(--odf-red); }
.info .dot { background: var(--odf-muted); }
.status-dot.success .text { color: var(--odf-green); }
.status-dot.warning .text { color: var(--odf-amber); }
.status-dot.danger .text { color: var(--odf-red); }
</style>
