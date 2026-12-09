<template>
  <div class="job-log">
    <div class="bar">
      <el-button link size="small" @click="copy">{{ t("ops.copyLog") }}</el-button>
      <el-button link size="small" @click="download">{{ t("ops.downloadLog") }}</el-button>
    </div>
    <pre>{{ text }}</pre>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { t } from "../i18n";

const props = defineProps({
  job: { type: Object, default: () => ({}) },
  nodes: { type: Array, default: () => [] },
});

function stamp(value) {
  return value ? new Date(value).toLocaleString() : "-";
}

const text = computed(() => {
  const job = props.job || {};
  const lines = [];
  lines.push(`job #${job.id || ""} target=${job.target_name || ""}`
    + ` type=${job.asset_type || ""}`);
  lines.push(`status=${job.status || ""} attempts=${job.attempts || 0}`
    + `/${job.max_attempts || 0} worker=${job.locked_by || "-"}`);
  lines.push(`created=${stamp(job.created_at)} finished=${stamp(job.finished_at)}`);
  if (job.last_error) lines.push(`error: ${job.last_error}`);
  for (const node of props.nodes || []) {
    lines.push(`node ${node.node_id} status=${node.status}`
      + ` in=${node.in_num ?? "-"} out=${node.out_num ?? "-"}`
      + ` ms=${node.ms ?? "-"}`);
    if (node.error) lines.push(`  error: ${node.error}`);
  }
  return lines.join("\n");
});

async function copy() {
  try {
    await navigator.clipboard.writeText(text.value);
  } catch (error) {
    const area = document.createElement("textarea");
    area.value = text.value;
    document.body.appendChild(area);
    area.select();
    document.execCommand("copy");
    area.remove();
  }
}

function download() {
  const blob = new Blob([text.value], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `job-${props.job?.id || "log"}.log`;
  link.click();
  URL.revokeObjectURL(url);
}
</script>

<style scoped>
.job-log { margin-top: 8px; }
.bar { display: flex; justify-content: flex-end; gap: 4px; }
pre { margin: 4px 0 0; padding: 10px 12px; max-height: 260px;
      overflow: auto; border-radius: 8px; font-size: var(--text-xs);
      background: var(--odf-canvas);
      border: 1px solid var(--odf-rule-soft);
      color: var(--odf-ink);
      font-family: var(--odf-mono, monospace); white-space: pre-wrap; }
</style>
