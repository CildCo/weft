<template>
  <div ref="host" class="chart"></div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import * as echarts from "echarts";
import { currentDark } from "../../theme";

const props = defineProps({ option: { type: Object, required: true },
                            geoJson: { type: Object, default: null },
                            geoName: { type: String, default: '' } });
const emit = defineEmits(["click"]);
const host = ref(null);
let chart = null;
let observer = null;

function optionForTheme() {
  const option = { ...props.option };
  if (currentDark()) option.backgroundColor = "transparent";
  return option;
}

function initChart() {
  if (!host.value) return;
  if (props.geoJson && props.geoName) {
    echarts.registerMap(props.geoName, props.geoJson);
  }
  if (chart) chart.dispose();
  chart = echarts.init(host.value, currentDark() ? "dark" : null);
  chart.setOption(optionForTheme());
  chart.on("click", (p) => emit("click", p));
}

function onThemeChange() {
  initChart();
}

onMounted(() => {
  initChart();
  observer = new ResizeObserver(() => chart && chart.resize());
  observer.observe(host.value);
  window.addEventListener("odf-theme", onThemeChange);
});
watch(() => props.option, () => chart && chart.setOption(
  optionForTheme(), true), { deep: true });
watch(() => props.geoJson, (geo) => {
  if (chart && geo && props.geoName) {
    echarts.registerMap(props.geoName, geo);
    chart.setOption(optionForTheme(), true);
  }
}, { deep: true });
onBeforeUnmount(() => {
  window.removeEventListener("odf-theme", onThemeChange);
  if (observer) observer.disconnect();
  if (chart) chart.dispose();
});
</script>

<style scoped>
.chart { width: 100%; height: 100%; min-height: 80px; }
</style>
