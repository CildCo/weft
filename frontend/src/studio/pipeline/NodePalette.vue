<template>
  <div class="palette">
    <el-input v-model="query" size="small" clearable
              :aria-label="t('npal.search')"
              :placeholder="t('npal.search')" class="search" />
    <div v-for="group in visibleGroups" :key="group.key" class="group">
      <div class="group-title">{{ t(group.label) }}</div>
      <div class="group-body">
        <el-button v-for="def in group.defs" :key="def.kind" size="small"
                   draggable="true" @dragstart="start(def.kind, $event)"
                   @click="$emit('add', def.kind)">
          {{ def.label }}
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { NODE_DEFS as defs } from "./nodes";
import { t } from "../../i18n";

defineEmits(["add"]);

const query = ref("");

const LABEL_KEYS = {
  source: "npal.source", filter: "npal.filter", select: "npal.select",
  rename: "npal.rename", cast: "npal.cast", join: "npal.join",
  aggregate: "npal.aggregate", union: "npal.union", dedupe: "npal.dedupe",
  quality: "npal.quality", spark: "npal.spark", flink_sql: "npal.flinkSql",
  sink: "npal.sink",
};

const GROUPS = [
  { key: "source", label: "npal.groupSource", kinds: ["source"] },
  { key: "transform", label: "npal.groupTransform",
    kinds: ["filter", "select", "rename", "cast"] },
  { key: "combine", label: "npal.groupCombine",
    kinds: ["join", "union", "aggregate", "dedupe"] },
  { key: "quality", label: "npal.groupQuality", kinds: ["quality"] },
  { key: "engine", label: "npal.groupEngine", kinds: ["spark", "flink_sql"] },
  { key: "sink", label: "npal.groupSink", kinds: ["sink"] },
];

function labelOf(kind) {
  const key = LABEL_KEYS[kind];
  return key ? t(key) : defs[kind]?.label || kind;
}

const visibleGroups = computed(() => {
  const needle = query.value.trim().toLowerCase();
  return GROUPS.map((group) => ({
    ...group,
    defs: group.kinds
      .filter((kind) => defs[kind])
      .map((kind) => ({ kind, label: labelOf(kind) }))
      .filter((def) => !needle || def.label.toLowerCase().includes(needle)),
  })).filter((group) => group.defs.length);
});

function start(kind, event) {
  event.dataTransfer.setData("application/x-odf-node", kind);
  event.dataTransfer.effectAllowed = "copy";
}
</script>

<style scoped>
.palette {
  position: absolute;
  z-index: 5;
  top: 10px;
  left: 10px;
  width: 230px;
  max-height: calc(100% - 20px);
  overflow: auto;
  background: var(--odf-surface);
  padding: 8px;
  border-radius: 0;
  border: 1px solid var(--odf-rule-soft);
}
.search { margin-bottom: 6px; }
.group + .group { margin-top: 6px; }
.group-title {
  color: var(--odf-muted);
  font-size: var(--text-xs);
  padding: 2px 2px 4px;
}
.group-body { display: flex; flex-wrap: wrap; gap: 4px; }
.group-body :deep(.el-button) { margin-left: 0; }
</style>
