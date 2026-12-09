<template>
  <div ref="wrap" class="vt" :style="{ height: `${height}px` }"
       @scroll="onScroll">
    <div class="vt-inner" :style="{ width: `${width}px` }">
      <div class="vt-head" :style="rowStyle">
        <span v-for="column in columns" :key="column" class="cell head-cell"
              :title="column">{{ column }}</span>
      </div>
      <div class="vt-body" :style="{ height: `${totalHeight}px` }">
        <div class="vt-window"
             :style="{ transform: `translateY(${offset}px)` }">
          <div v-for="(row, index) in visible" :key="start + index"
               class="vt-row" :style="rowStyle"
               @click="$emit('row-click', row)">
            <span v-for="column in columns" :key="column" class="cell"
                  :title="format(row[column])">{{ format(row[column]) }}</span>
          </div>
        </div>
      </div>
    </div>
    <div v-if="!rows.length" class="vt-empty">{{ t("vt.empty") }}</div>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { t } from "../i18n";

const props = defineProps({
  columns: { type: Array, default: () => [] },
  rows: { type: Array, default: () => [] },
  height: { type: Number, default: 420 },
  rowHeight: { type: Number, default: 32 },
  columnWidth: { type: Number, default: 160 },
  buffer: { type: Number, default: 6 },
});
defineEmits(["row-click"]);

const wrap = ref(null);
const scrollTop = ref(0);

const width = computed(
  () => Math.max(1, props.columns.length) * props.columnWidth);
const totalHeight = computed(() => props.rows.length * props.rowHeight);
const rowStyle = computed(() => ({
  gridTemplateColumns: `repeat(${Math.max(1, props.columns.length)}, `
    + `${props.columnWidth}px)`,
  height: `${props.rowHeight}px`,
}));
const start = computed(() => Math.max(
  0, Math.floor(scrollTop.value / props.rowHeight) - props.buffer));
const visibleCount = computed(
  () => Math.ceil(props.height / props.rowHeight) + props.buffer * 2);
const visible = computed(
  () => props.rows.slice(start.value, start.value + visibleCount.value));
const offset = computed(() => start.value * props.rowHeight);

function onScroll(event) {
  scrollTop.value = event.target.scrollTop;
}

function format(value) {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
</script>

<style scoped>
.vt { position: relative; overflow: auto; border: 1px solid var(--odf-rule-soft);
      border-radius: 8px; background: var(--odf-surface); }
.vt-inner { min-width: 100%; }
.vt-head { position: sticky; top: 0; z-index: 2; display: grid;
           background: var(--odf-canvas);
           border-bottom: 1px solid var(--odf-rule-soft); }
.vt-body { position: relative; }
.vt-window { position: absolute; left: 0; top: 0; width: 100%; }
.vt-row { display: grid; border-bottom: 1px solid var(--odf-rule-soft, var(--odf-canvas-rule));
          cursor: pointer; }
.vt-row:hover { background: var(--odf-accent-soft, var(--odf-accent-soft)); }
.cell { display: flex; align-items: center; padding: 0 10px; font-size: var(--text-xs);
        color: var(--odf-ink); overflow: hidden;
        text-overflow: ellipsis; white-space: nowrap;
        border-right: 1px solid var(--odf-rule-soft, var(--odf-canvas-rule)); }
.head-cell { font-weight: 600; color: var(--odf-muted); }
.vt-empty { position: absolute; inset: 0; display: grid; place-items: center;
            font-size: var(--text-xs); color: var(--odf-muted); }
</style>
