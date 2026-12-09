<template>
  <div class="spec-view">
    <template v-if="job.engine === 'spark'">
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item :label="t('eng.jobType')">
          {{ typeLabel }}
        </el-descriptions-item>
        <el-descriptions-item :label="t('eng.image')">
          {{ spec.image || t("eng.defaultImage") }}
        </el-descriptions-item>
        <el-descriptions-item :label="t('eng.driver')">
          {{ spec.driver_cores || 1 }} {{ t("eng.cores") }} ·
          {{ spec.driver_memory || "1g" }}
        </el-descriptions-item>
        <el-descriptions-item :label="t('eng.executor')">
          {{ spec.executor_instances || 1 }} {{ t("eng.instances") }} ×
          {{ spec.executor_cores || 1 }} {{ t("eng.cores") }} ·
          {{ spec.executor_memory || "1g" }}
        </el-descriptions-item>
        <el-descriptions-item v-if="spec.spark_version" label="Spark">
          {{ spec.spark_version }}
        </el-descriptions-item>
        <el-descriptions-item v-if="spec.service_account"
                              :label="t('eng.serviceAccount')">
          {{ spec.service_account }}
        </el-descriptions-item>
        <el-descriptions-item v-if="spec.main_class"
                              :label="t('eng.mainClass')">
          {{ spec.main_class }}
        </el-descriptions-item>
        <el-descriptions-item v-if="showPackage"
                              :label="t('eng.packagePath')" :span="2">
          <span class="mono">{{ spec.main_application_file }}</span>
        </el-descriptions-item>
      </el-descriptions>

      <template v-if="spec.code">
        <div class="section-title">{{ t("eng.code") }}</div>
        <code-editor :model-value="spec.code" :language="codeLanguage"
                     :readonly="true" min-height="180px"
                     :label="t('eng.code')" />
      </template>

      <template v-if="confRows.length">
        <div class="section-title">{{ t("eng.sparkConf") }}</div>
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item v-for="row in confRows" :key="row.key"
                                :label="row.key">
            <span class="mono">{{ row.value }}</span>
          </el-descriptions-item>
        </el-descriptions>
      </template>
    </template>

    <template v-else>
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item :label="t('eng.execMode')">
          {{ spec.attached ? t("eng.attached") : t("eng.detached") }}
        </el-descriptions-item>
        <el-descriptions-item :label="t('eng.engine')">Flink</el-descriptions-item>
      </el-descriptions>
      <div class="section-title">SQL</div>
      <code-editor :model-value="spec.statement || ''" language="sql"
                   :readonly="true" min-height="180px" label="SQL" />
    </template>

    <el-collapse class="raw">
      <el-collapse-item :title="t('eng.rawSpec')" name="raw">
        <json-view :value="spec" />
      </el-collapse-item>
    </el-collapse>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { t } from "../../i18n";
import CodeEditor from "../ui/CodeEditor.vue";
import JsonView from "../JsonView.vue";

const props = defineProps({
  job: { type: Object, default: () => ({}) },
});

const spec = computed(() => props.job.spec || {});
const codeLanguage = computed(() => {
  const language = spec.value.language || "sql";
  return language === "python" ? "python" : "sql";
});
const typeLabel = computed(() => {
  const language = spec.value.language || "";
  if (language === "python") return t("eng.typePython");
  if (language === "jar") return t("eng.typeJar");
  if (language === "sql") return t("eng.typeSql");
  return spec.value.code ? t("eng.typeSql") : t("eng.typeJar");
});
const showPackage = computed(() => Boolean(spec.value.main_application_file)
  && !spec.value.code);
const confRows = computed(() => Object.entries(spec.value.spark_conf || {})
  .map(([key, value]) => ({ key, value })));
</script>

<style scoped>
.section-title {
  margin: 16px 0 8px;
  font-size: var(--text-sm);
  font-weight: 600;
}
.mono { font-family: ui-monospace, monospace; }
.raw { margin-top: 16px; }
.raw :deep(.el-collapse-item__header) {
  color: var(--odf-muted);
  font-size: var(--text-sm);
}
</style>
