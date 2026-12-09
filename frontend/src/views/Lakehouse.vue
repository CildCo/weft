<template>
  <list-page bare name="lakehouse">
    <page-header icon="lakehouse" :title="t('lh.title')"
                 :intro="t('lh.intro')" />
    <filter-bar>
      <el-select v-model="datasource" filterable style="width: 230px"
                 :aria-label="t('lh.datasource')" @change="onDatasourceChange">
        <el-option v-for="d in datasources" :key="d.id" :value="d.id"
                   :label="`${d.name} (${d.kind})`" />
      </el-select>
      <el-select v-model="schema" filterable allow-create clearable
                 style="width: 190px" :placeholder="t('lh.schema')"
                 :aria-label="t('lh.schema')" @change="onSchemaChange">
        <el-option v-for="name in schemas" :key="name" :value="name"
                   :label="name" />
      </el-select>
      <el-input v-model="search" :placeholder="t('lh.searchTable')"
                clearable style="width: 200px" />
      <template #actions>
        <el-button size="small" @click="load" :loading="loading">
          {{ t("lh.refresh") }}
        </el-button>
        <el-button size="small" :disabled="!datasource" @click="openSchedule()">
          {{ t("lh.schedules") }}
        </el-button>
        <el-button v-if="canEdit" size="small" :disabled="!selected.length"
                   @click="bulkOpen = true">
          {{ t("lh.bulkMaintain") }} ({{ selected.length }})
        </el-button>
        <el-button v-if="canEdit" size="small" type="primary"
                   :disabled="!datasource" @click="ingestOpen = true">
          {{ t("lh.ingest") }}
        </el-button>
      </template>
    </filter-bar>

    <section-card flush>
      <el-table :data="tables" size="small" v-loading="loading"
                row-key="table" @row-click="onRowClick"
                @selection-change="selected = $event">
        <el-table-column type="selection" width="44" />
        <el-table-column :label="t('lh.table')" min-width="260">
          <template #default="{ row }">
            <div class="table-name">
              <span class="mono">{{ row.table }}</span>
              <el-tag v-if="row.dataset_id" size="small" effect="plain">
                {{ t("lh.inCatalog") }}
              </el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column :label="t('lh.columns')" width="100">
          <template #default="{ row }">{{ row.columns?.length || 0 }}</template>
        </el-table-column>
        <el-table-column class-name="actions-cell" :label="t('lh.actions')"
                         width="160">
          <template #default="{ row }">
            <el-button link @click.stop="showDetail(row)">
              {{ t("lh.detail") }}
            </el-button>
            <span @click.stop>
              <action-menu :items="rowActions"
                           @command="onRowCommand(row, $event)" />
            </span>
          </template>
        </el-table-column>
      </el-table>

      <empty-state v-if="!loading && !datasources.length"
                   :title="t('lh.noDatasource')"
                   :description="t('lh.noDatasourceHint')"
                   :action-text="canEdit ? t('lh.addDatasource') : ''"
                   @action="goDatasources" />
      <empty-state v-else-if="!loading && !tables.length"
                   :title="search ? t('lh.noMatch') : t('lh.empty')"
                   :description="search ? t('lh.noMatchHint') : t('lh.emptyHint')"
                   :action-text="t('lh.refresh')" @action="load" />

      <table-pager :page="page" :page-size="pageSize" :total="total"
                   @update:page="changePage"
                   @update:page-size="onPageSize" />
    </section-card>

    <table-drawer v-model="drawerOpen" :table="selectedTable"
                  :datasource-id="datasource" :schema="schema"
                  :initial-tab="initialTab" :can-edit="canEdit"
                  @refresh="load" @schedule="openScheduleFor" />

    <ingest-dialog v-model="ingestOpen" :trino-datasources="datasources"
                   :default-datasource-id="datasource"
                   :default-schema="schema" />

    <el-dialog v-model="bulkOpen" :title="t('lh.bulkMaintain')" width="560px">
      <el-form label-width="120px" size="small">
        <el-form-item :label="t('lh.selectedTables')">
          <span class="hint">{{ selected.map((row) => row.table).join(", ") }}</span>
        </el-form-item>
        <el-form-item :label="t('lh.optimize')">
          <el-switch v-model="bulk.optimize" />
        </el-form-item>
        <el-form-item :label="t('lh.expire')">
          <el-switch v-model="bulk.expire_snapshots" />
        </el-form-item>
        <el-form-item :label="t('lh.retention')">
          <el-input v-model="bulk.retention" placeholder="7d" />
        </el-form-item>
        <el-form-item :label="t('lh.threshold')">
          <el-input v-model="bulk.file_size_threshold" placeholder="128MB" />
        </el-form-item>
      </el-form>
      <el-table v-if="bulk.results.length" :data="bulk.results" size="small">
        <el-table-column prop="table" :label="t('lh.table')" />
        <el-table-column prop="optimize" :label="t('lh.optimize')" />
        <el-table-column prop="expire" :label="t('lh.expire')" />
      </el-table>
      <template #footer>
        <el-button @click="bulkOpen = false">{{ t("lh.close") }}</el-button>
        <el-button type="primary" :loading="bulk.running" @click="runBulk">
          {{ t("lh.execute") }}
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="scheduleOpen" :title="t('lh.schedules')" width="820px">
      <el-form label-width="110px" size="small">
        <el-form-item :label="t('lh.table')">
          <el-input v-model="schedule.table_name"
                    :placeholder="t('lh.allTables')" />
        </el-form-item>
        <el-form-item :label="t('lh.cron')">
          <cron-builder v-model="schedule.cron" />
        </el-form-item>
        <el-form-item :label="t('lh.enabled')">
          <el-switch v-model="schedule.enabled" />
        </el-form-item>
        <el-form-item :label="t('lh.optimize')">
          <el-switch v-model="schedule.optimize" />
          <el-switch v-model="schedule.expire_snapshots"
                     style="margin-left: 16px" />
          <span class="hint inline">{{ t("lh.expire") }}</span>
        </el-form-item>
        <el-form-item :label="t('lh.retention')">
          <el-input v-model="schedule.retention" placeholder="7d" />
        </el-form-item>
        <el-form-item :label="t('lh.threshold')">
          <el-input v-model="schedule.file_size_threshold"
                    placeholder="128MB" />
        </el-form-item>
      </el-form>
      <el-button v-if="canEdit" size="small" type="primary" :loading="saving"
                 @click="saveSchedule">{{ t("lh.saveSchedule") }}</el-button>
      <el-table :data="schedules" size="small" style="margin-top: 12px">
        <el-table-column prop="table_name" :label="t('lh.table')" min-width="140">
          <template #default="{ row }">{{ row.table_name || "*" }}</template>
        </el-table-column>
        <el-table-column prop="cron" :label="t('lh.cron')" width="150" />
        <el-table-column prop="last_status" :label="t('lh.status')" width="100" />
        <el-table-column class-name="actions-cell" :label="t('lh.actions')"
                         width="170">
          <template #default="{ row }">
            <el-button v-if="canEdit" link @click="runSchedule(row)">
              {{ t("lh.runNow") }}
            </el-button>
            <el-button v-if="canEdit" link type="danger"
                       @click="removeSchedule(row)">
              {{ t("lh.delete") }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </list-page>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { api, canWrite, errMsg } from "../api";
import { t } from "../i18n";
import ListPage from "../components/ui/ListPage.vue";
import PageHeader from "../components/PageHeader.vue";
import FilterBar from "../components/ui/FilterBar.vue";
import SectionCard from "../components/ui/SectionCard.vue";
import TablePager from "../components/ui/TablePager.vue";
import ActionMenu from "../components/ui/ActionMenu.vue";
import EmptyState from "../components/EmptyState.vue";
import CronBuilder from "../components/CronBuilder.vue";
import TableDrawer from "./lakehouse/TableDrawer.vue";
import IngestDialog from "./lakehouse/IngestDialog.vue";

const router = useRouter();
const canEdit = canWrite();
const datasources = ref([]);
const datasource = ref(null);
const schemas = ref([]);
const schema = ref("");
const tables = ref([]);
const total = ref(0);
const loading = ref(false);
const search = ref("");
const page = ref(1);
const pageSize = ref(20);
const drawerOpen = ref(false);
const selectedTable = ref(null);
const initialTab = ref("overview");
const ingestOpen = ref(false);
const scheduleOpen = ref(false);
const schedules = ref([]);
const saving = ref(false);
const selected = ref([]);
const bulkOpen = ref(false);
const bulk = reactive({
  optimize: true, expire_snapshots: true, retention: "7d",
  file_size_threshold: "128MB", running: false, results: [],
});
const schedule = reactive({
  table_name: "", cron: "0 0 3 * * *", enabled: true,
  optimize: true, expire_snapshots: true, retention: "7d",
  file_size_threshold: "128MB",
});

const rowActions = computed(() => {
  const items = [{ key: "preview", label: t("lh.preview") }];
  if (canEdit) items.push({ key: "query", label: t("lh.openQuery") });
  items.push(
    { key: "snapshots", label: t("lh.snapshots") },
    { key: "maintain", label: t("lh.maintain") },
    { key: "schedule", label: t("lh.schedule") },
  );
  return items;
});

let searchTimer = null;

watch(search, () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    page.value = 1;
    load();
  }, 300);
});

function onDatasourceChange() {
  page.value = 1;
  schema.value = "";
  loadSchemas();
  load();
}

function onSchemaChange() {
  page.value = 1;
  load();
}

function changePage(next) {
  page.value = next;
  load();
}

function onPageSize() {
  page.value = 1;
  load();
}

async function loadSchemas() {
  if (!datasource.value) {
    schemas.value = [];
    return;
  }
  try {
    const result = await api.get(
      `/lakehouse/schemas?datasource_id=${datasource.value}`);
    schemas.value = result.schemas || [];
  } catch (error) {
    schemas.value = [];
  }
}

async function load() {
  if (!datasource.value) return;
  loading.value = true;
  try {
    const params = new URLSearchParams({
      datasource_id: datasource.value,
      page: page.value,
      page_size: pageSize.value,
    });
    if (schema.value) params.set("schema", schema.value);
    if (search.value.trim()) params.set("q", search.value.trim());
    const result = await api.get(`/lakehouse/tables?${params.toString()}`);
    tables.value = result.tables || [];
    total.value = result.total ?? tables.value.length;
    selected.value = [];
    if (result.schema) {
      schema.value = result.schema;
      if (!schemas.value.includes(result.schema)) {
        schemas.value = [result.schema, ...schemas.value];
      }
    }
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    loading.value = false;
  }
}

function showDetail(row, tabName = "overview") {
  selectedTable.value = row;
  initialTab.value = tabName;
  drawerOpen.value = true;
}

function onRowClick(row, column) {
  if (column?.type === "selection") return;
  showDetail(row);
}

function onRowCommand(row, command) {
  if (command === "preview") showDetail(row, "data");
  else if (command === "snapshots") showDetail(row, "snapshots");
  else if (command === "maintain") showDetail(row, "maintenance");
  else if (command === "schedule") openScheduleFor(row.table);
  else if (command === "query") queryTable(row);
}

function queryTable(row) {
  router.push({
    path: "/workbench",
    query: {
      datasource_id: datasource.value,
      schema: schema.value,
      table: row.table,
      autorun: "1",
    },
  });
}

function goDatasources() {
  router.push("/datasources");
}

function openSchedule() {
  schedule.table_name = "";
  openScheduleDialog();
}

function openScheduleFor(tableName) {
  schedule.table_name = tableName;
  openScheduleDialog();
}

async function openScheduleDialog() {
  scheduleOpen.value = true;
  await loadSchedules();
}

async function loadSchedules() {
  try {
    schedules.value = await api.get(
      `/lakehouse/maintenance?datasource_id=${datasource.value}`);
  } catch (error) {
    ElMessage.error(errMsg(error));
  }
}

async function saveSchedule() {
  saving.value = true;
  try {
    await api.put("/lakehouse/maintenance", {
      datasource_id: datasource.value,
      schema_name: schema.value || null,
      ...schedule,
    });
    ElMessage.success(t("lh.saved"));
    await loadSchedules();
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    saving.value = false;
  }
}

async function runBulk() {
  try {
    await ElMessageBox.confirm(t("lh.maintainConfirm"), t("lh.bulkMaintain"),
                               { type: "warning" });
  } catch (error) {
    return;
  }
  bulk.running = true;
  bulk.results = [];
  try {
    const result = await api.post("/lakehouse/maintain", {
      datasource_id: datasource.value,
      schema_name: schema.value || null,
      tables: selected.value.map((row) => row.table),
      optimize: bulk.optimize,
      expire_snapshots: bulk.expire_snapshots,
      retention: bulk.retention,
      file_size_threshold: bulk.file_size_threshold,
    });
    bulk.results = result.results || [];
    ElMessage.success(t("lh.maintainQueued"));
    await load();
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    bulk.running = false;
  }
}

async function runSchedule(row) {
  try {
    await api.post(`/lakehouse/maintenance/${row.id}/run`, {});
    ElMessage.success(t("lh.queued"));
    await loadSchedules();
  } catch (error) {
    ElMessage.error(errMsg(error));
  }
}

async function removeSchedule(row) {
  try {
    await ElMessageBox.confirm(t("lh.deleteConfirm"), t("lh.schedules"));
    await api.del(`/lakehouse/maintenance/${row.id}`);
    await loadSchedules();
  } catch (error) {
    if (error !== "cancel") ElMessage.error(errMsg(error));
  }
}

onMounted(async () => {
  try {
    const rows = await api.get("/datasources");
    datasources.value = rows.filter((d) => d.kind === "trino");
    if (datasources.value.length) {
      datasource.value = datasources.value[0].id;
      await loadSchemas();
      await load();
    }
  } catch (error) {
    ElMessage.error(errMsg(error));
  }
});
</script>

<style scoped>
.table-name { display: flex; align-items: center; gap: 8px; }
.mono { font-family: ui-monospace, monospace; font-size: var(--text-xs); }
.pager { display: flex; justify-content: flex-end; padding: 12px 16px; }
.hint { color: var(--odf-muted); font-size: var(--text-xs); }
.hint.inline { margin-left: 8px; }
</style>
