<template>
  <list-page bare name="cdc">
    <page-header icon="cdc" :title="t('menu.cdc')" :intro="t('cdc.intro')">
      <template #actions>
        <el-button v-if="canEdit" size="small" type="primary"
                   @click="openCreate">{{ t("cdc.newSource") }}</el-button>
      </template>
    </page-header>
    <filter-bar>
      <el-select v-model="status" clearable
                 :aria-label="t('cdc.allStatus')"
                 :placeholder="t('cdc.allStatus')" style="width: 140px">
        <el-option value="running" :label="t('cdc.running')" />
        <el-option value="paused" :label="t('cdc.paused')" />
        <el-option value="failed" :label="t('cdc.failed')" />
      </el-select>
      <template #actions>
        <el-button size="small" :loading="loading" @click="load">
          {{ t("cdc.refresh") }}
        </el-button>
      </template>
    </filter-bar>

    <section-card flush>
      <el-table :data="rows" size="small" v-loading="loading"
                @row-click="openDetail" row-class-name="clickable">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column :label="t('cdc.name')" min-width="200">
          <template #default="{ row }">
            <span class="entity-cell">
              <entity-icon type="cdc" :size="20" />
              <b>{{ row.name }}</b>
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="connector_name" :label="t('cdc.connector')" min-width="200" />
        <el-table-column :label="t('cdc.engine')" width="110">
          <template #default="{ row }">
            <el-tag size="small" effect="plain">
              {{ (row.config && row.config.engine) || "postgres" }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column :label="t('cdc.subscribedTables')" min-width="200">
          <template #default="{ row }">
            {{ (row.config && row.config.table_list) || "-" }}
          </template>
        </el-table-column>
        <el-table-column :label="t('cdc.status')" width="110">
          <template #default="{ row }">
            <status-dot :status="row.status" :label="statusLabel(row.status)" />
          </template>
        </el-table-column>
        <el-table-column :label="t('cdc.createdAt')" width="200">
          <template #default="{ row }">{{ fmtDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column class-name="actions-cell" :label="t('cdc.actions')" width="150" fixed="right">
          <template #default="{ row }">
            <el-button link @click.stop="openDetail(row)">
              {{ t("cdc.viewDetail") }}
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
      <empty-state v-if="!loading && !rows.length"
                   :title="t('cdc.empty')"
                   :description="t('cdc.intro')"
                   :action-text="canEdit ? t('cdc.newSource') : ''"
                   @action="openCreate" />
    </section-card>

    <el-dialog v-model="dialog" :title="t('cdc.newSource')" width="560px">
      <el-form label-width="96px">
        <form-section :title="t('cdc.sectionBasic')">
        <el-form-item :label="t('cdc.name')" required>
          <el-input v-model="form.name" :placeholder="t('cdc.namePlaceholder')" />
        </el-form-item>
        <el-form-item :label="t('cdc.engine')">
          <el-select v-model="form.engine" style="width: 100%"
                     @change="onEngine">
            <el-option value="postgres" label="PostgreSQL" />
            <el-option value="mysql" label="MySQL" />
            <el-option value="oracle" label="Oracle" />
            <el-option value="mssql" label="SQL Server" />
          </el-select>
        </el-form-item>
        </form-section>
        <form-section :title="t('cdc.sectionConnection')">
        <el-form-item :label="t('cdc.host')" required>
          <el-input v-model="form.host" placeholder="postgres.example.com" />
        </el-form-item>
        <el-form-item :label="t('cdc.port')">
          <el-input-number v-model="form.port" :min="1" :max="65535" />
        </el-form-item>
        <el-form-item :label="t('cdc.database')" required>
          <el-input v-model="form.database" />
        </el-form-item>
        <el-form-item :label="t('cdc.user')" required>
          <el-input v-model="form.user" />
        </el-form-item>
        <el-form-item :label="t('cdc.password')" required>
          <el-input v-model="form.password" type="password" show-password />
        </el-form-item>
        </form-section>
        <form-section :title="t('cdc.sectionOutput')">
        <el-form-item label="Schema">
          <tags-field v-model="form.schema_list" :placeholder="schemaHint" />
        </el-form-item>
        <el-form-item :label="t('cdc.table')">
          <tags-field v-model="form.table_list" :placeholder="tableHint" />
        </el-form-item>
        <el-form-item :label="t('cdc.kafkaBootstrap')">
          <el-input v-model="form.kafka_bootstrap" placeholder="kafka:9092" />
        </el-form-item>
        <el-form-item :label="t('cdc.topicPrefix')">
          <el-input v-model="form.topic_prefix" placeholder="odf" />
        </el-form-item>
        </form-section>
      </el-form>
      <template #footer>
        <el-button @click="dialog = false">{{ t("cdc.cancel") }}</el-button>
        <el-button type="primary" :loading="saving" @click="create">{{ t("cdc.save") }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="pipelineOpen" :title="t('cdc.makePipeline')"
               width="560px">
      <el-form label-width="96px">
        <el-form-item :label="t('cdc.source')">
          <b>{{ pipelineForm.source_name }}</b>
        </el-form-item>
        <el-form-item :label="t('cdc.topics')">
          <span class="mono">{{ pipelineForm.tables || "-" }}</span>
        </el-form-item>
        <el-form-item :label="t('cdc.kafkaDatasource')" required>
          <el-select v-model="pipelineForm.kafka_datasource_id"
                     style="width: 100%">
            <el-option v-for="d in kafkaSources" :key="d.id" :value="d.id"
                       :label="d.name" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('cdc.sinkDatasource')" required>
          <el-select v-model="pipelineForm.sink_datasource_id"
                     style="width: 100%">
            <el-option v-for="d in sinkSources" :key="d.id" :value="d.id"
                       :label="`${d.name} (${d.kind})`" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('cdc.sinkTable')">
          <el-input v-model="pipelineForm.sink_table"
                    :placeholder="t('cdc.sinkTableHint')" />
        </el-form-item>
        <el-form-item label="PK" required>
          <el-input v-model="pipelineForm.pk" placeholder="id" />
        </el-form-item>
        <el-form-item :label="t('cdc.pipelineName')">
          <el-input v-model="pipelineForm.name" />
        </el-form-item>
      </el-form>
      <el-alert type="info" :closable="false"
                :title="t('cdc.pipelineHint')" />
      <template #footer>
        <el-button @click="pipelineOpen = false">
          {{ t("cdc.cancel") }}
        </el-button>
        <el-button type="primary" :loading="savingPipeline"
                   @click="createPipeline">
          {{ t("cdc.createPipeline") }}
        </el-button>
      </template>
    </el-dialog>

    <el-drawer v-model="detailOpen" :title="detail.name || t('cdc.detail')"
               size="560px">
      <el-descriptions :column="1" border v-loading="detailLoading">
        <el-descriptions-item :label="t('cdc.connector')">
          <span class="mono">{{ detail.connector_name }}</span>
        </el-descriptions-item>
        <el-descriptions-item :label="t('cdc.engine')">
          {{ (detail.config && detail.config.engine) || "postgres" }}
        </el-descriptions-item>
        <el-descriptions-item :label="t('cdc.connectorState')">
          <el-tag :type="statusType(detail.status)" size="small">
            {{ statusLabel(detail.status) }}
          </el-tag>
          <span v-if="detail.state" class="hint" style="margin-left: 8px">
            {{ detail.state }}
          </span>
        </el-descriptions-item>
        <el-descriptions-item :label="t('cdc.failedTasks')">
          {{ detail.failed_tasks || 0 }}
        </el-descriptions-item>
        <el-descriptions-item :label="t('cdc.createdAt')">
          {{ fmtDate(detail.created_at) }}
        </el-descriptions-item>
      </el-descriptions>

      <h4>{{ t("cdc.tasks") }}</h4>
      <el-table :data="detail.tasks || []" size="small">
        <el-table-column prop="id" :label="t('cdc.taskId')" width="70" />
        <el-table-column prop="state" :label="t('cdc.taskState')"
                         width="110" />
        <el-table-column :label="t('cdc.trace')">
          <template #default="{ row }">
            <span class="mono">{{ row.trace || "-" }}</span>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!(detail.tasks || []).length"
                :description="t('cdc.noTasks')" :image-size="50" />

      <h4>{{ t("cdc.editTables") }}</h4>
      <div class="tables-row">
        <tags-field v-model="tablesText" style="flex: 1"
                    placeholder="public.events,public.orders" />
        <el-button type="primary" :loading="savingTables"
                   @click="saveTables">{{ t("cdc.save") }}</el-button>
      </div>
      <div class="drawer-actions">
        <el-button @click="toggle(detail)">
          {{ detail.status === "paused" ? t("cdc.resume") : t("cdc.pause") }}
        </el-button>
        <el-button @click="refreshOne(detail)">
          {{ t("cdc.refreshStatus") }}
        </el-button>
      </div>
    </el-drawer>
  </list-page>
</template>

<script setup>
import ListPage from "../components/ui/ListPage.vue";
import { computed, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { api, canWrite, errMsg } from "../api";
import { fmtDate, t } from "../i18n";
import EmptyState from "../components/EmptyState.vue";
import EntityIcon from "../components/EntityIcon.vue";
import PageHeader from "../components/PageHeader.vue";
import FilterBar from "../components/ui/FilterBar.vue";
import SectionCard from "../components/ui/SectionCard.vue";
import TablePager from "../components/ui/TablePager.vue";
import { usePagedList } from "../composables/usePagedList";
import ActionMenu from "../components/ui/ActionMenu.vue";
import FormSection from "../components/ui/FormSection.vue";
import StatusDot from "../components/StatusDot.vue";
import TagsField from "../components/ui/TagsField.vue";

const status = ref("");
const list = usePagedList({
  pageSize: 20,
  immediate: false,
  filters: () => ({ status: status.value }),
  fetcher: ({ page, page_size, status: state }) =>
    api.get(`/cdc/sources?page=${page}&page_size=${page_size}` +
            (state ? `&status=${encodeURIComponent(state)}` : "")),
  onError: (error) => ElMessage.error(errMsg(error)),
});
const {
  items: rows, total, page, pageSize, loading,
  load: loadPage, setPage, setPageSize,
} = list;
const canEdit = canWrite();

function rowActions(row) {
  const items = [];
  if (canEdit) {
    items.push({ key: "pipeline", label: t("cdc.makePipeline") },
               { key: "toggle",
                 label: row.status === "paused"
                   ? t("cdc.resume") : t("cdc.pause") });
  }
  items.push({ key: "refresh", label: t("cdc.refreshStatus") });
  if (canEdit) {
    items.push({ divider: true },
               { key: "delete", label: t("cdc.delete"), danger: true });
  }
  return items;
}

function onRowCommand(row, command) {
  if (command === "pipeline") openPipeline(row);
  else if (command === "toggle") toggle(row);
  else if (command === "refresh") refreshOne(row);
  else if (command === "delete") remove(row);
}
const saving = ref(false);
const dialog = ref(false);
const detailOpen = ref(false);
const detail = ref({});
const detailLoading = ref(false);
const tablesText = ref("");
const savingTables = ref(false);
const pipelineOpen = ref(false);
const savingPipeline = ref(false);
const datasources = ref([]);
const router = useRouter();
const pipelineForm = reactive({
  source_id: null, source_name: "", tables: "",
  kafka_datasource_id: null, sink_datasource_id: null,
  sink_table: "", pk: "id", name: "",
});
const kafkaSources = computed(
  () => datasources.value.filter((d) => d.kind === "kafka"));
const sinkSources = computed(
  () => datasources.value.filter((d) => !d.capabilities || d.capabilities.sink));

async function openPipeline(row) {
  pipelineForm.source_id = row.id;
  pipelineForm.source_name = row.name;
  pipelineForm.tables = (row.config && row.config.table_list) || "";
  pipelineForm.sink_table = "";
  pipelineForm.pk = "id";
  pipelineForm.name = "CDC " + row.name;
  try {
    datasources.value = await api.get("/datasources");
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
  pipelineForm.kafka_datasource_id = kafkaSources.value.length === 1
    ? kafkaSources.value[0].id : null;
  pipelineForm.sink_datasource_id = null;
  pipelineOpen.value = true;
}

async function createPipeline() {
  if (!pipelineForm.kafka_datasource_id ||
      !pipelineForm.sink_datasource_id) {
    ElMessage.error(t("cdc.chooseDatasources"));
    return;
  }
  savingPipeline.value = true;
  try {
    const result = await api.post(
      `/cdc/sources/${pipelineForm.source_id}/pipeline`, {
        kafka_datasource_id: pipelineForm.kafka_datasource_id,
        sink_datasource_id: pipelineForm.sink_datasource_id,
        sink_table: pipelineForm.sink_table,
        pk: pipelineForm.pk,
        name: pipelineForm.name,
      });
    ElMessage.success(t("cdc.pipelineCreated"));
    pipelineOpen.value = false;
    router.push(`/pipelines/${result.id}`);
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    savingPipeline.value = false;
  }
}

const blank = () => ({
  engine: "postgres", name: "", host: "postgres.example.com", port: 5432,
  database: "cdc", user: "cdc", password: "",
  schema_list: "public", table_list: "", topic_prefix: "odf",
  kafka_bootstrap: "kafka:9092",
});

const PORTS = { postgres: 5432, mysql: 3306, oracle: 1521, mssql: 1433 };
const schemaHint = computed(() => ({
  postgres: "public", mysql: "shop", oracle: "ODF", mssql: "dbo",
}[form.engine] || "public"));
const tableHint = computed(() => ({
  postgres: "public.events,public.orders",
  mysql: "shop.orders,shop.items",
  oracle: "ODF.EVENTS,ODF.ORDERS", mssql: "dbo.orders,dbo.items",
}[form.engine] || "public.events"));

function onEngine(value) {
  form.port = PORTS[value] || form.port;
  form.schema_list = { postgres: "public", mysql: "shop",
                       oracle: "ODF", mssql: "dbo" }[value] || "public";
  form.table_list = "";
  if (/^cdc-postgres/.test(form.host)) form.host = "";
}
const form = reactive(blank());

function statusLabel(s) {
  return {
    running: t("cdc.running"), paused: t("cdc.paused"),
    failed: t("cdc.failed"), pending: t("cdc.pending"),
    stopped: t("cdc.stopped"), unknown: t("cdc.unknown"),
  }[s] || s;
}

function statusType(s) {
  return { running: "success", paused: "warning", failed: "danger" }[s]
    || "info";
}

function load() {
  return loadPage(true);
}

function openCreate() {
  Object.assign(form, blank());
  dialog.value = true;
}

async function create() {
  saving.value = true;
  try {
    const { name, password, ...config } = form;
    await api.post("/cdc/sources", { name, password, config });
    ElMessage.success(t("cdc.created"));
    dialog.value = false;
    await load();
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    saving.value = false;
  }
}

async function toggle(row) {
  const action = row.status === "paused" ? "resume" : "pause";
  try {
    await api.post(`/cdc/sources/${row.id}/${action}`);
    await load();
    if (detailOpen.value && detail.value.id === row.id) {
      await openDetail(row);
    }
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function refreshOne(row) {
  try {
    await api.post(`/cdc/sources/${row.id}/status`);
    await load();
    if (detailOpen.value && detail.value.id === row.id) {
      await openDetail(row);
    }
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function openDetail(row) {
  if (!row || !row.id) return;
  detailOpen.value = true;
  detailLoading.value = true;
  try {
    detail.value = await api.get(`/cdc/sources/${row.id}/detail`);
    tablesText.value = (detail.value.config || {}).table_list || "";
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    detailLoading.value = false;
  }
}

async function saveTables() {
  if (!detail.value.id) return;
  savingTables.value = true;
  try {
    await api.put(`/cdc/sources/${detail.value.id}/tables`,
                  { table_list: tablesText.value });
    ElMessage.success(t("cdc.tablesSaved"));
    await openDetail(detail.value);
    await load();
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    savingTables.value = false;
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(
      t("cdc.deleteConfirm").replace("{name}", row.name),
      t("cdc.deleteTitle"), { type: "warning" });
  } catch (e) {
    return;
  }
  try {
    await api.del(`/cdc/sources/${row.id}`);
    ElMessage.success(t("cdc.deleted"));
    await load();
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

onMounted(load);
</script>

<style scoped>
.entity-cell {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.card { border-radius: var(--radius-lg); border: 1px solid var(--odf-rule-soft); }
.mono { font-family: Consolas, "Courier New", monospace; font-size: var(--text-xs); }
.tables-row { display: flex; gap: 8px; align-items: center; }
.drawer-actions { display: flex; gap: 10px; margin-top: 16px; }
:deep(.clickable) { cursor: pointer; }
</style>
