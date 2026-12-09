<template>
  <el-dialog v-model="open" :title="t('lh.ingestTitle')" width="760px"
             :close-on-click-modal="false">
    <el-steps :active="step" finish-status="success" simple class="steps">
      <el-step :title="t('lh.ingestSource')" />
      <el-step :title="t('lh.ingestTarget')" />
      <el-step :title="t('lh.ingestReview')" />
    </el-steps>

    <div v-if="step === 0" class="step-body">
      <el-form label-width="120px" size="small">
        <el-form-item :label="t('lh.sourceDatasource')">
          <el-select v-model="sourceId" filterable style="width: 100%"
                     :aria-label="t('lh.sourceDatasource')"
                     @change="loadSourceTables">
            <el-option v-for="ds in sources" :key="ds.id" :value="ds.id"
                       :label="`${ds.name} (${ds.kind})`" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('lh.sourceTable')">
          <el-select v-model="sourceTable" filterable allow-create
                     style="width: 100%" :aria-label="t('lh.sourceTable')"
                     @change="onSourceTable">
            <el-option v-for="item in sourceTables" :key="tableKey(item)"
                       :value="tableKey(item)"
                       :label="tableKey(item)" />
          </el-select>
        </el-form-item>
      </el-form>
      <el-table v-if="sourceColumns.length" :data="sourceColumns" size="small"
                max-height="220" border>
        <el-table-column prop="name" :label="t('lh.column')" min-width="180" />
        <el-table-column prop="type" :label="t('lh.type')" min-width="160" />
      </el-table>
      <p class="hint">{{ t("lh.ingestSourceHint") }}</p>
    </div>

    <div v-else-if="step === 1" class="step-body">
      <el-form label-width="120px" size="small">
        <el-form-item :label="t('lh.targetDatasource')">
          <el-select v-model="targetId" filterable style="width: 100%"
                     :aria-label="t('lh.targetDatasource')"
                     @change="loadTargetSchemas">
            <el-option v-for="ds in targets" :key="ds.id" :value="ds.id"
                       :label="`${ds.name} (${ds.kind})`" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('lh.targetSchema')">
          <el-select v-model="targetSchema" filterable allow-create
                     style="width: 100%" :aria-label="t('lh.targetSchema')"
                     @change="loadTargetTables">
            <el-option v-for="name in targetSchemas" :key="name" :value="name"
                       :label="name" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('lh.targetTable')">
          <el-select v-model="targetTable" filterable allow-create
                     default-first-option style="width: 100%"
                     :placeholder="t('lh.targetTableHint')"
                     :aria-label="t('lh.targetTable')">
            <el-option v-for="name in targetTables" :key="name" :value="name"
                       :label="name" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('lh.writeMode')">
          <el-radio-group v-model="mode">
            <el-radio-button value="append">{{ t("lh.modeAppend") }}</el-radio-button>
            <el-radio-button value="upsert">{{ t("lh.modeUpsert") }}</el-radio-button>
            <el-radio-button value="cdc">{{ t("lh.modeCdc") }}</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="mode !== 'append'" :label="t('lh.primaryKey')">
          <el-select v-model="primaryKey" multiple filterable allow-create
                     style="width: 100%" :aria-label="t('lh.primaryKey')">
            <el-option v-for="col in sourceColumns" :key="col.name"
                       :value="col.name" :label="col.name" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('lh.createTable')">
          <el-switch v-model="createTable" />
          <span class="hint inline">{{ t("lh.createTableHint") }}</span>
        </el-form-item>
      </el-form>
      <p v-if="formError" class="form-error">{{ formError }}</p>
    </div>

    <div v-else class="step-body">
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item :label="t('lh.sourceTable')">
          {{ sourceLabel }}
        </el-descriptions-item>
        <el-descriptions-item :label="t('lh.targetTable')">
          {{ targetLabel }}
        </el-descriptions-item>
        <el-descriptions-item :label="t('lh.writeMode')">
          {{ mode }}
        </el-descriptions-item>
        <el-descriptions-item :label="t('lh.createTable')">
          {{ createTable ? t("common.yes") : t("common.no") }}
        </el-descriptions-item>
        <el-descriptions-item :label="t('lh.primaryKey')" :span="2">
          {{ primaryKey.length ? primaryKey.join(", ") : "—" }}
        </el-descriptions-item>
      </el-descriptions>
      <el-alert type="info" :closable="false" class="review-alert"
                :title="t('lh.ingestReviewHint')" />
    </div>

    <template #footer>
      <el-button @click="open = false">{{ t("common.cancel") }}</el-button>
      <el-button v-if="step > 0" @click="step -= 1">{{ t("common.back") }}</el-button>
      <el-button v-if="step < 2" type="primary" @click="next">
        {{ t("common.next") }}
      </el-button>
      <el-button v-else type="primary" :loading="creating" @click="create">
        {{ t("lh.createPipeline") }}
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { api, errMsg, getProject } from "../../api";
import { t } from "../../i18n";

const props = defineProps({
  modelValue: Boolean,
  trinoDatasources: { type: Array, default: () => [] },
  defaultDatasourceId: { type: [Number, String], default: null },
  defaultSchema: { type: String, default: "" },
});
const emit = defineEmits(["update:modelValue"]);
const router = useRouter();

const open = computed({
  get: () => props.modelValue,
  set: (value) => emit("update:modelValue", value),
});

const step = ref(0);
const sources = ref([]);
const sourceId = ref(null);
const sourceTables = ref([]);
const sourceTable = ref("");
const sourceColumns = ref([]);
const targetId = ref(null);
const targetSchemas = ref([]);
const targetSchema = ref("");
const targetTable = ref("");
const targetTables = ref([]);
const mode = ref("append");
const primaryKey = ref([]);
const createTable = ref(true);
const creating = ref(false);
const formError = ref("");

const targets = computed(() => props.trinoDatasources);

const sourceLabel = computed(() => {
  const ds = sources.value.find((item) => item.id === sourceId.value);
  return `${ds ? ds.name : "—"} · ${sourceTable.value || "—"}`;
});

const targetLabel = computed(() => {
  const ds = targets.value.find((item) => item.id === targetId.value);
  const table = [targetSchema.value, targetTable.value]
    .filter(Boolean).join(".");
  return `${ds ? ds.name : "—"} · ${table || "—"}`;
});

function tableKey(item) {
  return item.schema ? `${item.schema}.${item.table}` : item.table;
}

function reset() {
  step.value = 0;
  sourceId.value = null;
  sourceTables.value = [];
  sourceTable.value = "";
  sourceColumns.value = [];
  targetId.value = props.defaultDatasourceId || targets.value[0]?.id || null;
  targetSchemas.value = [];
  targetSchema.value = props.defaultSchema || "";
  targetTable.value = "";
  targetTables.value = [];
  mode.value = "append";
  primaryKey.value = [];
  createTable.value = true;
  formError.value = "";
  loadSources();
  if (targetId.value) loadTargetSchemas();
}

async function loadSources() {
  try {
    const rows = await api.get("/datasources");
    sources.value = rows.filter(
      (ds) => !ds.capabilities || ds.capabilities.source);
  } catch (error) {
    ElMessage.error(errMsg(error));
  }
}

async function loadSourceTables() {
  sourceTable.value = "";
  sourceColumns.value = [];
  if (!sourceId.value) return;
  try {
    sourceTables.value = await api.tablesOf(sourceId.value);
  } catch (error) {
    sourceTables.value = [];
    ElMessage.error(errMsg(error));
  }
}

function onSourceTable(name) {
  const found = sourceTables.value.find((item) => tableKey(item) === name);
  sourceColumns.value = found?.columns || [];
  if (!targetTable.value) {
    targetTable.value = name.split(".").pop();
  }
  if (!primaryKey.value.length && sourceColumns.value.length) {
    primaryKey.value = [sourceColumns.value[0].name];
  }
}

async function loadTargetSchemas() {
  targetSchemas.value = [];
  targetTables.value = [];
  if (!targetId.value) return;
  try {
    const result = await api.get(
      `/lakehouse/schemas?datasource_id=${targetId.value}`);
    targetSchemas.value = result.schemas || [];
    if (!targetSchema.value && targetSchemas.value.length) {
      const projectSchema = `odf_p${getProject() || 1}`;
      targetSchema.value = targetSchemas.value.includes(projectSchema)
        ? projectSchema : targetSchemas.value[0];
    }
    await loadTargetTables();
  } catch (error) {
    ElMessage.error(errMsg(error));
  }
}

async function loadTargetTables() {
  targetTables.value = [];
  if (!targetId.value) return;
  try {
    const result = await api.get(
      `/lakehouse/tables?datasource_id=${targetId.value}` +
      (targetSchema.value
        ? `&schema=${encodeURIComponent(targetSchema.value)}` : ""));
    targetTables.value = (result.tables || []).map((item) => item.table);
  } catch (error) {
    targetTables.value = [];
  }
}

function next() {
  formError.value = "";
  if (step.value === 0) {
    if (!sourceId.value || !sourceTable.value) {
      formError.value = t("lh.ingestSourceRequired");
      return;
    }
    step.value = 1;
    return;
  }
  if (!targetId.value || !targetTable.value.trim()) {
    formError.value = t("lh.ingestTargetRequired");
    return;
  }
  if (mode.value !== "append" && !primaryKey.value.length) {
    formError.value = t("lh.ingestKeyRequired");
    return;
  }
  if (targetTables.value.includes(targetTable.value.trim())) {
    createTable.value = false;
  }
  step.value = 2;
}

async function create() {
  creating.value = true;
  try {
    const sinkTable = [targetSchema.value, targetTable.value.trim()]
      .filter(Boolean).join(".");
    const content = {
      nodes: [
        {
          id: "source_1",
          type: "source",
          name: t("lh.ingestSource"),
          position: { x: 120, y: 160 },
          config: {
            datasource_id: Number(sourceId.value),
            table: sourceTable.value,
            pk: primaryKey.value[0] || "",
          },
        },
        {
          id: "sink_1",
          type: "sink",
          name: t("lh.ingestTarget"),
          position: { x: 560, y: 160 },
          config: {
            datasource_id: Number(targetId.value),
            table: sinkTable,
            mode: mode.value,
            pk: primaryKey.value,
            create: createTable.value,
          },
        },
      ],
      edges: [{ from: "source_1", to: "sink_1" }],
      settings: { batch: 1000 },
    };
    const name = `${t("lh.ingestTitle")} · ${sourceTable.value} → ${sinkTable}`;
    const asset = await api.post("/pipelines", {
      project_id: getProject() || 1,
      name,
      content,
    });
    open.value = false;
    ElMessage.success(t("lh.ingestCreated"));
    router.push(`/pipelines/${asset.id}`);
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    creating.value = false;
  }
}

watch(() => props.modelValue, (value) => {
  if (value) reset();
});
</script>

<style scoped>
.steps { margin-bottom: 18px; }
.step-body { min-height: 220px; }
.hint { color: var(--odf-muted); font-size: var(--text-xs); margin: 8px 0 0; }
.hint.inline { margin-left: 10px; }
.form-error { color: var(--odf-red); font-size: var(--text-xs); margin-top: 8px; }
.review-alert { margin-top: 14px; }
</style>
