<template>
  <div class="pipe-node" :class="[data.kind, statusClass]">
    <Handle v-if="data.kind !== 'source'" type="target"
            :position="Position.Left" />
    <div class="node-head">
      <span class="node-dot" />
      <b>{{ data.name }}</b>
    </div>
    <div class="node-meta">
      <span>{{ data.kind }}</span>
      <span v-if="runtime" class="node-runtime">
        {{ runtime.out_num || 0 }} rows · {{ runtime.ms || 0 }} ms
      </span>
    </div>
    <Handle v-if="data.kind !== 'sink'" type="source"
            :position="Position.Right" />
  </div>
</template>

<script setup>
import { computed } from "vue";
import { Handle, Position } from "@vue-flow/core";

const props = defineProps({
  data: { type: Object, required: true },
  selected: Boolean,
});

const runtime = computed(() => props.data.runtime || null);
const statusClass = computed(() => {
  const status = runtime.value?.status;
  return status ? `status-${status}` : "";
});
</script>

<style scoped>
.pipe-node {
  min-width: 150px;
  background: var(--odf-surface);
  border: 1px solid var(--odf-rule);
  border-left: 3px solid var(--odf-accent);
  border-radius: 6px;
  padding: 6px 10px;
  font-size: var(--text-xs);
  color: var(--odf-ink);
  box-shadow: 0 1px 2px rgb(15 23 42 / 6%);
}
.pipe-node.source { border-left-color: var(--odf-accent); }
.pipe-node.sink { border-left-color: #059669; }
.pipe-node.spark, .pipe-node.flink_sql { border-left-color: #ea580c; }
.pipe-node.status-success { border-color: var(--odf-green); }
.pipe-node.status-failed { border-color: var(--odf-red); }
.pipe-node.status-running { border-color: var(--odf-amber); }
.node-head { display: flex; align-items: center; gap: 6px; }
.node-head b { font-weight: 600; }
.node-dot {
  width: 7px; height: 7px; border-radius: 50%;
  background: var(--odf-muted); display: inline-block;
}
.status-success .node-dot { background: var(--odf-green); }
.status-failed .node-dot { background: var(--odf-red); }
.status-running .node-dot { background: var(--odf-amber); }
.status-queued .node-dot { background: var(--odf-accent); }
.node-meta {
  display: flex; justify-content: space-between; gap: 8px;
  margin-top: 3px; color: var(--odf-muted); font-size: var(--text-xs);
}
.node-runtime { color: var(--odf-muted); }
</style>
