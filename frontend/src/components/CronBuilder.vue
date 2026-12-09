<template>
  <div class="cron-builder">
    <el-radio-group v-model="preset" size="small" @change="applyPreset">
      <el-radio-button value="minute">{{ t("cron.everyMinute") }}</el-radio-button>
      <el-radio-button value="hourly">{{ t("cron.hourly") }}</el-radio-button>
      <el-radio-button value="daily">{{ t("cron.daily") }}</el-radio-button>
      <el-radio-button value="weekly">{{ t("cron.weekly") }}</el-radio-button>
      <el-radio-button value="monthly">{{ t("cron.monthly") }}</el-radio-button>
      <el-radio-button value="custom">{{ t("cron.custom") }}</el-radio-button>
    </el-radio-group>

    <div v-if="preset !== 'minute' && preset !== 'custom'" class="row">
      <template v-if="preset !== 'hourly'">
        <span class="label">{{ t("cron.time") }}</span>
        <el-time-picker v-model="time" format="HH:mm" value-format="HH:mm"
                        style="width: 110px" @change="sync" />
      </template>
      <template v-if="preset === 'hourly'">
        <span class="label">{{ t("cron.minute") }}</span>
        <el-input-number v-model="minute" :min="0" :max="59"
                         @change="sync" />
      </template>
      <template v-if="preset === 'weekly'">
        <span class="label">{{ t("cron.weekday") }}</span>
        <el-select v-model="weekday" style="width: 96px" @change="sync">
          <el-option v-for="(day, index) in weekdays" :key="index"
                     :value="index" :label="day" />
        </el-select>
      </template>
      <template v-if="preset === 'monthly'">
        <span class="label">{{ t("cron.day") }}</span>
        <el-input-number v-model="day" :min="1" :max="31" @change="sync" />
      </template>
    </div>

    <el-input v-model="raw" size="small" class="raw"
              :placeholder="t('cron.placeholder')"
              @update:model-value="onRaw">
      <template #prepend>Cron</template>
    </el-input>
    <div class="hint">{{ t("cron.hint") }}</div>

    <div class="preview">
      <div class="preview-head">{{ t("cron.nextRuns") }}</div>
      <ul v-if="runs.length">
        <li v-for="(run, index) in runs" :key="index">{{ run }}</li>
      </ul>
      <div v-else class="muted">{{ error || t("cron.waiting") }}</div>
    </div>
  </div>
</template>

<script setup>
import { onBeforeUnmount, ref, watch } from "vue";
import { api } from "../api";
import { t } from "../i18n";

const props = defineProps({
  modelValue: { type: String, default: "" },
});
const emit = defineEmits(["update:modelValue"]);

const weekdays = [
  t("cron.mon"), t("cron.tue"), t("cron.wed"), t("cron.thu"),
  t("cron.fri"), t("cron.sat"), t("cron.sun"),
];
const preset = ref("custom");
const minute = ref(0);
const hour = ref(8);
const time = ref("08:00");
const day = ref(1);
const weekday = ref(0);
const raw = ref("");
const runs = ref([]);
const error = ref("");
let timer = null;
let previewTimer = null;

function detect(value) {
  const parts = String(value || "").trim().split(/\s+/);
  if (parts.length !== 6) return "custom";
  const [second, min, hr, dom, , dow] = parts;
  if (second !== "0") return "custom";
  if (hr === "*" && dom === "*" && dow === "*") {
    return min === "*" ? "minute" : "hourly";
  }
  if (dom === "*" && dow === "*") return "daily";
  if (dom === "*" && dow !== "*") return "weekly";
  if (dom !== "*" && dow === "*") return "monthly";
  return "custom";
}

function hydrate(value) {
  raw.value = value || "";
  preset.value = detect(value);
  const parts = String(value || "").trim().split(/\s+/);
  if (parts.length !== 6) return;
  const [second, min, hr, dom, , dow] = parts;
  if (/^\d+$/.test(min)) minute.value = Number(min);
  if (/^\d+$/.test(hr)) {
    hour.value = Number(hr);
    time.value = `${String(hr).padStart(2, "0")}:`
      + `${String(/^\d+$/.test(min) ? min : 0).padStart(2, "0")}`;
  }
  if (/^\d+$/.test(dom)) day.value = Number(dom);
  if (/^\d+$/.test(dow)) weekday.value = Number(dow);
}

function applyPreset() {
  if (preset.value === "custom") return;
  let min = 0;
  let hr = 8;
  if (preset.value !== "minute") {
    const [h, m] = String(time.value || "08:00").split(":");
    hr = Number(h || 8);
    min = Number(m || 0);
  }
  if (preset.value === "hourly") min = minute.value;
  if (preset.value === "minute") {
    raw.value = "0 * * * * *";
  } else if (preset.value === "hourly") {
    raw.value = `0 ${min} * * * *`;
  } else if (preset.value === "daily") {
    raw.value = `0 ${min} ${hr} * * *`;
  } else if (preset.value === "weekly") {
    raw.value = `0 ${min} ${hr} * * ${weekday.value}`;
  } else if (preset.value === "monthly") {
    raw.value = `0 ${min} ${hr} ${day.value} * *`;
  }
  sync();
}

function sync() {
  emit("update:modelValue", raw.value);
}

function onRaw(value) {
  preset.value = detect(value);
  if (preset.value !== "custom") hydrateFields(value);
  sync();
}

function hydrateFields(value) {
  const parts = String(value || "").trim().split(/\s+/);
  if (parts.length !== 6) return;
  const [, min, hr, dom, , dow] = parts;
  if (/^\d+$/.test(min)) minute.value = Number(min);
  if (/^\d+$/.test(hr)) {
    hour.value = Number(hr);
    time.value = `${String(hr).padStart(2, "0")}:`
      + `${String(/^\d+$/.test(min) ? min : 0).padStart(2, "0")}`;
  }
  if (/^\d+$/.test(dom)) day.value = Number(dom);
  if (/^\d+$/.test(dow)) weekday.value = Number(dow);
}

async function loadPreview() {
  const cron = raw.value.trim();
  runs.value = [];
  error.value = "";
  if (cron.split(/\s+/).length !== 6) {
    error.value = t("cron.invalid");
    return;
  }
  try {
    const response = await api.post("/ops/schedule-preview",
                                    { cron, count: 5 });
    runs.value = (response.runs || []).map(
      (iso) => new Date(iso).toLocaleString());
  } catch (e) {
    error.value = e?.message || t("cron.invalid");
  }
}

watch(raw, () => {
  if (timer) clearTimeout(timer);
  timer = setTimeout(() => emit("update:modelValue", raw.value), 200);
  if (previewTimer) clearTimeout(previewTimer);
  previewTimer = setTimeout(loadPreview, 450);
});

watch(() => props.modelValue, (value) => {
  if (value !== raw.value) hydrate(value);
}, { immediate: true });

onBeforeUnmount(() => {
  if (timer) clearTimeout(timer);
  if (previewTimer) clearTimeout(previewTimer);
});
</script>

<style scoped>
.cron-builder { display: flex; flex-direction: column; gap: 10px; }
.row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.label { color: var(--odf-muted); font-size: var(--text-xs); }
.raw { margin-top: 2px; }
.preview { border: 1px solid var(--odf-rule-soft);
           border-radius: 8px; padding: 8px 12px; }
.preview-head { font-weight: 600; font-size: var(--text-xs); margin-bottom: 4px; }
.preview ul { margin: 0; padding-left: 18px; font-size: var(--text-xs);
              color: var(--odf-ink); }
.muted { color: var(--odf-muted); font-size: var(--text-xs); }
</style>
