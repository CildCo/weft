<template>
  <div class="widget" :class="{ selected }"
       @click="$emit('select', $event)">
    <div class="head"
         @pointerdown="readonly ? null : $emit('drag-start', $event)">
      <span>{{ widget.title || widget.type }}</span>
      <span class="type">{{ widget.type }}</span>
    </div>
    <div class="body">
      <el-alert v-if="data && data.error" :title="data.error" type="error"
                :closable="false" />
      <template v-else-if="widget.type === 'text'">
        <div class="text">{{ data?.text || widget.text }}</div>
      </template>
      <template v-else-if="widget.type === 'card'">
        <div class="value" @click.stop="onCardClick">
          {{ cardValue }}
          <span v-if="cardDelta !== null" class="delta"
                :class="{ down: cardDelta < 0 }">
            {{ cardDelta > 0 ? "+" : "" }}{{ cardDelta }}%
          </span>
        </div>
      </template>
      <template v-else-if="widget.type === 'table'">
        <el-table :data="data?.rows || []" size="small" height="100%"
                  @row-click="onRowClick">
          <el-table-column v-for="c in data?.columns || []" :key="c"
                           :prop="c" :label="c" />
        </el-table>
      </template>
      <el-table v-else-if="widget.type === 'pivot'" :data="pivot.rows"
                size="small" height="100%">
        <el-table-column v-for="c in pivot.columns" :key="c"
                         :prop="c" :label="c" />
      </el-table>
      <ChartView v-else-if="chartOption" :option="chartOption"
                 :geo-json="widget.type === 'map' ? mapGeo : null"
                 :geo-name="widget.type === 'map' ? mapName : ''"
                 @click="onChartClick" />
    </div>
    <div v-if="!readonly" class="resize"
         @pointerdown.stop="$emit('resize-start', $event)" />
  </div>
</template>

<script setup>
import { computed } from "vue";
import ChartView from "./ChartView.vue";
import { t } from "../../i18n";
import { buildChartOption } from "../shared/chartOptions";

const props = defineProps({
  widget: { type: Object, required: true },
  data: { type: Object, default: null },
  selected: Boolean,
  readonly: Boolean,
  drillable: Boolean,
});
const emit = defineEmits(["select", "drag-start", "resize-start", "filter",
                          "drill", "interact"]);

function runInteraction(value, dimension) {
  const action = props.widget.interaction;
  if (!action || !["navigate", "url"].includes(action.type)) return false;
  emit("interact", { widget: props.widget, value, dimension,
                     url: action.url });
  return true;
}

function emitFilter(value) {
  const e = props.widget.emit;
  if (!e || value === null || value === undefined) return;
  emit("filter", { param: e.param, value });
}
function onRowClick(row) {
  const e = props.widget.emit;
  if (runInteraction(row[e?.from], e?.from)) return;
  if (e) emitFilter(row[e.from]);
  if (!props.drillable || !props.widget.metric_id) return;
  const dimension = props.widget.drill_dimension || e?.from || null;
  if (!dimension) return;
  emit("drill", { widget: props.widget, dimension,
                  value: row[dimension] });
}
function onChartClick(p) {
  if (runInteraction(p?.name, props.widget.dimension)) return;
  emitFilter(p?.name);
  if (!props.drillable || !props.widget.metric_id
      || !props.widget.dimension) return;
  if (p?.seriesName === t("dash.previous")) return;
  emit("drill", { widget: props.widget, dimension: props.widget.dimension,
                  value: p?.name });
}

function onCardClick() {
  if (runInteraction(null, null)) return;
  if (!props.drillable || !props.widget.metric_id) return;
  emit("drill", { widget: props.widget, dimension: null, value: null });
}

const cardValue = computed(() => {
  const row = (props.data?.rows || [])[0] || {};
  const cols = props.data?.columns || [];
  const col = props.widget.value_column || cols[cols.length - 1] || "value";
  return row[col] ?? "-";
});

const cardDelta = computed(() => {
  const row = (props.data?.rows || [])[0] || {};
  const cols = props.data?.columns || [];
  const col = props.widget.value_column || cols[cols.length - 1] || "value";
  const value = row[`${col}_delta_pct`];
  return typeof value === "number" ? value : null;
});

const pivot = computed(() => {
  const rows = props.data?.rows || [];
  const rowDim = props.widget.row_dimension;
  const colDim = props.widget.column_dimension;
  const cols = props.data?.columns || [];
  const value = props.widget.value_column
    || cols[cols.length - 1] || "value";
  if (!rowDim || !colDim || !rows.length) {
    return { rows: [], columns: [] };
  }
  const colValues = [];
  for (const row of rows) {
    if (!colValues.includes(row[colDim])) colValues.push(row[colDim]);
  }
  const map = new Map();
  for (const row of rows) {
    const key = row[rowDim];
    if (!map.has(key)) {
      const item = { [rowDim]: key };
      for (const c of colValues) item[c] = null;
      map.set(key, item);
    }
    map.get(key)[row[colDim]] = row[value];
  }
  return { rows: [...map.values()], columns: [rowDim, ...colValues] };
});

const mapName = computed(() => `odf-map-${props.widget.id}`);
const mapGeo = computed(() => {
  const geo = props.widget.geo_json;
  if (!geo || !Array.isArray(geo.features)) return null;
  const prop = props.widget.name_property || "name";
  return {
    ...geo,
    features: geo.features.map((feature) => ({
      ...feature,
      properties: {
        ...(feature.properties || {}),
        name: (feature.properties || {})[prop]
          ?? (feature.properties || {}).name,
      },
    })),
  };
});

const chartOption = computed(() => {
  const cols = props.data?.columns || [];
  const value = props.widget.value_column || cols[cols.length - 1]
    || "value";
  return buildChartOption({
    type: props.widget.type,
    rows: props.data?.rows || [],
    columns: cols,
    dimension: props.widget.dimension,
    value,
    format: props.widget.format || {},
    mapName: mapName.value,
    currentLabel: t("dash.current"),
    previousLabel: t("dash.previous"),
  });
});
</script>

<style scoped>
.widget { position: absolute; background: var(--odf-surface); border: 1px solid var(--odf-rule-soft);
          border-radius: 0; overflow: hidden; display: flex;
          flex-direction: column; }
.widget.selected { border-color: var(--odf-accent); outline: 2px solid var(--odf-accent); outline-offset: -2px; }
.head { display: flex; justify-content: space-between; padding: 8px 10px;
        font-size: var(--text-sm); font-weight: 600; cursor: move; background: var(--odf-canvas);
        border-bottom: 1px solid var(--odf-rule-soft); touch-action: none; }
.type { color: var(--odf-muted); font-weight: 400; font-size: var(--text-xs); }
.body { flex: 1; min-height: 0; overflow: hidden; padding: 6px; }
.value { font-size: 32px; font-weight: 700; padding: 12px; color: var(--odf-ink); }
.delta { font-size: var(--text-sm); font-weight: 600; margin-left: 8px; color: var(--odf-green); }
.delta.down { color: var(--odf-red); }
.text { padding: 10px; font-size: var(--text-sm); color: var(--odf-ink); white-space: pre-wrap; }
.resize { position: absolute; right: 0; bottom: 0; width: 14px; height: 14px;
          cursor: nwse-resize; touch-action: none;
          background: linear-gradient(135deg, transparent 50%, var(--odf-muted) 50%); }
</style>
