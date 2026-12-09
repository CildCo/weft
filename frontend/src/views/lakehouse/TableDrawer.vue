<template>
  <el-drawer v-model="open" size="min(960px, 94vw)" :destroy-on-close="false">
    <template #header>
      <div class="drawer-head">
        <div>
          <div class="drawer-title mono">{{ row.table || t("lh.detail") }}</div>
          <div class="drawer-sub">
            {{ schema || "—" }}
            <span v-if="row.columns?.length">· {{ row.columns.length }} {{ t("lh.columns") }}</span>
            <el-tag v-if="row.dataset_id" size="small" effect="plain"
                    class="dataset-tag">{{ t("lh.inCatalog") }}</el-tag>
          </div>
        </div>
        <div class="drawer-actions">
          <el-button size="small" :loading="busy.overview" @click="refreshAll">
            {{ t("lh.refresh") }}
          </el-button>
          <el-button v-if="canEdit" size="small" @click="queryTable">
            {{ t("lh.openQuery") }}
          </el-button>
          <el-button v-if="canEdit" size="small" type="primary"
                     @click="emit('schedule', row.table)">
            {{ t("lh.schedule") }}
          </el-button>
        </div>
      </div>
    </template>

    <el-tabs v-model="tab" @tab-change="ensure">
      <el-tab-pane :label="t('lh.tabOverview')" name="overview">
        <div v-loading="busy.overview">
          <el-alert v-if="overviewError" type="error" :closable="false"
                    :title="overviewError" />
          <template v-if="health">
            <div class="stat-grid">
              <div class="stat">
                <span class="stat-label">{{ t("lh.status") }}</span>
                <el-tag size="small" :type="healthTone">{{ health.status }}</el-tag>
              </div>
              <div class="stat">
                <span class="stat-label">{{ t("lh.files") }}</span>
                <b>{{ health.files }}</b>
              </div>
              <div class="stat">
                <span class="stat-label">{{ t("lh.size") }}</span>
                <b>{{ fmtSize(health.size_bytes) }}</b>
              </div>
              <div class="stat">
                <span class="stat-label">{{ t("lh.smallFiles") }}</span>
                <b>{{ health.small_files }}</b>
              </div>
              <div class="stat">
                <span class="stat-label">{{ t("lh.snapshots") }}</span>
                <b>{{ health.snapshots }}</b>
              </div>
              <div class="stat">
                <span class="stat-label">{{ t("lh.partitions") }}</span>
                <b>{{ health.partitions }}</b>
              </div>
            </div>
            <el-alert v-if="health.issues?.length" type="warning" :closable="false"
                      class="issues">
              <ul>
                <li v-for="issue in health.issues" :key="issue">{{ issue }}</li>
              </ul>
            </el-alert>
            <div class="quick">
              <el-button size="small" @click="goTab('data')">{{ t("lh.preview") }}</el-button>
              <el-button size="small" @click="goTab('snapshots')">{{ t("lh.timeTravel") }}</el-button>
              <el-button size="small" @click="goTab('files')">{{ t("lh.tabFiles") }}</el-button>
              <el-button size="small" @click="goTab('maintenance')">{{ t("lh.maintain") }}</el-button>
              <el-button v-if="row.dataset_id" size="small" @click="openCatalog">
                {{ t("lh.openCatalog") }}
              </el-button>
            </div>
            <h4 class="section-title">{{ t("lh.recentSnapshots") }}</h4>
            <el-table :data="snapshots.slice(0, 5)" size="small">
              <el-table-column prop="snapshot_id" label="ID" width="170" />
              <el-table-column prop="committed_at" :label="t('lh.time')" min-width="170" />
              <el-table-column prop="operation" :label="t('lh.operation')" width="110" />
              <el-table-column :label="t('lh.summary')" min-width="240">
                <template #default="{ row: snap }">
                  <span class="mono">{{ summaryText(snap.summary) }}</span>
                </template>
              </el-table-column>
            </el-table>
          </template>
        </div>
      </el-tab-pane>

      <el-tab-pane :label="t('lh.tabColumns')" name="columns">
        <el-table :data="columns" size="small" v-loading="busy.columns"
                  :empty-text="t('lh.noColumns')">
          <el-table-column prop="name" :label="t('lh.column')" min-width="220">
            <template #default="{ row: col }">
              <span class="mono">{{ col.name }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="type" :label="t('lh.type')" min-width="180">
            <template #default="{ row: col }">
              <span class="mono">{{ col.type }}</span>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane :label="t('lh.tabData')" name="data">
        <div class="inline-toolbar">
          <el-select v-model="previewLimit" size="small" style="width: 120px"
                     :aria-label="t('lh.rows')" @change="loadPreview">
            <el-option :value="50" label="50" />
            <el-option :value="100" label="100" />
            <el-option :value="200" label="200" />
          </el-select>
          <el-button size="small" :loading="busy.data" @click="loadPreview">
            {{ t("lh.refresh") }}
          </el-button>
          <el-button v-if="canEdit" size="small" @click="queryTable">
            {{ t("lh.openQuery") }}
          </el-button>
          <span class="spacer" />
          <span class="hint">{{ previewResult.rows.length }} {{ t("lh.rows") }}</span>
        </div>
        <el-table :data="previewResult.rows" size="small" v-loading="busy.data"
                  max-height="520" border>
          <el-table-column v-for="col in previewResult.columns" :key="col"
                           :prop="col" :label="col" min-width="140"
                           show-overflow-tooltip>
            <template #default="{ row: dataRow }">
              <span class="mono">{{ fmtCell(col, dataRow[col]) }}</span>
            </template>
          </el-table-column>
        </el-table>
        <empty-state v-if="!busy.data && !previewResult.rows.length"
                     :title="t('lh.noRows')" :description="t('lh.noRowsHint')" />
      </el-tab-pane>

      <el-tab-pane :label="t('lh.tabSnapshots')" name="snapshots">
        <div v-loading="busy.snapshots">
          <el-table :data="snapshots" size="small" max-height="380">
            <el-table-column prop="snapshot_id" label="ID" width="170" />
            <el-table-column prop="committed_at" :label="t('lh.time')" min-width="170" />
            <el-table-column prop="operation" :label="t('lh.operation')" width="110" />
            <el-table-column :label="t('lh.summary')" min-width="240">
              <template #default="{ row: snap }">
                <span class="mono">{{ summaryText(snap.summary) }}</span>
              </template>
            </el-table-column>
          </el-table>

          <div class="panel-block">
            <h4 class="section-title">{{ t("lh.compare") }}</h4>
            <div class="inline-toolbar">
              <el-select v-model="diffFrom" size="small" filterable
                         style="width: 220px" :placeholder="t('lh.from')"
                         :aria-label="t('lh.from')">
                <el-option v-for="snap in snapshots" :key="snap.snapshot_id"
                           :value="snap.snapshot_id"
                           :label="`${snap.snapshot_id} · ${snap.committed_at}`" />
              </el-select>
              <span class="arrow">→</span>
              <el-select v-model="diffTo" size="small" filterable
                         style="width: 220px" :placeholder="t('lh.to')"
                         :aria-label="t('lh.to')">
                <el-option v-for="snap in snapshots" :key="snap.snapshot_id"
                           :value="snap.snapshot_id"
                           :label="`${snap.snapshot_id} · ${snap.committed_at}`" />
              </el-select>
              <el-button size="small" :loading="diffing" @click="compareSnapshots">
                {{ t("lh.compare") }}
              </el-button>
            </div>
            <el-table v-if="diff" :data="diff.changes" size="small"
                      class="diff-table">
              <el-table-column prop="key" :label="t('lh.metric')" min-width="180" />
              <el-table-column prop="from" :label="t('lh.from')" width="130" />
              <el-table-column prop="to" :label="t('lh.to')" width="130" />
              <el-table-column :label="t('lh.delta')" width="130">
                <template #default="{ row: change }">
                  <span :class="change.delta < 0 ? 'delta-down' : 'delta-up'">
                    {{ change.delta > 0 ? "+" : "" }}{{ change.delta }}
                  </span>
                </template>
              </el-table-column>
            </el-table>
          </div>

          <div class="panel-block">
            <h4 class="section-title">{{ t("lh.timeTravel") }}</h4>
            <div class="inline-toolbar">
              <el-select v-model="travelSnapshot" size="small" filterable clearable
                         style="width: 240px" :aria-label="t('lh.snapshot')"
                         :placeholder="t('lh.snapshot')">
                <el-option v-for="snap in snapshots" :key="snap.snapshot_id"
                           :value="snap.snapshot_id"
                           :label="`${snap.snapshot_id} · ${snap.committed_at}`" />
              </el-select>
              <el-input v-model="travelTimestamp" size="small" clearable
                        style="width: 210px"
                        placeholder="2026-11-24 10:00:00" />
              <el-button size="small" type="primary" :loading="traveling"
                         @click="runTravel">{{ t("lh.query") }}</el-button>
            </div>
            <el-table v-if="travelResult.rows.length" :data="travelResult.rows"
                      size="small" max-height="340" border>
              <el-table-column v-for="col in travelResult.columns" :key="col"
                               :prop="col" :label="col" min-width="130"
                               show-overflow-tooltip />
            </el-table>
          </div>

          <div v-if="canEdit" class="panel-block">
            <h4 class="section-title">{{ t("lh.rollback") }}</h4>
            <div class="inline-toolbar">
              <span class="hint">{{ t("lh.rollbackHint") }}</span>
              <el-select v-model="rollbackTarget" size="small" filterable
                         style="width: 240px"
                         :aria-label="t('lh.rollback')"
                         :placeholder="t('lh.snapshot')">
                <el-option v-for="snap in snapshots" :key="snap.snapshot_id"
                           :value="snap.snapshot_id"
                           :label="`${snap.snapshot_id} · ${snap.committed_at}`" />
              </el-select>
              <span class="spacer" />
              <el-button size="small" type="danger" plain :loading="rollingBack"
                         :disabled="!rollbackTarget" @click="rollbackSnapshot">
                {{ t("lh.rollback") }}
              </el-button>
            </div>
          </div>
        </div>
      </el-tab-pane>

      <el-tab-pane :label="t('lh.tabFiles')" name="files">
        <div class="inline-toolbar">
          <el-button size="small" :loading="busy.files" @click="loadFiles">
            {{ t("lh.refresh") }}
          </el-button>
          <span class="hint">{{ files.length }} {{ t("lh.files") }}</span>
          <span class="spacer" />
          <el-input v-model="fileFilter" size="small" clearable
                    style="width: 240px" :placeholder="t('lh.filterFiles')" />
        </div>
        <el-table :data="filteredFiles" size="small" v-loading="busy.files"
                  max-height="560" border>
          <el-table-column v-for="col in fileColumns" :key="col" :prop="col"
                           :label="col" min-width="150" show-overflow-tooltip>
            <template #default="{ row: fileRow }">
              <span class="mono">{{ fmtCell(col, fileRow[col]) }}</span>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane :label="t('lh.tabPartitions')" name="partitions">
        <div class="inline-toolbar">
          <el-button size="small" :loading="busy.partitions" @click="loadPartitions">
            {{ t("lh.refresh") }}
          </el-button>
          <span class="hint">{{ partitions.length }} {{ t("lh.partitions") }}</span>
        </div>
        <el-table :data="partitions" size="small" v-loading="busy.partitions"
                  max-height="560" border>
          <el-table-column v-for="col in partitionColumns" :key="col" :prop="col"
                           :label="col" min-width="150" show-overflow-tooltip>
            <template #default="{ row: partRow }">
              <span class="mono">{{ fmtCell(col, partRow[col]) }}</span>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane :label="t('lh.tabMaintenance')" name="maintenance">
        <div class="split">
          <section-card :title="t('lh.manualMaintenance')">
            <el-form label-width="120px" size="small">
              <el-form-item :label="t('lh.optimize')">
                <el-switch v-model="maintain.optimize" />
              </el-form-item>
              <el-form-item :label="t('lh.expire')">
                <el-switch v-model="maintain.expire_snapshots" />
              </el-form-item>
              <el-form-item :label="t('lh.retention')">
                <el-input v-model="maintain.retention" placeholder="7d" />
              </el-form-item>
              <el-form-item :label="t('lh.threshold')">
                <el-input v-model="maintain.file_size_threshold"
                          placeholder="128MB" />
              </el-form-item>
            </el-form>
            <div class="inline-toolbar">
              <el-button v-if="canEdit" size="small" type="primary"
                         :loading="maintain.running" @click="runMaintenance">
                {{ t("lh.execute") }}
              </el-button>
              <el-button size="small" @click="emit('schedule', row.table)">
                {{ t("lh.schedule") }}
              </el-button>
            </div>
            <el-table v-if="maintain.results.length" :data="maintain.results"
                      size="small" class="result-table">
              <el-table-column prop="table" :label="t('lh.table')" />
              <el-table-column prop="optimize" :label="t('lh.optimize')" />
              <el-table-column prop="expire" :label="t('lh.expire')" />
            </el-table>
          </section-card>

          <section-card :title="t('lh.tableProperties')">
            <div v-for="(item, index) in properties" :key="index" class="prop-row">
              <el-input v-model="item.key" size="small" :placeholder="t('lh.propertyName')" />
              <el-input v-model="item.value" size="small" :placeholder="t('lh.propertyValue')" />
              <el-button link type="danger" :aria-label="t('common.remove')"
                         @click="properties.splice(index, 1)">×</el-button>
            </div>
            <div class="inline-toolbar">
              <el-button size="small" @click="properties.push({ key: '', value: '' })">
                {{ t("lh.addProperty") }}
              </el-button>
              <span class="spacer" />
              <el-button v-if="canEdit" size="small" type="primary"
                         :loading="savingProps" @click="saveProperties">
                {{ t("lh.saveProperties") }}
              </el-button>
            </div>
            <p class="hint">{{ t("lh.propertiesHint") }}</p>
          </section-card>
        </div>
      </el-tab-pane>

      <el-tab-pane :label="t('lh.tabGovernance')" name="governance">
        <div class="governance">
          <template v-if="row.dataset_id">
            <section-card :title="t('lh.catalogAsset')">
              <div class="inline-toolbar">
                <el-button size="small" @click="openCatalog">
                  {{ t("lh.openCatalog") }}
                </el-button>
                <el-button size="small" @click="openCatalogTab('impact')">
                  {{ t("lh.openLineage") }}
                </el-button>
                <el-button size="small" @click="openQuality">
                  {{ t("lh.openQuality") }}
                </el-button>
                <el-button size="small" @click="openGrants">
                  {{ t("lh.openGrants") }}
                </el-button>
              </div>
              <p class="hint">{{ t("lh.catalogHint") }}</p>
            </section-card>
          </template>
          <template v-else>
            <empty-state :title="t('lh.notSynced')" :description="t('lh.notSyncedHint')" />
            <div class="inline-toolbar center">
              <el-button v-if="canEdit" size="small" type="primary"
                         :loading="syncing" @click="syncMetadata">
                {{ t("lh.syncNow") }}
              </el-button>
            </div>
          </template>
        </div>
      </el-tab-pane>
    </el-tabs>

    <template #footer>
      <el-button @click="open = false">{{ t("lh.close") }}</el-button>
    </template>
  </el-drawer>
</template>

<script setup>
import { computed, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { api, errMsg } from "../../api";
import { t } from "../../i18n";
import SectionCard from "../../components/ui/SectionCard.vue";
import EmptyState from "../../components/EmptyState.vue";

const props = defineProps({
  modelValue: Boolean,
  table: { type: Object, default: null },
  datasourceId: { type: [Number, String], default: null },
  schema: { type: String, default: "" },
  initialTab: { type: String, default: "overview" },
  canEdit: Boolean,
});
const emit = defineEmits(["update:modelValue", "refresh", "schedule"]);
const router = useRouter();

const open = computed({
  get: () => props.modelValue,
  set: (value) => emit("update:modelValue", value),
});
const row = computed(() => props.table || {});
const tab = ref("overview");
const health = ref(null);
const overviewError = ref("");
const columns = ref([]);
const snapshots = ref([]);
const files = ref([]);
const partitions = ref([]);
const previewResult = ref({ columns: [], rows: [] });
const previewLimit = ref(100);
const fileFilter = ref("");
const diffFrom = ref(null);
const diffTo = ref(null);
const rollbackTarget = ref(null);
const diff = ref(null);
const diffing = ref(false);
const travelSnapshot = ref(null);
const travelTimestamp = ref("");
const travelResult = ref({ columns: [], rows: [] });
const traveling = ref(false);
const rollingBack = ref(false);
const maintain = reactive({
  optimize: true, expire_snapshots: true, retention: "7d",
  file_size_threshold: "128MB", running: false, results: [],
});
const properties = ref([{ key: "gc.enabled", value: "true" }]);
const savingProps = ref(false);
const syncing = ref(false);
const busy = reactive({
  overview: false, columns: false, data: false, snapshots: false,
  files: false, partitions: false, maintenance: false, governance: false,
});

const healthTone = computed(() => ({
  ok: "success", warning: "warning", critical: "danger",
}[health.value?.status] || "info"));

const filteredFiles = computed(() => {
  const needle = fileFilter.value.trim().toLowerCase();
  if (!needle) return files.value;
  return files.value.filter((file) => Object.values(file).some(
    (value) => String(value ?? "").toLowerCase().includes(needle)));
});

const fileColumns = computed(() => columnsOf(files.value));
const partitionColumns = computed(() => columnsOf(partitions.value));

function columnsOf(rows) {
  if (!rows.length) return [];
  const keys = Object.keys(rows[0]);
  const preferred = ["file_path", "file_size_in_bytes", "record_count",
                     "partition", "partition_data", "file_count",
                     "total_size", "data_file_count"];
  return [
    ...preferred.filter((key) => keys.includes(key)),
    ...keys.filter((key) => !preferred.includes(key)),
  ];
}

function qs(extra = {}) {
  const params = new URLSearchParams();
  if (props.datasourceId) params.set("datasource_id", props.datasourceId);
  if (props.schema) params.set("schema", props.schema);
  for (const [key, value] of Object.entries(extra)) {
    if (value !== undefined && value !== null && value !== "") {
      params.set(key, value);
    }
  }
  return params.toString();
}

function tablePath() {
  return `/lakehouse/tables/${encodeURIComponent(row.value.table)}`;
}

function fmtSize(value) {
  const number = Number(value || 0);
  if (number > 1024 ** 3) return (number / 1024 ** 3).toFixed(1) + " GB";
  if (number > 1024 ** 2) return (number / 1024 ** 2).toFixed(1) + " MB";
  if (number > 1024) return (number / 1024).toFixed(1) + " KB";
  return number + " B";
}

function fmtTime(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString();
}

function fmtCell(key, value) {
  if (value === null || value === undefined) return "—";
  if (typeof value === "object") return JSON.stringify(value);
  if (/(size|bytes)/i.test(key) && !Number.isNaN(Number(value))) {
    return fmtSize(value);
  }
  if (/(time|_at)$/i.test(key)) return fmtTime(value);
  if (typeof value === "number") return value.toLocaleString();
  return String(value);
}

function summaryText(value) {
  if (!value) return "";
  if (typeof value === "string") return value;
  return Object.entries(value).map(([key, item]) => `${key}=${item}`).join(", ");
}

async function loadHealth() {
  busy.overview = true;
  overviewError.value = "";
  try {
    health.value = await api.get(`${tablePath()}/health?${qs()}`);
  } catch (error) {
    overviewError.value = errMsg(error);
  } finally {
    busy.overview = false;
  }
}

async function loadColumns() {
  busy.columns = true;
  try {
    const result = await api.get(`${tablePath()}/columns?${qs()}`);
    columns.value = result.columns || [];
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    busy.columns = false;
  }
}

async function loadPreview() {
  busy.data = true;
  try {
    previewResult.value = await api.get(
      `${tablePath()}/preview?${qs({ limit: previewLimit.value })}`);
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    busy.data = false;
  }
}

async function loadSnapshots() {
  busy.snapshots = true;
  try {
    const result = await api.get(
      `${tablePath()}/snapshots?${qs({ limit: 100 })}`);
    snapshots.value = result.snapshots || [];
    if (!diffTo.value) diffTo.value = snapshots.value[0]?.snapshot_id || null;
    if (!diffFrom.value) diffFrom.value = snapshots.value[1]?.snapshot_id || null;
    if (!rollbackTarget.value) {
      rollbackTarget.value = snapshots.value[1]?.snapshot_id
        || snapshots.value[0]?.snapshot_id || null;
    }
    if (!travelSnapshot.value) {
      travelSnapshot.value = snapshots.value[0]?.snapshot_id || null;
    }
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    busy.snapshots = false;
  }
}

async function loadFiles() {
  busy.files = true;
  try {
    const result = await api.get(`${tablePath()}/files?${qs({ limit: 500 })}`);
    files.value = result.files || [];
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    busy.files = false;
  }
}

async function loadPartitions() {
  busy.partitions = true;
  try {
    const result = await api.get(
      `${tablePath()}/partitions?${qs({ limit: 500 })}`);
    partitions.value = result.partitions || [];
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    busy.partitions = false;
  }
}

function ensure(name) {
  if (name === "overview") loadHealth();
  else if (name === "columns" && !columns.value.length) loadColumns();
  else if (name === "data" && !previewResult.value.rows.length) loadPreview();
  else if (name === "snapshots" && !snapshots.value.length) loadSnapshots();
  else if (name === "files" && !files.value.length) loadFiles();
  else if (name === "partitions" && !partitions.value.length) loadPartitions();
}

function goTab(name) {
  tab.value = name;
  ensure(name);
}

function refreshAll() {
  loadHealth();
  if (tab.value === "columns") loadColumns();
  else if (tab.value === "data") loadPreview();
  else if (tab.value === "snapshots") loadSnapshots();
  else if (tab.value === "files") loadFiles();
  else if (tab.value === "partitions") loadPartitions();
}

async function compareSnapshots() {
  if (!diffFrom.value || !diffTo.value) return;
  diffing.value = true;
  diff.value = null;
  try {
    diff.value = await api.get(
      `${tablePath()}/snapshot-diff?${qs({ from_id: diffFrom.value,
                                          to_id: diffTo.value })}`);
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    diffing.value = false;
  }
}

async function runTravel() {
  traveling.value = true;
  try {
    travelResult.value = await api.post(`${tablePath()}/time-travel`, {
      datasource_id: Number(props.datasourceId),
      schema_name: props.schema || null,
      snapshot_id: travelSnapshot.value || null,
      timestamp: travelSnapshot.value ? null : (travelTimestamp.value || null),
      limit: 100,
    });
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    traveling.value = false;
  }
}

async function rollbackSnapshot() {
  if (!rollbackTarget.value) return;
  try {
    await ElMessageBox.confirm(
      t("lh.rollbackConfirm").replace("{id}", rollbackTarget.value),
      t("lh.rollback"), { type: "warning" });
  } catch (error) {
    return;
  }
  rollingBack.value = true;
  try {
    await api.post(`${tablePath()}/rollback`, {
      datasource_id: Number(props.datasourceId),
      schema_name: props.schema || null,
      snapshot_id: rollbackTarget.value,
    });
    ElMessage.success(t("lh.rolledBack"));
    await loadSnapshots();
    await loadHealth();
    emit("refresh");
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    rollingBack.value = false;
  }
}

async function runMaintenance() {
  try {
    await ElMessageBox.confirm(t("lh.maintainConfirm"), t("lh.maintain"),
                               { type: "warning" });
  } catch (error) {
    return;
  }
  maintain.running = true;
  maintain.results = [];
  try {
    const result = await api.post("/lakehouse/maintain", {
      datasource_id: Number(props.datasourceId),
      schema_name: props.schema || null,
      tables: [row.value.table],
      optimize: maintain.optimize,
      expire_snapshots: maintain.expire_snapshots,
      retention: maintain.retention,
      file_size_threshold: maintain.file_size_threshold,
    });
    maintain.results = result.results || [];
    ElMessage.success(t("lh.maintainQueued"));
    await loadHealth();
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    maintain.running = false;
  }
}

async function saveProperties() {
  const payload = {};
  for (const item of properties.value) {
    if (item.key.trim()) payload[item.key.trim()] = item.value;
  }
  if (!Object.keys(payload).length) {
    ElMessage.warning(t("lh.propertyRequired"));
    return;
  }
  savingProps.value = true;
  try {
    const result = await api.post(`${tablePath()}/properties`, {
      datasource_id: Number(props.datasourceId),
      schema_name: props.schema || null,
      properties: payload,
    });
    ElMessage.success(`${t("lh.propertiesSubmitted")} #${result.job_id}`);
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    savingProps.value = false;
  }
}

async function syncMetadata() {
  syncing.value = true;
  try {
    const result = await api.post("/lakehouse/sync", {
      datasource_id: Number(props.datasourceId),
    });
    ElMessage.success(t("lh.synced").replace("{n}", result.tables));
    emit("refresh");
  } catch (error) {
    ElMessage.error(errMsg(error));
  } finally {
    syncing.value = false;
  }
}

function queryTable() {
  const query = {
    datasource_id: props.datasourceId,
    schema: props.schema,
    table: row.value.table,
    autorun: "1",
  };
  router.push({ path: "/workbench", query });
}

function openCatalog() {
  if (row.value.dataset_id) router.push(`/catalog/${row.value.dataset_id}`);
}

function openCatalogTab(name) {
  if (row.value.dataset_id) {
    router.push({ path: `/catalog/${row.value.dataset_id}`,
                  query: { tab: name } });
  }
}

function openQuality() {
  router.push({ path: "/quality",
                query: { dataset_id: row.value.dataset_id } });
}

function openGrants() {
  router.push({ path: "/grants",
                query: { dataset_id: row.value.dataset_id } });
}

function reset() {
  health.value = null;
  overviewError.value = "";
  columns.value = [];
  snapshots.value = [];
  files.value = [];
  partitions.value = [];
  previewResult.value = { columns: [], rows: [] };
  diff.value = null;
  diffFrom.value = null;
  diffTo.value = null;
  rollbackTarget.value = null;
  travelSnapshot.value = null;
  travelTimestamp.value = "";
  travelResult.value = { columns: [], rows: [] };
  maintain.results = [];
  maintain.optimize = true;
  maintain.expire_snapshots = true;
  maintain.retention = "7d";
  maintain.file_size_threshold = "128MB";
  properties.value = [{ key: "gc.enabled", value: "true" }];
  fileFilter.value = "";
  tab.value = props.initialTab || "overview";
  loadHealth();
  loadSnapshots();
  if (tab.value !== "overview" && tab.value !== "snapshots") {
    ensure(tab.value);
  }
}

watch([() => props.modelValue, () => props.table?.table], () => {
  if (props.modelValue && props.table?.table) reset();
});
</script>

<style scoped>
.drawer-head { display: flex; align-items: flex-start; justify-content: space-between;
               gap: 16px; width: 100%; }
.drawer-title { font-size: var(--text-lg); font-weight: 600; color: var(--odf-ink);
                word-break: break-all; }
.drawer-sub { display: flex; align-items: center; gap: 8px; margin-top: 4px;
              color: var(--odf-muted); font-size: var(--text-xs); }
.dataset-tag { margin-left: 4px; }
.drawer-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.stat-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr));
             gap: 10px; margin-bottom: 12px; }
.stat { border: 1px solid var(--odf-rule-soft); border-radius: var(--radius-md);
        padding: 10px 12px; display: flex; flex-direction: column; gap: 4px;
        background: var(--odf-surface); }
.stat-label { color: var(--odf-muted); font-size: var(--text-xs); }
.stat b { font-size: var(--text-md); }
.issues { margin-bottom: 12px; }
.issues ul { margin: 0; padding-left: 18px; }
.quick { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 16px; }
.section-title { margin: 16px 0 8px; font-size: var(--text-sm); color: var(--odf-ink); }
.inline-toolbar { display: flex; align-items: center; gap: 8px; margin-bottom: 10px;
                  flex-wrap: wrap; }
.inline-toolbar.center { justify-content: center; }
.spacer { flex: 1; }
.arrow { color: var(--odf-muted); }
.panel-block { border-top: 1px solid var(--odf-rule-soft); margin-top: 16px;
               padding-top: 12px; }
.diff-table { margin-top: 10px; }
.delta-up { color: var(--odf-green); font-weight: 600; }
.delta-down { color: var(--odf-red); font-weight: 600; }
.split { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
         gap: 14px; }
.result-table { margin-top: 12px; }
.prop-row { display: flex; align-items: center; gap: 6px; margin-bottom: 6px; }
.governance { display: flex; flex-direction: column; gap: 12px; }
.hint { color: var(--odf-muted); font-size: var(--text-xs); margin: 0; }
.mono { font-family: ui-monospace, monospace; font-size: var(--text-xs); }
@media (max-width: 900px) {
  .stat-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .split { grid-template-columns: 1fr; }
}
</style>
