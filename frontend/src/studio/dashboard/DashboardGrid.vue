<template>
  <div ref="host" class="grid" :class="{ stacked: compact }"
       :style="gridStyle"
       @pointerdown.self="startMarquee">
    <ErrorBoundary v-for="w in widgets" :key="w.id">
      <DashboardWidget :widget="w"
                       :data="data?.[w.id]"
                       :selected="selectedIds.includes(w.id)"
                       :readonly="readonly" :drillable="drillable"
                       :style="styleFor(w)"
                       @select="onSelect(w, $event)"
                       @drag-start="startDrag(w, $event)"
                       @resize-start="startResize(w, $event)"
                       @filter="$emit('filter', $event)"
                       @drill="$emit('drill', $event)"
                       @interact="$emit('interact', $event)" />
    </ErrorBoundary>
    <div v-if="marquee" class="marquee" :style="marqueeStyle" />
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import DashboardWidget from "./DashboardWidget.vue";
import ErrorBoundary from "../shared/ErrorBoundary.vue";
import { cellWidthFor, gridStyleFor, maxGridBottom,
         resolveGridCollisions } from "../shared/grid";

const props = defineProps({
  widgets: { type: Array, default: () => [] },
  data: { type: Object, default: null },
  columns: { type: Number, default: 12 },
  rowHeight: { type: Number, default: 80 },
  selectedIds: { type: Array, default: () => [] },
  stacked: { type: Boolean, default: null },
  readonly: Boolean,
  drillable: Boolean,
});
const emit = defineEmits(["select", "select-many", "change", "change-end",
                          "drag-start", "filter", "drill", "interact"]);
const host = ref(null);
const width = ref(960);
const marquee = ref(null);
let observer = null;
let drag = null;
let marqueeSession = null;

const cellWidth = computed(
  () => cellWidthFor(width.value, props.columns));
const compact = computed(() => props.stacked === null
  ? width.value < 720 : props.stacked);
const gridStyle = computed(() => (compact.value
  ? { backgroundSize: "100% 24px", minHeight: "0" }
  : {
    backgroundSize: `100% ${props.rowHeight}px`,
    minHeight: `${Math.max(520, (maxGridBottom(
      props.widgets, (item) => item) + 1) * props.rowHeight)}px`,
  }));
const marqueeStyle = computed(() => {
  const box = marquee.value;
  if (!box) return {};
  return {
    left: `${box.left}px`,
    top: `${box.top}px`,
    width: `${box.width}px`,
    height: `${box.height}px`,
  };
});

function onSelect(w, event) {
  emit("select", w, event);
}

function styleFor(w) {
  if (compact.value) {
    return {
      position: "static",
      width: "100%",
      height: `${Math.max(96, w.h * props.rowHeight)}px`,
      order: w.y * 100 + w.x,
    };
  }
  return gridStyleFor(w, cellWidth.value, props.rowHeight);
}

function resolveCollisions(moved) {
  resolveGridCollisions(props.widgets, moved, (item) => item);
}

function startDrag(w, event) {
  if (compact.value) return;
  event.preventDefault();
  emit("drag-start", w);
  const sx = event.clientX;
  const sy = event.clientY;
  const group = props.selectedIds.length > 1
    && props.selectedIds.includes(w.id)
    ? props.widgets.filter((item) => props.selectedIds.includes(item.id))
    : [w];
  const origins = group.map((item) => ({ item, x: item.x, y: item.y }));
  const minX = Math.min(...origins.map((entry) => entry.x));
  const maxRight = Math.max(
    ...origins.map((entry) => entry.x + entry.item.w));
  drag = (e) => {
    let dx = Math.round((e.clientX - sx) / cellWidth.value);
    let dy = Math.round((e.clientY - sy) / props.rowHeight);
    dx = Math.max(dx, -minX);
    dx = Math.min(dx, props.columns - maxRight);
    dy = Math.max(dy, -Math.min(...origins.map((entry) => entry.y)));
    for (const entry of origins) {
      entry.item.x = entry.x + dx;
      entry.item.y = entry.y + dy;
    }
    for (const entry of origins) resolveCollisions(entry.item);
    emit("change");
  };
  bind();
}

function startResize(w, event) {
  if (compact.value) return;
  event.preventDefault();
  emit("drag-start", w);
  const sx = event.clientX;
  const sy = event.clientY;
  const ow = w.w;
  const oh = w.h;
  drag = (e) => {
    w.w = Math.max(1, ow + Math.round((e.clientX - sx) / cellWidth.value));
    w.h = Math.max(1, oh + Math.round((e.clientY - sy) / props.rowHeight));
    w.w = Math.min(w.w, props.columns - w.x);
    resolveCollisions(w);
    emit("change");
  };
  bind();
}

function startMarquee(event) {
  if (props.readonly || compact.value) {
    if (!compact.value) emit("select-many", [], event);
    return;
  }
  const box = host.value.getBoundingClientRect();
  const additive = event.shiftKey || event.ctrlKey || event.metaKey;
  const origin = { x: event.clientX - box.left, y: event.clientY - box.top };
  let moved = false;
  marqueeSession = { origin, additive };
  marquee.value = { left: origin.x, top: origin.y, width: 0, height: 0 };
  const onMove = (e) => {
    if (!marqueeSession) return;
    const x = e.clientX - box.left;
    const y = e.clientY - box.top;
    const left = Math.min(origin.x, x);
    const top = Math.min(origin.y, y);
    const width = Math.abs(x - origin.x);
    const height = Math.abs(y - origin.y);
    if (width > 3 || height > 3) moved = true;
    marquee.value = { left, top, width, height };
  };
  const onUp = () => {
    window.removeEventListener("pointermove", onMove);
    window.removeEventListener("pointerup", onUp);
    const boxRect = marquee.value;
    marquee.value = null;
    marqueeSession = null;
    if (!moved || !boxRect) {
      emit("select-many", [], { additive: false });
      return;
    }
    const ids = props.widgets.filter((w) => {
      const left = w.x * cellWidth.value + 4;
      const top = w.y * props.rowHeight + 4;
      const right = left + w.w * cellWidth.value - 8;
      const bottom = top + w.h * props.rowHeight - 8;
      return left < boxRect.left + boxRect.width
        && right > boxRect.left
        && top < boxRect.top + boxRect.height
        && bottom > boxRect.top;
    }).map((w) => w.id);
    emit("select-many", ids, { additive });
  };
  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);
}

function bind() {
  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", stop);
}
function onMove(e) { if (drag) drag(e); }
function stop() {
  if (drag) {
    drag = null;
    emit("change-end");
  }
  window.removeEventListener("pointermove", onMove);
  window.removeEventListener("pointerup", stop);
}

onMounted(() => {
  width.value = host.value?.clientWidth || 960;
  observer = new ResizeObserver(() => {
    width.value = host.value?.clientWidth || width.value;
  });
  observer.observe(host.value);
});
onBeforeUnmount(() => {
  stop();
  if (observer) observer.disconnect();
});
</script>

<style scoped>
.grid { position: relative; min-height: 520px;
        background-color: var(--odf-canvas);
        background-image: linear-gradient(var(--odf-canvas-rule) 1px,
                                          transparent 1px);
        touch-action: none; }
.marquee { position: absolute; border: 1px solid var(--odf-accent);
           background: color-mix(in srgb, var(--odf-accent) 10%,
                                 transparent);
           pointer-events: none; z-index: 20; }
.grid.stacked { display: flex; flex-direction: column; gap: 10px;
                padding: 4px; background-image: none; touch-action: auto; }
</style>
