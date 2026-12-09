<template>
  <el-form label-width="96px" size="small" class="chart-config">
    <form-section v-for="section in sections" :key="section.key"
                  :title="t(sectionTitle(section))"
                  :default-open="section.key !== 'layout'">
      <template v-for="field in visibleFields(section)" :key="field.kind + (field.key || '')">
        <el-form-item v-if="field.kind === 'filters'"
                      :label="t('dedit.filter')">
          <div class="filter-list">
            <div v-for="(f, i) in widget.filters || []" :key="i"
                 class="filter-row">
              <el-select v-model="f.column" size="small" filterable
                         allow-create :placeholder="t('dedit.column')"
                         style="width: 92px">
                <el-option v-for="c in filterColumns" :key="c" :value="c"
                           :label="c" />
              </el-select>
              <el-select v-model="f.op" size="small" style="width: 80px">
                <el-option v-for="op in ops" :key="op" :value="op"
                           :label="op" />
              </el-select>
              <el-select v-model="f.param" size="small"
                         :placeholder="t('dedit.param')" style="width: 82px">
                <el-option v-for="p in params" :key="p.name" :value="p.name"
                           :label="p.name" />
              </el-select>
              <el-button link type="danger" size="small"
                         :aria-label="t('common.remove')"
                         @click="$emit('remove-filter', i)">×</el-button>
            </div>
            <el-button link size="small" :disabled="!params.length"
                       @click="$emit('add-filter')">
              {{ t("dedit.addCondition") }}
            </el-button>
          </div>
        </el-form-item>

        <el-form-item v-else-if="field.kind === 'emit'"
                      :label="t('dedit.clickLinkage')">
          <div v-if="widget.emit" class="filter-row">
            <el-select v-model="widget.emit.param" size="small"
                       :placeholder="t('dedit.param')" style="width: 90px">
              <el-option v-for="p in params" :key="p.name" :value="p.name"
                         :label="p.name" />
            </el-select>
            <el-select v-if="isChart" :model-value="widget.dimension"
                       size="small" disabled style="width: 90px">
              <el-option :value="widget.dimension"
                         :label="widget.dimension" />
            </el-select>
            <el-select v-else v-model="widget.emit.from" size="small"
                       filterable allow-create :placeholder="t('dedit.column')"
                       style="width: 90px">
              <el-option v-for="c in filterColumns" :key="c" :value="c"
                         :label="c" />
            </el-select>
            <el-button link type="danger" size="small"
                       :aria-label="t('common.remove')"
                       @click="widget.emit = null">×</el-button>
          </div>
          <el-button v-else link size="small" :disabled="!params.length"
                     @click="$emit('enable-emit')">
            {{ t("dedit.enable") }}
          </el-button>
        </el-form-item>

        <el-form-item v-else-if="field.kind === 'interaction'"
                      :label="t('dedit.clickBehavior')">
          <el-select :model-value="widget.interaction?.type || 'filter'"
                     style="width: 100%"
                     @update:model-value="$emit('set-interaction', $event)">
            <el-option value="filter" :label="t('dedit.behaviorFilter')" />
            <el-option value="navigate" :label="t('dedit.behaviorNavigate')" />
            <el-option value="url" :label="t('dedit.behaviorUrl')" />
          </el-select>
          <el-input v-if="widget.interaction"
                    v-model="widget.interaction.url" size="small"
                    style="margin-top: 6px"
                    :placeholder="t('dedit.behaviorUrlHint')" />
        </el-form-item>

        <el-form-item v-else-if="field.kind === 'map-upload'"
                      :label="t('dedit.mapData')">
          <el-upload :auto-upload="false" :show-file-list="false"
                     accept=".json,application/json"
                     :on-change="$emit('upload-map', $event)">
            <el-button size="small">{{ t("dedit.mapUpload") }}</el-button>
          </el-upload>
          <span class="map-hint">
            {{ widget.geo_json?.features?.length || 0 }}
            {{ t("dedit.mapFeatures") }}
          </span>
        </el-form-item>

        <el-form-item v-else-if="field.kind === 'layout'"
                      :label="t('dedit.layout')">
          <div class="layout">
            <el-input-number :model-value="widget.x" :min="0"
                             :max="columns - 1"
                             @update:model-value="widget.x = $event" />
            <el-input-number :model-value="widget.y" :min="0"
                             @update:model-value="widget.y = $event" />
            <el-input-number :model-value="widget.w" :min="1"
                             :max="columns"
                             @update:model-value="widget.w = $event" />
            <el-input-number :model-value="widget.h" :min="1"
                             @update:model-value="widget.h = $event" />
          </div>
        </el-form-item>

        <el-form-item v-else-if="field.kind === 'switch'"
                      :label="t(field.label)">
          <el-switch :model-value="read(widget, field.key)"
                     @update:model-value="write(widget, field.key, $event)" />
        </el-form-item>

        <el-form-item v-else-if="field.kind === 'number'"
                      :label="t(field.label)">
          <el-input-number :model-value="read(widget, field.key)"
                           :min="field.min" :max="field.max"
                           @update:model-value="write(widget, field.key, $event)" />
        </el-form-item>

        <el-form-item v-else-if="field.kind === 'textarea'"
                      :label="t(field.label)">
          <el-input :model-value="read(widget, field.key)" type="textarea"
                    :rows="field.rows || 4"
                    @update:model-value="write(widget, field.key, $event)" />
        </el-form-item>

        <el-form-item v-else-if="field.kind === 'select'"
                      :label="t(field.label)">
          <el-select :model-value="read(widget, field.key)"
                     :filterable="field.filterable"
                     :clearable="field.clearable"
                     :placeholder="field.placeholder
                       ? t(field.placeholder) : undefined"
                     style="width: 100%"
                     @update:model-value="onSelect(field, $event)">
            <el-option v-for="opt in optionList(field)" :key="optionValue(field, opt)"
                       :value="optionValue(field, opt)"
                       :label="optionLabel(field, opt)" />
          </el-select>
        </el-form-item>

        <el-form-item v-else :label="t(field.label)">
          <el-input :model-value="read(widget, field.key)"
                    :placeholder="field.placeholder"
                    @update:model-value="write(widget, field.key, $event)" />
        </el-form-item>
      </template>
    </form-section>
  </el-form>
</template>

<script setup>
import { computed } from "vue";
import { t } from "../../i18n";
import { chartSections, NUMBER_FORMAT_OPTIONS, PALETTE_OPTIONS }
  from "./chartSchema";
import FormSection from "../../components/ui/FormSection.vue";

const props = defineProps({
  widget: { type: Object, required: true },
  columns: { type: Number, default: 12 },
  params: { type: Array, default: () => [] },
  metrics: { type: Array, default: () => [] },
  datasets: { type: Array, default: () => [] },
  dims: { type: Array, default: () => [] },
  filterColumns: { type: Array, default: () => [] },
  ops: { type: Array, default: () => [] },
  valueOptions: { type: Array, default: () => [] },
  isChart: Boolean,
});
const emit = defineEmits([
  "metric-change", "dimension-change", "dataset-change",
  "table-metric-change", "add-filter", "remove-filter",
  "enable-emit", "set-interaction", "upload-map",
]);

const sections = computed(() => chartSections(props.widget.type));

function sectionTitle(section) {
  return `section.${section.key}`;
}

function visibleFields(section) {
  return (section.fields || []).filter(
    (field) => !field.when || read(props.widget, field.when));
}

function read(object, path) {
  return String(path).split(".").reduce(
    (value, key) => (value === null || value === undefined
      ? undefined : value[key]), object);
}

function write(object, path, value) {
  const parts = String(path).split(".");
  let target = object;
  for (let i = 0; i < parts.length - 1; i += 1) {
    const key = parts[i];
    if (!target[key] || typeof target[key] !== "object") target[key] = {};
    target = target[key];
  }
  target[parts[parts.length - 1]] = value;
}

function optionList(field) {
  if (field.options === "metrics") return props.metrics;
  if (field.options === "datasets") return props.datasets;
  if (field.options === "dims") return props.dims;
  if (field.options === "values") return props.valueOptions;
  if (field.options === "palettes") return PALETTE_OPTIONS;
  if (field.options === "numberFormats") return NUMBER_FORMAT_OPTIONS;
  return [];
}

function optionValue(field, option) {
  return typeof option === "object" ? option[field.valueKey] : option;
}

function optionLabel(field, option) {
  if (typeof option !== "object") return option;
  return String(option[field.labelKey] ?? "");
}

function onSelect(field, value) {
  write(props.widget, field.key, value);
  if (field.change === "metric") emit("metric-change");
  if (field.change === "dimension") emit("dimension-change");
  if (field.change === "dataset") emit("dataset-change");
  if (field.change === "table-metric") emit("table-metric-change");
}
</script>

<style scoped>
.chart-config :deep(.el-divider) { margin: 10px 0; }
.filter-list { width: 100%; }
.filter-row { display: flex; gap: 3px; align-items: center;
              margin-bottom: 4px; flex-wrap: wrap; }
.layout { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; }
.map-hint { margin-left: 8px; color: var(--odf-muted);
            font-size: var(--text-xs); }
</style>
