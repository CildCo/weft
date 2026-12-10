<template>
  <list-page bare name="engines">
    <page-header icon="engine" :title="t('menu.engines')"
                 :intro="t('eng.intro')">
      <template #actions>
        <el-button size="small" @click="showProfile">
          {{ t("eng.engineConfig") }}
        </el-button>
        <el-button v-if="canEdit" size="small" @click="openSql">
          {{ t("eng.runSql") }}
        </el-button>
        <el-button v-if="canEdit" size="small" type="primary"
                   @click="openSubmit">{{ t("eng.submitJob") }}</el-button>
      </template>
    </page-header>
    <filter-bar>
      <el-select v-model="status" clearable
                 :aria-label="t('eng.allStatus')"
                 :placeholder="t('eng.allStatus')" style="width: 150px"
                 @change="load">
        <el-option value="pending" :label="t('eng.pending')" />
        <el-option value="running" :label="t('eng.running')" />
        <el-option value="succeeded" :label="t('eng.succeeded')" />
        <el-option value="failed" :label="t('eng.failed')" />
        <el-option value="cancelled" :label="t('eng.cancelled')" />
      </el-select>
      <el-select v-model="engine" clearable
                 :aria-label="t('eng.allEngines')"
                 :placeholder="t('eng.allEngines')" style="width: 140px"
                 @change="load">
        <el-option value="spark" label="Spark" />
        <el-option value="flink" label="Flink" />
      </el-select>
      <template #actions>
        <el-button size="small" :loading="loading" @click="load">
          {{ t("eng.refresh") }}
        </el-button>
      </template>
    </filter-bar>

    <section-card flush>
      <el-table :data="rows" size="small" v-loading="loading"
                @row-click="showDetail" row-class-name="clickable">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column :label="t('eng.job')" min-width="230">
          <template #default="{ row }">
            <span class="entity-cell">
              <entity-icon type="job" :size="20" />
              <b>{{ row.name }}</b>
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="engine" :label="t('eng.engine')" width="90" />
        <el-table-column :label="t('eng.status')" width="120">
          <template #default="{ row }">
            <status-dot :status="row.status" :label="statusLabel(row.status)" />
          </template>
        </el-table-column>
        <el-table-column prop="attempts" :label="t('eng.attempts')" width="80" />
        <el-table-column prop="submitted_by" :label="t('eng.submittedBy')" width="120" />
        <el-table-column :label="t('eng.createdAt')" width="200">
          <template #default="{ row }">{{ fmtDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column class-name="actions-cell" :label="t('eng.actions')" width="150" fixed="right">
          <template #default="{ row }">
            <el-button link @click.stop="showDetail(row)">
              {{ t("eng.details") }}
            </el-button>
            <span @click.stop>
              <action-menu :items="rowActions(row)"
                           @command="onRowCommand(row, $event)" />
            </span>
          </template>
        </el-table-column>
      </el-table>
      <table-pager :page="page" :page-size="pageSize" :total="total"
                   @update:page="setPage"
                   @update:page-size="setPageSize" />
      <empty-state v-if="!loading && !rows.length" :title="t('eng.empty')"
                   :description="t('eng.intro')" />
    </section-card>

    <el-dialog v-model="submitOpen" :title="t('eng.submitDialogTitle')"
               width="780px" top="4vh" class="job-dialog">
      <el-form label-width="96px">
        <el-form-item :label="t('eng.engine')">
          <el-radio-group v-model="form.engine">
            <el-radio value="spark">Spark</el-radio>
            <el-radio value="flink">Flink SQL</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item :label="t('eng.jobName')">
          <el-input v-model="form.name" :placeholder="t('eng.namePlaceholder')" />
        </el-form-item>
        <spark-config-fields v-if="form.engine === 'spark'" :key="formKey"
                             :model-value="form.spec"
                             :default-image="defaultImage" />
        <template v-else>
          <el-form-item label="SQL">
            <el-input v-model="form.statement" type="textarea" :rows="8" />
          </el-form-item>
          <el-form-item :label="t('eng.execMode')">
            <el-switch v-model="form.attached" :active-text="t('eng.attached')"
                       :inactive-text="t('eng.detached')" />
          </el-form-item>
        </template>
      </el-form>
      <template #footer>
        <el-button @click="submitOpen = false">{{ t("eng.cancel") }}</el-button>
        <el-button type="primary" :loading="submitting" @click="submit">
          {{ t("eng.submit") }}
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="sqlOpen" title="Flink SQL" width="680px">
      <sql-editor v-model="sql.statement" class="sql-block" />
      <div v-if="sql.result" class="sql-result">
        <result-table v-if="sqlRows" :rows="sqlRows" :height="240"
                      :empty-text="t('eng.result')" />
        <json-view :value="sql.result" style="margin-top: 8px" />
      </div>
      <template #footer>
        <el-button @click="sqlOpen = false">{{ t("eng.close") }}</el-button>
        <el-button type="primary" :loading="sql.running" @click="runSql">
          {{ t("eng.execute") }}
        </el-button>
      </template>
    </el-dialog>

    <el-drawer v-model="profileOpen" :title="t('eng.engineConfig')" size="560px">
      <el-descriptions :column="1" border>
        <el-descriptions-item :label="t('eng.lakehouse')">
          {{ profile.lakehouse_enabled ? t("eng.enabled") : t("eng.disabled") }}
        </el-descriptions-item>
        <el-descriptions-item :label="t('eng.catalog')">
          {{ profile.lakehouse_catalog || "-" }}
        </el-descriptions-item>
        <el-descriptions-item :label="t('eng.defaultImage')">
          {{ (profile.spark && profile.spark.image) || "-" }}
        </el-descriptions-item>
        <el-descriptions-item :label="t('eng.sqlGateway')">
          {{ profile.flink && profile.flink.sql_gateway ? t("eng.configured") : t("eng.notConfigured") }}
        </el-descriptions-item>
        <el-descriptions-item label="Flink REST">
          {{ profile.flink && profile.flink.rest ? t("eng.configured") : t("eng.notConfigured") }}
        </el-descriptions-item>
      </el-descriptions>
      <h4>{{ t("eng.defaultSparkConf") }}</h4>
      <el-descriptions v-if="confEntries.length" :column="1" border
                       size="small">
        <el-descriptions-item v-for="[key, value] in confEntries" :key="key"
                              :label="key">
          <span class="mono">{{ value }}</span>
        </el-descriptions-item>
      </el-descriptions>
      <empty-state v-else :title="t('eng.noDefaultConf')"
                   :description="t('eng.noDefaultConfHint')" />
      <div class="hint block">{{ t("eng.confMasked") }}</div>
      <el-collapse class="raw">
        <el-collapse-item :title="t('eng.rawConf')" name="raw">
          <json-view :value="(profile.spark && profile.spark.spark_conf) || {}" />
        </el-collapse-item>
      </el-collapse>
    </el-drawer>

    <el-drawer v-model="drawer" :title="current.name || t('eng.jobDetail')"
               size="640px">
      <el-tabs v-model="detailTab">
        <el-tab-pane :label="t('eng.overview')" name="overview">
          <el-descriptions :column="1" border>
            <el-descriptions-item label="ID">{{ current.id }}</el-descriptions-item>
            <el-descriptions-item :label="t('eng.engine')">{{ current.engine }}</el-descriptions-item>
            <el-descriptions-item :label="t('eng.status')">
              <status-dot :status="current.status"
                          :label="statusLabel(current.status)" />
            </el-descriptions-item>
            <el-descriptions-item :label="t('eng.externalId')">{{ current.external_id || "-" }}</el-descriptions-item>
            <el-descriptions-item :label="t('eng.started')">{{ current.started_at || "-" }}</el-descriptions-item>
            <el-descriptions-item :label="t('eng.finished')">{{ current.finished_at ? fmtDate(current.finished_at) : "-" }}</el-descriptions-item>
          </el-descriptions>
          <el-alert v-if="current.error" :title="t('eng.error')"
                    :description="current.error" type="error"
                    :closable="false" style="margin-top: 12px" />
        </el-tab-pane>
        <el-tab-pane :label="t('eng.spec')" name="spec">
          <job-spec-view :job="current" />
        </el-tab-pane>
        <el-tab-pane v-if="hasResult" :label="t('eng.result')" name="result">
          <result-table v-if="resultRows" :rows="resultRows" :height="300"
                        :empty-text="t('eng.result')" />
          <json-view :value="current.result" style="margin-top: 8px" />
        </el-tab-pane>
        <el-tab-pane v-if="logsText" :label="t('eng.logs')" name="logs">
          <log-viewer :text="logsText" />
        </el-tab-pane>
      </el-tabs>
    </el-drawer>
  </list-page>
</template>

<script setup>
import ListPage from "../components/ui/ListPage.vue";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { api, canWrite, errMsg } from "../api";
import { fmtDate, t } from "../i18n";
import EmptyState from "../components/EmptyState.vue";
import EntityIcon from "../components/EntityIcon.vue";
import PageHeader from "../components/PageHeader.vue";
import FilterBar from "../components/ui/FilterBar.vue";
import SectionCard from "../components/ui/SectionCard.vue";
import ActionMenu from "../components/ui/ActionMenu.vue";
import TablePager from "../components/ui/TablePager.vue";
import { usePagedList } from "../composables/usePagedList";
import JsonView from "../components/JsonView.vue";
import LogViewer from "../components/LogViewer.vue";
import ResultTable from "../components/ResultTable.vue";
import StatusDot from "../components/StatusDot.vue";
import SqlEditor from "../studio/api/SqlEditor.vue";
import SparkConfigFields from "../components/engine/SparkConfigFields.vue";
import JobSpecView from "../components/engine/JobSpecView.vue";

const canEdit = canWrite();
const status = ref("");
const engine = ref("");
const list = usePagedList({
  pageSize: 20,
  immediate: false,
  filters: () => ({ status: status.value, engine: engine.value }),
  fetcher: ({ page, page_size, status: state, engine: kind }) => {
    const params = new URLSearchParams({
      page: String(page), page_size: String(page_size),
    });
    if (state) params.set("status", state);
    if (kind) params.set("engine", kind);
    return api.get(`/engine/jobs?${params.toString()}`);
  },
  onError: (error) => ElMessage.error(errMsg(error)),
});
const {
  items: rows, total, page, pageSize, loading,
  load: loadPage, setPage, setPageSize,
} = list;

function rowActions(row) {
  const items = [];
  if (canEdit && active(row)) {
    items.push({ key: "cancel", label: t("eng.cancel") });
  }
  if (canEdit && row.engine === "flink" && active(row)) {
    items.push({ key: "savepoint", label: t("eng.savepoint") });
  }
  return items;
}

function onRowCommand(row, command) {
  if (command === "cancel") cancel(row);
  else if (command === "savepoint") savepoint(row);
}
const drawer = ref(false);
const current = ref({});
const submitOpen = ref(false);
const submitting = ref(false);
const sqlOpen = ref(false);
const profileOpen = ref(false);
const profile = ref({});

const formKey = ref(0);

function blankSpec() {
  return {
    language: "sql",
    code: "",
    image: "",
    driver_cores: 1,
    driver_memory: "1g",
    executor_cores: 1,
    executor_instances: 1,
    executor_memory: "1g",
    spark_version: "3.5.1",
    service_account: "spark-operator-spark",
    args: [],
    spark_conf: {},
  };
}

function newName() {
  return "spark-" + Date.now().toString(36);
}

const blankForm = () => ({
  engine: "spark",
  name: newName(),
  spec: blankSpec(),
  statement: "",
  attached: true,
});
const form = ref(blankForm());
const sql = ref({ statement: "", result: null, running: false });

const defaultImage = computed(() => {
  const spark = profile.value.spark || {};
  return spark.image || "apache/spark:3.5.1";
});

const confEntries = computed(() => Object.entries(
  (profile.value.spark && profile.value.spark.spark_conf) || {}));

const detailTab = ref("overview");

function rowsOf(value) {
  if (Array.isArray(value)) return value;
  if (value && Array.isArray(value.rows)) return value.rows;
  if (value && Array.isArray(value.results)) return value.results;
  return null;
}

const resultRows = computed(() => rowsOf(current.value.result));
const sqlRows = computed(() => rowsOf(sql.result));
const logsText = computed(() => {
  const result = current.value.result || {};
  const text = result.logs || result.output || result.log || "";
  if (typeof text === "string" && text.trim()) return text;
  return current.value.error || "";
});

const hasResult = computed(() => {
  const r = current.value.result;
  return r && Object.keys(r).length > 0;
});

const ACTIVE = ["pending", "running"];
let pollTimer = null;

function active(row) {
  return ACTIVE.includes(row.status);
}

function pollActive() {
  clearTimeout(pollTimer);
  if (!rows.value.some((row) => ACTIVE.includes(row.status))) return;
  pollTimer = setTimeout(async () => {
    await loadPage();
    pollActive();
  }, 5000);
}

watch(rows, pollActive, { deep: true });
onBeforeUnmount(() => clearTimeout(pollTimer));

function statusLabel(s) {
  return {
    pending: t("eng.pending"), running: t("eng.running"),
    succeeded: t("eng.succeeded"), failed: t("eng.failed"),
    cancelled: t("eng.cancelled"), unknown: t("eng.unknown"),
  }[s] || s;
}

function load() {
  return loadPage(true);
}

function showDetail(row) {
  current.value = row;
  drawer.value = true;
}

function openSubmit() {
  form.value = blankForm();
  formKey.value += 1;
  submitOpen.value = true;
}

async function loadProfile(silent = false) {
  try {
    profile.value = await api.get("/engine/profiles");
  } catch (e) {
    if (!silent) ElMessage.error(errMsg(e));
  }
}

async function showProfile() {
  await loadProfile();
  profileOpen.value = true;
}

function openSql() {
  sql.value = { statement: "", result: null, running: false };
  sqlOpen.value = true;
}

async function submit() {
  const f = form.value;
  if (!f.name.trim()) {
    ElMessage.warning(t("eng.nameRequired"));
    return;
  }
  let spec;
  if (f.engine === "spark") {
    const spark = { ...f.spec };
    if (spark.language === "jar") {
      if (!(spark.main_application_file || "").trim()) {
        ElMessage.warning(t("eng.packageRequired"));
        return;
      }
      spark.code = "";
    } else {
      if (!(spark.code || "").trim()) {
        ElMessage.warning(t("eng.codeRequired"));
        return;
      }
      spark.main_application_file = "";
    }
    spec = spark;
  } else {
    if (!(f.statement || "").trim()) {
      ElMessage.warning(t("eng.statementRequired"));
      return;
    }
    spec = { statement: f.statement, attached: f.attached };
  }
  submitting.value = true;
  try {
    const job = await api.post("/engine/jobs", {
      engine: f.engine, name: f.name.trim(), spec,
    });
    ElMessage.success(t("eng.submitted").replace("{name}", job.name));
    submitOpen.value = false;
    await load();
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    submitting.value = false;
  }
}

async function runSql() {
  sql.value.running = true;
  try {
    const out = await api.post("/engine/sql", { statement: sql.value.statement });
    sql.value.result = out.result;
    ElMessage.success(t("eng.executed"));
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    sql.value.running = false;
  }
}

async function savepoint(row) {
  let target;
  try {
    const { value } = await ElMessageBox.prompt(
      t("eng.savepointPrompt"), t("eng.savepointTitle"), {
        inputPlaceholder: "s3://warehouse/savepoints",
        confirmButtonText: t("eng.saveContinue"),
        cancelButtonText: t("eng.cancel"),
      });
    target = value || "";
  } catch (e) {
    return;
  }
  try {
    const out = await api.post(`/engine/jobs/${row.id}/savepoint`,
                               { target_directory: target });
    ElMessage.success(out.location
      ? t("eng.savedTo").replace("{location}", out.location)
      : t("eng.savepointStatus").replace("{status}", out.status || t("eng.triggered")));
    await load();
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function cancel(row) {
  try {
    await ElMessageBox.confirm(
      t("eng.cancelConfirm").replace("{name}", row.name), t("eng.cancelTitle"),
      { type: "warning" });
  } catch (e) {
    return;
  }
  try {
    await api.del(`/engine/jobs/${row.id}`);
    ElMessage.success(t("eng.cancelledMsg"));
    await load();
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

onMounted(() => {
  load();
  loadProfile(true);
});
</script>

<style scoped>
.sql-block { display: block; border: 1px solid var(--odf-rule-soft); min-height: 200px; }
.sql-result { margin-top: 12px; }
.entity-cell {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.mono { font-family: ui-monospace, monospace; }
.hint { color: var(--odf-muted); font-size: var(--text-xs); }
.block { display: block; margin-top: 6px; }
.raw { margin-top: 12px; }
.raw :deep(.el-collapse-item__header) {
  color: var(--odf-muted);
  font-size: var(--text-sm);
}
</style>

<style>
.job-dialog { max-height: 92vh; display: flex; flex-direction: column; }
.job-dialog .el-dialog__body { overflow: auto; flex: 1; }
.job-dialog .el-dialog__header,
.job-dialog .el-dialog__footer { flex: none; }
</style>
