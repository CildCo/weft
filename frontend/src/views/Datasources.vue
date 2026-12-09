<template>
  <list-page name="datasources" icon="source"
             :title="t('menu.datasources')" :intro="t('ds.intro')">
    <template #actions>
      <el-button v-if="canEdit" size="small" @click="quickOpen = true">
        {{ t("quick.button") }}
      </el-button>
      <el-button v-if="canEdit" size="small" type="primary"
                 @click="openCreate">{{ t("ds.new") }}</el-button>
    </template>
    <template #filters>
      <el-input v-model="q" :placeholder="t('ds.searchPlaceholder')" clearable
                style="width: 240px" :prefix-icon="Search" />
      <el-select v-model="kind" clearable :placeholder="t('ds.allKinds')"
                 :aria-label="t('ds.colKind')" style="width: 180px">
        <el-option-group v-for="group in connectorGroups"
                         :key="group.key" :label="t('ds.group.' + group.key)">
          <el-option v-for="item in group.items" :key="item.kind"
                     :value="item.kind" :label="item.label" />
        </el-option-group>
      </el-select>
    </template>
    <template #filters-actions>
      <el-button size="small" @click="load" :loading="loading">
        {{ t("ds.refresh") }}
      </el-button>
    </template>

    <el-table :data="rows" size="small" v-loading="loading">
        <el-table-column prop="id" :label="t('ds.colId')" width="70" />
        <el-table-column :label="t('ds.colName')" min-width="190">
          <template #default="{ row }">
            <span class="entity-cell">
              <entity-icon type="source" :size="20" />
              <b>{{ row.name }}</b>
            </span>
          </template>
        </el-table-column>
        <el-table-column :label="t('ds.colKind')" width="170">
          <template #default="{ row }">
            <el-tag size="small" effect="plain">{{ kindLabel(row.kind) }}</el-tag>
            <el-tag v-if="pipelineOnly(row)" size="small" type="warning"
                    class="cap-tag">{{ t("ds.pipelineOnly") }}</el-tag>
            <el-tag v-else-if="row.capabilities && !row.capabilities.query"
                    size="small" type="warning" class="cap-tag">
              {{ t("ds.noQuery") }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column :label="t('ds.colConnection')" min-width="260">
          <template #default="{ row }">
            <span class="mono">{{ connSummary(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column class-name="actions-cell"
                         :label="t('ds.colActions')" width="150" fixed="right">
          <template #default="{ row }">
            <el-button link @click="test(row)">{{ t("ds.test") }}</el-button>
            <action-menu :items="rowActions(row)"
                         @command="onRowCommand(row, $event)" />
          </template>
        </el-table-column>
      </el-table>
      <empty-state v-if="!loading && !rows.length"
                   :title="t('ds.noDatasources')" :description="t('ds.intro')"
                   :action-text="canEdit ? t('ds.new') : ''" @action="openCreate" />
      <table-pager :page="page" :page-size="pageSize" :total="total"
                   @update:page="setPage"
                   @update:page-size="setPageSize" />

    <el-dialog v-model="dialog" :title="dialogTitle" width="760px"
               class="ds-dialog" top="4vh">
      <el-form label-width="96px">
        <form-section :title="t('ds.sectionBasic')">
        <el-form-item :label="t('ds.name')" required>
          <el-input v-model="form.name" :placeholder="t('ds.namePlaceholder')" />
        </el-form-item>
        <el-form-item :label="t('ds.colKind')" required>
          <el-select v-model="form.kind" style="width: 100%"
                     :disabled="!!editId" @change="onKindChange">
            <el-option-group v-for="group in connectorGroups"
                             :key="group.key"
                             :label="t('ds.group.' + group.key)">
              <el-option v-for="item in group.items" :key="item.kind"
                         :value="item.kind" :label="item.label" />
            </el-option-group>
          </el-select>
          <div v-if="editId" class="hint">{{ t("ds.kindLocked") }}</div>
        </el-form-item>
        </form-section>
        <form-section :title="t('ds.sectionConnection')">
        <div class="ds-fields">
        <el-form-item v-for="field in currentFields" :key="field.key"
                      :class="{ wide: field.type === 'json' }"
                      :label="fieldLabel(field)"
                      :required="field.required">
          <template v-if="field.key === 'path' && form.kind === 'file'">
            <el-select v-model="form.values[field.key]" filterable allow-create
                       default-first-option style="width: 100%"
                       :placeholder="t('ds.pickFile')">
              <el-option v-for="item in files" :key="item.id"
                         :value="item.path" :label="fileLabel(item)"
                         :disabled="!item.path" />
            </el-select>
            <div class="hint">{{ t("ds.filePickHint") }}</div>
            <el-button size="small" :loading="uploading"
                       @click="fileInput.click()">
              {{ t("ds.uploadFile") }}
            </el-button>
            <input ref="fileInput" type="file" hidden
                   @change="uploadPicked" />
          </template>
          <el-select v-else-if="field.type === 'select'"
                     v-model="form.values[field.key]" style="width: 100%">
            <el-option v-for="option in field.options || []"
                       :key="option" :value="option" :label="option" />
          </el-select>
          <el-input-number v-else-if="field.type === 'number'"
                           v-model="form.values[field.key]" :min="1"
                           :max="65535" controls-position="right"
                           style="width: 100%" />
          <code-editor v-else-if="field.type === 'json'"
                       v-model="form.values[field.key]" language="json"
                       min-height="140px" :label="fieldLabel(field)" />
          <el-input v-else v-model="form.values[field.key]"
                    :type="field.type === 'password' ? 'password' : 'text'"
                    :show-password="field.type === 'password'"
                    :placeholder="placeholderFor(field)" />
          <div v-if="field.secret && form.values['has_' + field.key]"
               class="hint">{{ t("ds.keepPassword") }}</div>
        </el-form-item>
        </div>

        <div class="cap-row">
          <span class="cap-label">{{ t("ds.capabilities") }}</span>
          <el-tag v-for="cap in currentCapabilities" :key="cap" size="small"
                  type="info">{{ t("ds.cap." + cap) }}</el-tag>
        </div>
        </form-section>
        <form-section :title="t('ds.sectionAdvanced')" :default-open="false">
        <el-form-item v-if="editId" :label="t('ds.autoSync')">
          <el-input-number v-model="form.autoSync" :min="0" :max="10080"
                           controls-position="right" style="width: 100%" />
          <div class="hint">{{ t("ds.autoSyncHint") }}</div>
        </el-form-item>
        <div v-if="form.kind !== 'file'" class="test-row">
          <el-button :loading="testing" @click="testDraft">
            {{ testing ? t("ds.testing") : t("ds.testConnection") }}
          </el-button>
          <el-tag v-if="testResult" :type="testResult.ok ? 'success' : 'danger'">
            {{ testResult.ok ? t("ds.connOk") : t("ds.testFailed") }}
          </el-tag>
          <span v-if="testResult && testResult.error" class="test-error">
            {{ testResult.error }}
          </span>
        </div>
        <p v-else class="hint test-row">{{ t("ds.testAfterSave") }}</p>
        </form-section>
      </el-form>
      <template #footer>
        <el-button @click="dialog = false">{{ t("ds.cancel") }}</el-button>
        <el-button type="primary" :loading="saving" @click="save">
          {{ t("ds.save") }}
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="maintainOpen" :title="t('ds.maintain')" width="520px">
      <el-form label-width="96px">
        <el-form-item :label="t('ds.schema')">
          <el-input v-model="maintain.schema"
                    :placeholder="t('ds.schemaPlaceholder')" />
        </el-form-item>
        <el-form-item :label="t('ds.table')">
          <tags-field v-model="maintain.tables"
                      :placeholder="t('ds.tablesPlaceholder')" />
        </el-form-item>
        <el-form-item :label="t('ds.optimize')">
          <el-switch v-model="maintain.optimize" />
        </el-form-item>
        <el-form-item :label="t('ds.expire')">
          <el-switch v-model="maintain.expire" />
        </el-form-item>
        <el-form-item :label="t('ds.retention')">
          <el-input-number :model-value="retentionNumber" :min="1"
                           :max="3650" controls-position="right"
                           style="width: 120px"
                           @update:model-value="setRetentionNumber" />
          <el-select v-model="retentionUnit" style="width: 90px">
            <el-option value="d" :label="t('ds.days')" />
            <el-option value="h" :label="t('ds.hours')" />
          </el-select>
        </el-form-item>
      </el-form>
      <el-table v-if="maintain.results.length" :data="maintain.results"
                size="small">
        <el-table-column prop="table" :label="t('ds.table')" />
        <el-table-column prop="optimize" :label="t('ds.optimizeCol')" />
        <el-table-column prop="expire" :label="t('ds.snapshotCol')" />
      </el-table>
      <template #footer>
        <el-button @click="maintainOpen = false">{{ t("ds.close") }}</el-button>
        <el-button type="primary" :loading="maintain.running"
                   @click="runMaintain">{{ t("ds.execute") }}</el-button>
      </template>
    </el-dialog>

    <quick-sync-dialog v-model="quickOpen" />
    <el-drawer v-model="healthOpen" :title="t('ds.healthTitle')" size="620px">
      <p class="runs-sub">{{ healthName }}</p>
      <el-table :data="healthRows" size="small">
        <el-table-column prop="action" :label="t('ds.healthAction')" width="100" />
        <el-table-column prop="status" :label="t('ds.healthStatus')" width="90" />
        <el-table-column prop="duration_ms" :label="t('ds.healthMs')" width="90" />
        <el-table-column prop="at" :label="t('ds.healthAt')" width="170" />
        <el-table-column prop="error" :label="t('ds.healthError')" min-width="160" />
      </el-table>
      <el-empty v-if="!healthRows.length" :description="t('ds.healthEmpty')" />
    </el-drawer>
    <el-drawer v-model="tablesDrawer" :title="`${t('ds.table')} · ${current.name}`" size="520px">
      <el-table :data="tables" size="small">
        <el-table-column prop="schema" label="Schema" width="100" />
        <el-table-column prop="table" :label="t('ds.table')" />
        <el-table-column :label="t('ds.columnCount')" width="90">
          <template #default="{ row }">{{ (row.columns || []).length }}</template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!tables.length" :description="t('ds.noTables')" />
    </el-drawer>

    <el-dialog v-model="limitsOpen" :title="t('ds.limits')" width="460px">
      <el-form label-width="96px">
        <el-form-item :label="t('ds.maxQueriesPerMin')">
          <el-input-number v-model="limitsForm.max_queries_per_min"
                           :min="0" :max="100000" />
        </el-form-item>
        <el-form-item :label="t('ds.maxRunningJobs')">
          <el-input-number v-model="limitsForm.max_running_jobs"
                           :min="0" :max="100000" />
        </el-form-item>
      </el-form>
      <p class="muted">{{ t("ds.limitsHint") }}</p>
      <p class="muted" v-if="limitsUsage">
        {{ t("ds.usageNow") }}: {{ limitsUsage.queries_last_min }}
        {{ t("ds.queriesPerMinShort") }} · {{ limitsUsage.running_jobs }}
        {{ t("ds.runningShort") }}
      </p>
      <template #footer>
        <el-button @click="limitsOpen = false">{{ t("common.cancel") }}</el-button>
        <el-button type="primary" :loading="saving" @click="saveLimits">
          {{ t("common.save") }}
        </el-button>
      </template>
    </el-dialog>
  </list-page>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { Search } from "@element-plus/icons-vue";
import { useRoute } from "vue-router";
import { api, canWrite, errMsg } from "../api";
import { loadPrefs, savePrefs } from "../prefs";
import { t } from "../i18n";
import EmptyState from "../components/EmptyState.vue";
import EntityIcon from "../components/EntityIcon.vue";
import ListPage from "../components/ui/ListPage.vue";
import ActionMenu from "../components/ui/ActionMenu.vue";
import FormSection from "../components/ui/FormSection.vue";
import QuickSyncDialog from "../components/QuickSyncDialog.vue";
import TablePager from "../components/ui/TablePager.vue";
import TagsField from "../components/ui/TagsField.vue";
import CodeEditor from "../components/ui/CodeEditor.vue";
import { usePagedList } from "../composables/usePagedList";

const tables = ref([]);
const files = ref([]);
const fileInput = ref(null);
const uploading = ref(false);
const saving = ref(false);
const dialog = ref(false);
const quickOpen = ref(false);
const editId = ref(null);
const tablesDrawer = ref(false);
const current = ref({});
const catalog = ref({ groups: [], connectors: [] });
const prefs = loadPrefs("datasources", { q: "", kind: "", pageSize: 10 });
const q = ref(prefs.q);
const kind = ref(prefs.kind);
const list = usePagedList({
  pageSize: prefs.pageSize || 20,
  immediate: false,
  filters: () => ({ q: q.value.trim(), kind: kind.value }),
  fetcher: ({ page, page_size, q: needle, kind: value }) => {
    const params = new URLSearchParams({
      page: String(page), page_size: String(page_size),
    });
    if (needle) params.set("q", needle);
    if (value) params.set("kind", value);
    return api.get(`/datasources/page?${params.toString()}`);
  },
  onError: (error) => ElMessage.error(errMsg(error)),
});
const {
  items: rows, total, page, pageSize, loading,
  load: loadPage, setPage, setPageSize, schedule,
} = list;
watch([q, kind], () => schedule(true));
const canEdit = canWrite();

function rowActions(row) {
  const items = [];
  if (canEdit) items.push({ key: "edit", label: t("ds.edit") });
  if (capability(row, "metadata")) {
    items.push({ key: "sync", label: t("ds.sync") },
               { key: "tables", label: t("ds.tablesButton") });
  }
  items.push({ key: "health", label: t("ds.health") });
  if (canEdit) items.push({ key: "limits", label: t("ds.limits") });
  if (canEdit && row.kind === "trino") {
    items.push({ key: "maintain", label: t("ds.maintain") });
  }
  if (canEdit) {
    items.push({ divider: true },
               { key: "delete", label: t("ds.delete"), danger: true });
  }
  return items;
}

function onRowCommand(row, command) {
  if (command === "edit") openEdit(row);
  else if (command === "sync") sync(row);
  else if (command === "tables") showTables(row);
  else if (command === "health") openHealth(row);
  else if (command === "limits") openLimits(row);
  else if (command === "maintain") openMaintain(row);
  else if (command === "delete") remove(row);
}
const route = useRoute();
const form = reactive({ name: "", kind: "postgres", values: {},
                        autoSync: 0 });
const healthOpen = ref(false);
const healthRows = ref([]);
const healthName = ref("");
const testing = ref(false);
const testResult = ref(null);
const limitsOpen = ref(false);
const limitsUsage = ref(null);
const limitsForm = reactive({ datasource_id: 0, max_queries_per_min: 0,
                              max_running_jobs: 0 });
const maintainOpen = ref(false);
const maintain = reactive({ datasource_id: 0, schema: "", tables: "",
                            optimize: true, expire: true, retention: "7d",
                            running: false, results: [] });
const retentionNumber = computed(() => parseInt(maintain.retention, 10) || 7);
const retentionUnit = computed({
  get() {
    return (maintain.retention || "7d").replace(/^\d+/, "") || "d";
  },
  set(unit) {
    maintain.retention = `${retentionNumber.value}${unit}`;
  },
});

function setRetentionNumber(value) {
  maintain.retention = `${value}${retentionUnit.value}`;
}

watch([q, kind], () => { page.value = 1; });
watch([q, kind, pageSize], () => savePrefs("datasources", {
  q: q.value, kind: kind.value, pageSize: pageSize.value,
}));

const connectorGroups = computed(() => {
  const items = catalog.value.connectors || [];
  return (catalog.value.groups || []).map((group) => ({
    key: group.key,
    items: items.filter((item) => item.group === group.key),
  })).filter((group) => group.items.length);
});
const specs = computed(() => Object.fromEntries(
  (catalog.value.connectors || []).map((item) => [item.kind, item])));
const currentSpec = computed(() => specs.value[form.kind]);
const currentFields = computed(() => currentSpec.value?.fields || []);
const currentCapabilities = computed(() => {
  const caps = currentSpec.value?.capabilities || {};
  return ["test", "metadata", "query", "source", "sink"]
    .filter((key) => caps[key]);
});
const dialogTitle = computed(() =>
  editId.value ? t("ds.editTitle") : t("ds.new"));

function kindLabel(value) {
  return specs.value[value]?.label || value;
}

function capability(row, key) {
  return !!(row.capabilities && row.capabilities[key]);
}

function pipelineOnly(row) {
  return row.capabilities && !row.capabilities.metadata &&
    !row.capabilities.query;
}

function connSummary(row) {
  const c = row.config || {};
  if (c.url) return c.url;
  if (c.path) return c.path;
  const host = c.host ? `${c.host}:${c.port || ""}` : "";
  return `${host}${c.database ? "/" + c.database : ""}`;
}

function fieldLabel(field) {
  const key = "dsf." + field.key;
  const text = t(key);
  return text === key ? field.label : text;
}

function placeholderFor(field) {
  if (field.type === "password" || field.type === "json") {
    return form.values["has_" + field.key] ? t("ds.keepPassword") : "";
  }
  if (field.key === "port") return "";
  return field.placeholder || "";
}

function resetValues(spec, values = {}) {
  form.values = {};
  for (const field of spec?.fields || []) {
    form.values[field.key] = values[field.key] ??
      (field.default !== undefined ? field.default : "");
  }
  for (const [key, value] of Object.entries(values || {})) {
    if (key.startsWith("has_")) form.values[key] = value;
  }
}

function onKindChange() {
  resetValues(currentSpec.value);
  testResult.value = null;
  if (form.kind === "file") loadFiles();
}

async function loadCatalog() {
  try {
    catalog.value = await api.get("/datasources/connectors");
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function loadFiles() {
  try {
    const out = await api.get("/files?page=1&page_size=100");
    files.value = out.items || out || [];
  } catch (e) {
    files.value = [];
  }
}

function fileLabel(file) {
  const size = file.size ? `${(file.size / 1024).toFixed(1)} KB` : "";
  return size ? `${file.name} · ${size}` : file.name;
}

async function uploadPicked(event) {
  const file = event.target.files && event.target.files[0];
  event.target.value = "";
  if (!file) return;
  uploading.value = true;
  try {
    const out = await api.upload(file);
    files.value = [out, ...files.value.filter((item) => item.id !== out.id)];
    if (out.path) {
      form.values.path = out.path;
    } else {
      ElMessage.warning(t("ds.fileBackendNoPath"));
    }
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    uploading.value = false;
  }
}

function load() {
  return loadPage();
}

function openCreate() {
  editId.value = null;
  form.name = "";
  form.kind = "postgres";
  resetValues(currentSpec.value);
  testResult.value = null;
  dialog.value = true;
}

function openEdit(row) {
  editId.value = row.id;
  form.name = row.name;
  form.kind = row.kind;
  resetValues(currentSpec.value, row.config || {});
  form.autoSync = row.auto_sync_minutes || 0;
  testResult.value = null;
  if (row.kind === "file") loadFiles();
  dialog.value = true;
}

function validateDraft() {
  if (!form.name.trim()) return t("ds.nameRequired");
  for (const field of currentFields.value) {
    if (!field.required) continue;
    const value = form.values[field.key];
    if (value === null || value === undefined || value === "") {
      return t("ds.requiredField").replace("{field}", fieldLabel(field));
    }
  }
  return "";
}

function draftConfig() {
  const config = {};
  for (const field of currentFields.value) {
    config[field.key] = form.values[field.key];
  }
  const has = form.values.has_password;
  if (has) config.has_password = true;
  return config;
}

async function testDraft() {
  const problem = validateDraft();
  if (problem) {
    ElMessage.warning(problem);
    return;
  }
  testing.value = true;
  testResult.value = null;
  try {
    testResult.value = await api.post("/datasources/test", {
      kind: form.kind, config: draftConfig(),
      datasource_id: editId.value || undefined,
    });
  } catch (e) {
    testResult.value = { ok: false, error: errMsg(e) };
  } finally {
    testing.value = false;
  }
}

async function save() {
  const problem = validateDraft();
  if (problem) {
    ElMessage.warning(problem);
    return;
  }
  saving.value = true;
  try {
    const body = { name: form.name.trim(), kind: form.kind,
                   config: draftConfig(), auto_sync_minutes: form.autoSync };
    if (editId.value) {
      await api.put(`/datasources/${editId.value}`, body);
    } else {
      await api.post("/datasources", body);
    }
    dialog.value = false;
    await load();
    ElMessage.success(editId.value ? t("ds.saved") : t("ds.created"));
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    saving.value = false;
  }
}

async function openLimits(row) {
  try {
    const data = await api.get(`/datasources/${row.id}/limits`);
    limitsForm.datasource_id = row.id;
    limitsForm.max_queries_per_min = data.max_queries_per_min || 0;
    limitsForm.max_running_jobs = data.max_running_jobs || 0;
    limitsUsage.value = data.usage || null;
    limitsOpen.value = true;
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function saveLimits() {
  saving.value = true;
  try {
    await api.put(`/datasources/${limitsForm.datasource_id}/limits`, {
      max_queries_per_min: limitsForm.max_queries_per_min,
      max_running_jobs: limitsForm.max_running_jobs,
    });
    ElMessage.success(t("ds.limitsSaved"));
    limitsOpen.value = false;
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    saving.value = false;
  }
}

function openMaintain(row) {
  maintain.datasource_id = row.id;
  maintain.schema = "";
  maintain.tables = "";
  maintain.optimize = true;
  maintain.expire = true;
  maintain.retention = "7d";
  maintain.results = [];
  maintainOpen.value = true;
}

async function runMaintain() {
  maintain.running = true;
  try {
    const tables = maintain.tables.split(",").map((x) => x.trim())
      .filter(Boolean);
    const out = await api.post("/lakehouse/maintain", {
      datasource_id: maintain.datasource_id,
      schema_name: maintain.schema.trim() || null,
      tables,
      optimize: maintain.optimize,
      expire_snapshots: maintain.expire,
      retention: maintain.retention,
    });
    maintain.results = out.results || [];
    ElMessage.success(`${t("ds.maintainDone")}${out.schema} · ${maintain.results.length} ${t("ds.tableUnit")}`);
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    maintain.running = false;
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(
      `${t("ds.deleteConfirmPrefix")}${row.name}${t("ds.deleteConfirmSuffix")}`,
      t("ds.deleteTitle"), { type: "warning" });
  } catch (e) {
    return;
  }
  try {
    await api.del(`/datasources/${row.id}`);
    ElMessage.success(t("ds.deleted"));
    await load();
  } catch (e) {
    const text = errMsg(e);
    if (!text.includes("force=true")) {
      ElMessage.error(text);
      return;
    }
    try {
      await ElMessageBox.confirm(
        `${text}${t("ds.forceConfirmSuffix")}`, t("ds.inUseTitle"),
        { type: "warning" });
    } catch (cancel) {
      return;
    }
    try {
      await api.del(`/datasources/${row.id}?force=true`);
      ElMessage.success(t("ds.deleted"));
      await load();
    } catch (forceError) {
      ElMessage.error(errMsg(forceError));
    }
  }
}

async function test(row) {
  try {
    const r = await api.post(`/datasources/${row.id}/test`);
    if (r.ok) {
      ElMessage.success(t("ds.connOk"));
    } else {
      ElMessage.error(`${t("ds.testFailed")}: ${r.error || ""}`);
    }
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function sync(row) {
  try {
    const r = await api.post(`/datasources/${row.id}/sync`);
    ElMessage.success(`${t("ds.synced")}${r.tables} ${t("ds.tableUnit")}`);
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function openHealth(row) {
  healthName.value = row.name;
  healthOpen.value = true;
  healthRows.value = [];
  try {
    healthRows.value = await api.get(`/datasources/${row.id}/health`);
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function showTables(row) {
  current.value = row;
  tablesDrawer.value = true;
  try {
    tables.value = await api.tablesOf(row.id);
  } catch (e) {
    tables.value = [];
    ElMessage.error(errMsg(e));
  }
}

onMounted(loadCatalog);
onMounted(load);
onMounted(() => { if (route.query.new && canEdit) openCreate(); });
</script>

<style scoped>
.entity-cell {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.runs-sub { margin: 0 0 12px; color: var(--odf-muted); font-size: var(--text-xs); }
.card {
  border-radius: var(--radius-lg);
  border: 1px solid var(--odf-rule-soft);
}
.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 10px;
}
.mono { font-family: var(--odf-mono); font-size: var(--text-xs); color: var(--odf-ink); }
.cap-tag { margin-left: 6px; }
.cap-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin: 4px 0 14px 100px;
}
.cap-label { color: var(--odf-muted); font-size: var(--text-xs); margin-right: 4px; }
.test-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: 100px;
  flex-wrap: wrap;
}
.test-error {
  color: var(--odf-red);
  font-size: var(--text-xs);
  max-width: 360px;
  word-break: break-all;
}
</style>


<style>
.ds-dialog { max-height: 92vh; }
.ds-dialog .el-dialog__body {
  max-height: calc(92vh - 190px);
  overflow-y: auto;
}
.ds-dialog .el-dialog__footer {
  border-top: 1px solid var(--odf-rule-soft);
  padding-top: 12px;
}
.ds-fields {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  column-gap: 16px;
}
.ds-fields .wide { grid-column: 1 / -1; }
@media (max-width: 760px) {
  .ds-fields { grid-template-columns: 1fr; }
}
</style>
