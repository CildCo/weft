<template>
  <div class="spark-fields">
    <el-form label-width="96px" size="small">
      <el-form-item :label="t('eng.jobType')">
        <el-radio-group v-model="language" @change="emit('update')">
          <el-radio-button value="sql">{{ t("eng.typeSql") }}</el-radio-button>
          <el-radio-button value="python">{{ t("eng.typePython") }}</el-radio-button>
          <el-radio-button value="jar">{{ t("eng.typeJar") }}</el-radio-button>
        </el-radio-group>
      </el-form-item>

      <el-form-item v-if="language !== 'jar'" :label="t('eng.code')">
        <div class="code-wrap">
          <template v-if="compact">
            <pre class="code-preview">{{ codePreview }}</pre>
            <el-button size="small" @click="openCode">
              {{ t("eng.editCode") }}
            </el-button>
          </template>
          <code-editor v-else :model-value="cfg.code || ''" :language="language"
                       :min-height="minHeight" :label="t('eng.code')"
                       @update:model-value="setCode" />
          <div class="hint">{{ t("eng.codeHint") }}</div>
        </div>
      </el-form-item>

      <template v-else>
        <el-form-item :label="t('eng.packagePath')">
          <el-input v-model="cfg.main_application_file"
                    placeholder="s3://bucket/app.jar"
                    @input="emit('update')" />
          <div class="hint">{{ t("eng.packageHint") }}</div>
        </el-form-item>
        <el-form-item :label="t('eng.mainClass')">
          <el-input v-model="cfg.main_class"
                    :placeholder="t('eng.mainClassPlaceholder')"
                    @input="emit('update')" />
        </el-form-item>
      </template>

      <el-form-item :label="t('eng.resources')">
        <div class="resources">
          <div class="presets">
            <el-button v-for="preset in PRESETS" :key="preset.key" size="small"
                       :type="activePreset === preset.key ? 'primary' : ''"
                       @click="applyPreset(preset)">
              {{ t(preset.label) }}
            </el-button>
            <span class="hint">{{ t("eng.presetHint") }}</span>
          </div>
          <div class="resource-row">
            <span class="resource-label">{{ t("eng.driver") }}</span>
            <el-input-number v-model="cfg.driver_cores" :min="1" :max="32"
                             controls-position="right" style="width: 96px"
                             @change="emit('update')" />
            <span class="unit">{{ t("eng.cores") }}</span>
            <el-input v-model="cfg.driver_memory" style="width: 96px"
                      placeholder="1g" @input="emit('update')" />
          </div>
          <div class="resource-row">
            <span class="resource-label">{{ t("eng.executor") }}</span>
            <el-input-number v-model="cfg.executor_instances" :min="1" :max="100"
                             controls-position="right" style="width: 96px"
                             @change="emit('update')" />
            <span class="unit">{{ t("eng.instances") }}</span>
            <el-input-number v-model="cfg.executor_cores" :min="1" :max="32"
                             controls-position="right" style="width: 96px"
                             @change="emit('update')" />
            <span class="unit">{{ t("eng.cores") }}</span>
            <el-input v-model="cfg.executor_memory" style="width: 96px"
                      placeholder="1g" @input="emit('update')" />
          </div>
        </div>
      </el-form-item>

      <el-collapse v-model="advancedOpen" class="advanced">
        <el-collapse-item :title="t('eng.advanced')" name="advanced">
          <el-form-item :label="t('eng.image')">
            <el-input v-model="cfg.image" :placeholder="defaultImage"
                      @input="emit('update')" />
          </el-form-item>
          <el-form-item :label="t('eng.sparkVersion')">
            <el-input v-model="cfg.spark_version" placeholder="3.5.1"
                      @input="emit('update')" />
          </el-form-item>
          <el-form-item :label="t('eng.serviceAccount')">
            <el-input v-model="cfg.service_account"
                      placeholder="spark-operator-spark"
                      @input="emit('update')" />
          </el-form-item>
          <el-form-item :label="t('eng.args')">
            <el-input v-model="argsText" :placeholder="t('eng.argsPlaceholder')"
                      @change="setArgs" />
          </el-form-item>
          <el-form-item :label="t('eng.sparkConf')">
            <property-editor :model-value="cfg.spark_conf || {}"
                             :suggestions="CONF_SUGGESTIONS"
                             @update:model-value="setConf" />
          </el-form-item>
        </el-collapse-item>
      </el-collapse>
    </el-form>

    <el-dialog v-if="compact" v-model="codeOpen" :title="t('eng.editCode')"
               width="min(860px, 94vw)" top="6vh" append-to-body>
      <code-editor v-model="codeDraft" :language="language"
                   min-height="380px" :label="t('eng.code')" />
      <template #footer>
        <el-button @click="codeOpen = false">{{ t("eng.cancel") }}</el-button>
        <el-button type="primary" @click="applyCode">
          {{ t("eng.apply") }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { t } from "../../i18n";
import CodeEditor from "../ui/CodeEditor.vue";
import PropertyEditor from "../PropertyEditor.vue";

const props = defineProps({
  modelValue: { type: Object, default: () => ({}) },
  defaultImage: { type: String, default: "apache/spark:3.5.1" },
  minHeight: { type: String, default: "220px" },
  compact: { type: Boolean, default: false },
});
const emit = defineEmits(["update"]);

const cfg = computed(() => props.modelValue);
const advancedOpen = ref([]);
const codeOpen = ref(false);
const codeDraft = ref("");
const argsText = ref((props.modelValue.args || []).join(" "));

const PRESETS = [
  { key: "small", label: "eng.presetSmall", driver_cores: 1,
    driver_memory: "1g", executor_cores: 1, executor_instances: 1,
    executor_memory: "1g" },
  { key: "medium", label: "eng.presetMedium", driver_cores: 1,
    driver_memory: "2g", executor_cores: 2, executor_instances: 2,
    executor_memory: "2g" },
  { key: "large", label: "eng.presetLarge", driver_cores: 2,
    driver_memory: "4g", executor_cores: 4, executor_instances: 4,
    executor_memory: "4g" },
];
const CONF_SUGGESTIONS = [
  { key: "spark.sql.shuffle.partitions", value: "200" },
  { key: "spark.sql.adaptive.enabled", value: "true" },
  { key: "spark.serializer",
    value: "org.apache.spark.serializer.KryoSerializer" },
];

const language = computed({
  get() {
    if (cfg.value.language) return cfg.value.language;
    return cfg.value.main_application_file ? "jar" : "sql";
  },
  set(value) {
    cfg.value.language = value;
  },
});

const activePreset = computed(() => {
  const found = PRESETS.find((preset) => preset.executor_instances
    === cfg.value.executor_instances
    && preset.executor_cores === cfg.value.executor_cores
    && preset.executor_memory === cfg.value.executor_memory);
  return found ? found.key : "";
});

const codePreview = computed(() => {
  const text = (cfg.value.code || "").trim();
  if (!text) return t("eng.codeEmpty");
  const lines = text.split("\n");
  const preview = lines.slice(0, 5).join("\n");
  return lines.length > 5 ? preview + "\n…" : preview;
});

function openCode() {
  codeDraft.value = cfg.value.code || "";
  codeOpen.value = true;
}

function applyCode() {
  cfg.value.code = codeDraft.value;
  codeOpen.value = false;
  emit("update");
}

const confKey = computed(() => JSON.stringify(cfg.value.spark_conf || {}));

function setCode(value) {
  cfg.value.code = value;
  emit("update");
}

function setArgs(value) {
  cfg.value.args = value.split(/\s+/).filter(Boolean);
  emit("update");
}

function setConf(value) {
  cfg.value.spark_conf = value;
  emit("update");
}

function applyPreset(preset) {
  for (const key of ["driver_cores", "driver_memory", "executor_cores",
                     "executor_instances", "executor_memory"]) {
    cfg.value[key] = preset[key];
  }
  emit("update");
}
</script>

<style scoped>
.code-wrap { width: 100%; }
.code-preview {
  margin: 0 0 6px;
  padding: 6px;
  max-height: 120px;
  overflow: auto;
  border: 1px solid var(--odf-rule-soft);
  background: var(--odf-surface);
  font-family: ui-monospace, monospace;
  font-size: var(--text-xs);
  white-space: pre-wrap;
}
.code-wrap :deep(.hint), .hint {
  color: var(--odf-muted);
  font-size: var(--text-xs);
  margin-top: 4px;
}
.resources { width: 100%; }
.presets {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}
.presets :deep(.el-button) { margin-left: 0; }
.resource-row {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
  flex-wrap: wrap;
}
.resource-label {
  width: 58px;
  color: var(--odf-muted);
  font-size: var(--text-sm);
}
.unit { color: var(--odf-muted); font-size: var(--text-xs); }
.advanced { margin-left: 0; border-top: 1px solid var(--odf-rule-soft); }
.advanced :deep(.el-collapse-item__header) {
  font-size: var(--text-sm);
  color: var(--odf-muted);
}
</style>
