<template>
  <studio-shell raw name="dashboard-editor">
    <div class="dash-editor">
    <page-toolbar>
      <template #left>
        <el-button link @click="$router.push('/dashboards')"
                   :aria-label="t('common.back')">←</el-button>
        <el-input v-model="name" size="small"
                  :aria-label="t('dash.name')"
                  style="width: 220px" @change="rename" />
        <el-tag size="small" :type="published ? 'success' : 'info'">
          {{ published ? t("dedit.published") : t("dedit.draft") }}
        </el-tag>
          <save-state :dirty="draftDirty" :saving="draftSaving"
                      :saved="draftSaved" />
        <favorite-button type="dashboard" :id="id" />
      </template>
      <template #center>
        <el-radio-group v-model="device" size="small">
          <el-radio-button value="desktop">{{ t("device.desktop") }}</el-radio-button>
          <el-radio-button value="mobile">{{ t("device.mobile") }}</el-radio-button>
        </el-radio-group>
        <span v-if="dataGeneratedAt" class="freshness">
          {{ t("fresh.asOf").replace("{time}", dataTime) }}
          <el-tag v-if="dataCached" size="small" type="info">
            {{ t("fresh.cached") }}
          </el-tag>
        </span>
      </template>
      <template #right>
        <history-controls :can-undo="canUndo" :can-redo="canRedo"
                          @undo="history.undo" @redo="history.redo" />
        <selection-toolbar v-if="selectedIds.length && !previewing"
                           :count="selectedIds.length"
                           :can-paste="clipboardHas"
                           @duplicate="duplicateSelected"
                           @copy="copySelected" @paste="pasteClipboard"
                           @delete="removeSelected" />
        <el-button size="small" :type="previewing ? 'warning' : ''"
                   @click="previewing = !previewing">
          {{ previewing ? t("edit.design") : t("edit.preview") }}
        </el-button>
        <el-button size="small" @click="save()">{{ t("dedit.save") }}</el-button>
        <el-button size="small" type="primary" @click="impactOpen = true">
          {{ t("dedit.publish") }}
        </el-button>
        <action-menu :items="headerActions" @command="onHeaderCommand" />
      </template>
    </page-toolbar>
    <share-dialog ref="shareRef" kind="dashboards" :asset-id="id"
                  :published="published" hide-trigger />

    <div class="body">
      <aside class="palette">
        <div class="label">{{ t("dedit.components") }}</div>
        <el-button size="small" type="primary" class="add"
                   @click="galleryOpen = true">
          + {{ t("gallery.add") }}
        </el-button>
        <div class="label" style="margin-top: 14px">{{ t("dedit.filterParams") }}</div>
        <div v-for="(p, i) in content.params" :key="i" class="param-row">
          <el-input v-model="p.name" size="small" :placeholder="t('dedit.paramNamePlaceholder')"
                    @change="resetParams" />
          <el-select v-model="p.type" size="small" style="width: 88px"
                     @change="resetParams">
            <el-option v-for="pt in paramTypes" :key="pt" :value="pt"
                       :label="pt" />
          </el-select>
          <el-input v-model="p.default" size="small" :placeholder="t('dedit.defaultValue')"
                    @change="resetParams" />
          <el-button link type="danger" size="small"
                     @click="removeParam(i)":aria-label="t('common.remove')">×</el-button>
        </div>
        <el-button size="small" class="add" @click="addParam">
          {{ t("dedit.addParam") }}
        </el-button>
        <p class="hint">{{ t("dedit.dragHint") }}</p>
        <layers-panel :items="content.widgets" :selected-ids="selectedIds"
                      @select="selectWidgetById"
                      @reorder="reorderWidget" @move="moveWidget" />
      </aside>

      <main class="canvas" tabindex="0" :aria-label="t('menu.dashboards')">
        <DashboardFilters :params="content.params || []"
                          :value="paramValues"
                          @update:value="setParams"
                          @refresh="refresh" @reset="resetFilterParams" />
        <DashboardGrid :widgets="content.widgets" :data="data"
                       :columns="content.columns"
                       :row-height="content.row_height"
                       :selected-ids="previewing ? [] : selectedIds"
                       :readonly="previewing"
                       :stacked="device === 'mobile' ? true : null"
                       drillable
                       @select="selectWidget" @select-many="selectMany"
                       @change="dirty = true"
                       @drag-start="onDragStart"
                       @change-end="onCanvasChangeEnd"
                       @filter="onFilter" @drill="onDrill" />
      </main>

      <aside class="config">
        <template v-if="selected">
          <div class="config-head">
            <h4>{{ selected.type }} {{ t("dedit.configSuffix") }}</h4>
            <el-button link type="danger" @click="removeSelected">{{ t("dedit.delete") }}</el-button>
          </div>
          <chart-config-panel :widget="selected" :columns="content.columns"
                              :params="content.params" :metrics="metrics"
                              :datasets="datasets" :dims="metricDims"
                              :filter-columns="filterColumns" :ops="ops"
                              :value-options="valueOptions" :is-chart="isChart"
                              @metric-change="loadMetric"
                              @dimension-change="syncEmit"
                              @dataset-change="onDatasetChange"
                              @table-metric-change="chooseTableMetric"
                              @add-filter="addFilter"
                              @remove-filter="removeFilter"
                              @enable-emit="enableEmit"
                              @set-interaction="setInteractionType"
                              @upload-map="loadGeo" />
        </template>
        <el-empty v-else :description="t('dedit.emptyWidgets')" :image-size="60" />
      </aside>
    </div>

    <el-drawer v-model="versionsOpen" :title="t('dedit.versions')" size="480px"
               @open="loadVersions">
      <el-table :data="versions" size="small">
        <el-table-column prop="version" :label="t('dedit.version')" width="70" />
        <el-table-column prop="status" :label="t('dedit.status')" width="100" />
        <el-table-column prop="created_by" :label="t('dedit.createdBy')" />
        <el-table-column :label="t('dedit.actions')" width="150">
          <template #default="{ row }">
            <el-button link @click="openDiff(row)">
              {{ t("dedit.compare") }}
            </el-button>
            <el-button link :disabled="row.current || row.status === 'draft'"
                       @click="rollback(row)">{{ t("dedit.rollback") }}</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-drawer>
    <version-diff-drawer v-model="diffOpen" :asset-id="id"
                         :version="diffVersion" :current="content" />
    <publish-impact-dialog v-model="impactOpen" :asset-id="id"
                           @confirm="publish" />
    <chart-gallery v-model="galleryOpen" @select="addFromGallery" />

    <lineage-drawer v-model="lineageOpen" :asset-id="id" />
    <governance-drawer v-model="governanceOpen" :asset-id="id" />
    <asset-activity-drawer v-model="commentsOpen" :asset-id="id"
                           asset-type="dashboard" />
    <drill-drawer v-model="drillOpen" :asset-id="id" :widget="drill.widget"
                  :dimension="drill.dimension" :value="drill.value"
                  :params="paramValues" />
    <report-drawer v-model="reportOpen" :asset-id="id"
                   :published="published" />
    </div>
  </studio-shell>
</template>

<script setup>
import StudioShell from "../studio/StudioShell.vue";
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { api, errMsg } from "../api";
import { t } from "../i18n";
import FavoriteButton from "../components/FavoriteButton.vue";
import DashboardGrid from "../studio/dashboard/DashboardGrid.vue";
import DashboardFilters from "../studio/dashboard/DashboardFilters.vue";
import HistoryControls from "../components/HistoryControls.vue";
import ChartGallery from "../studio/dashboard/ChartGallery.vue";
import ChartConfigPanel from "../studio/dashboard/ChartConfigPanel.vue";
import PageToolbar from "../components/ui/PageToolbar.vue";
import ActionMenu from "../components/ui/ActionMenu.vue";
import { bindHistoryKeys, useHistory } from "../composables/useHistory";
import DrillDrawer from "../studio/dashboard/DrillDrawer.vue";
import ReportDrawer from "../studio/dashboard/ReportDrawer.vue";
import ShareDialog from "../studio/share/ShareDialog.vue";
import LineageDrawer from "../components/LineageDrawer.vue";
import GovernanceDrawer from "../components/GovernanceDrawer.vue";
import AssetActivityDrawer from "../components/AssetActivityDrawer.vue";
import VersionDiffDrawer from "../components/VersionDiffDrawer.vue";
import PublishImpactDialog from "../components/PublishImpactDialog.vue";
import LayersPanel from "../studio/shared/LayersPanel.vue";
import SelectionToolbar from "../studio/shared/SelectionToolbar.vue";
import { useSelection } from "../studio/shared/selection";
import { cloneWidget, clipboardCount, putClipboard, readClipboard }
  from "../studio/shared/clipboard";
import { resolveGridCollisions } from "../studio/shared/grid";
import { useCanvasKeys } from "../studio/shared/useCanvasKeys";
import { useDraftSafety } from "../draftSafety";
import SaveState from "../components/ui/SaveState.vue";

const route = useRoute();
const router = useRouter();
const id = Number(route.params.id);
const name = ref("");
const published = ref(false);
const content = ref({ columns: 12, row_height: 80, params: [],
                      widgets: [] });
const galleryOpen = ref(false);
const history = useHistory(content);
const { canUndo, canRedo } = history;
bindHistoryKeys(history);
const paramValues = ref({});
const paramTypes = ["string", "number", "date", "bool"];
const ops = ["=", "!=", ">", ">=", "<", "<=", "in", "like",
             "is null", "is not null"];
const data = ref({});
const selection = useSelection();
const selectedIds = selection.ids;
const selected = computed(
  () => content.value.widgets.find(
    (w) => w.id === selection.primaryId.value) || null);
const clipboardHas = ref(clipboardCount("dashboard-widget") > 0);
const metrics = ref([]);
const datasets = ref([]);
const metricContent = ref(null);
const loadingData = ref(false);
const versions = ref([]);
const versionsOpen = ref(false);
const lineageOpen = ref(false);
const governanceOpen = ref(false);
const commentsOpen = ref(false);
const diffOpen = ref(false);
const diffVersion = ref(0);
const impactOpen = ref(false);
const dataGeneratedAt = ref("");
const dataCached = ref(false);
const dataTime = computed(() => dataGeneratedAt.value
  ? new Date(dataGeneratedAt.value).toLocaleTimeString() : "");

function openDiff(row) {
  diffVersion.value = row.version;
  diffOpen.value = true;
}
const drillOpen = ref(false);
const drill = ref({ widget: null, dimension: null, value: null });
const reportOpen = ref(false);
const draftVersion = ref(null);
const dirty = ref(false);
const previewing = ref(false);
const device = ref("desktop");
const shareRef = ref(null);
const headerActions = computed(() => [
  { key: "validate", label: t("dedit.validate") },
  { key: "refresh", label: t("dedit.refreshData") },
  { key: "versions", label: t("dedit.versions") },
  { key: "lineage", label: t("lin.button") },
  { key: "governance", label: t("gov.button") },
  { key: "comments", label: t("asset.comments") },
  { key: "report", label: t("report.button") },
  { key: "share", label: t("share.share") },
  { divider: true },
  { key: "run", label: t("dedit.run"), disabled: !published.value },
]);

function onHeaderCommand(command) {
  if (command === "validate") validate();
  else if (command === "refresh") refresh();
  else if (command === "versions") versionsOpen.value = true;
  else if (command === "lineage") lineageOpen.value = true;
  else if (command === "governance") governanceOpen.value = true;
  else if (command === "comments") commentsOpen.value = true;
  else if (command === "report") reportOpen.value = true;
  else if (command === "share") shareRef.value?.open();
  else if (command === "run" && published.value) {
    router.push(`/dashboards/${id}/run`);
  }
}
function addFromGallery(type) {
  add({ type });
}

const types = computed(() => [
  { type: "card", label: t("dedit.typeCard") },
  { type: "line", label: t("dedit.typeLine") },
  { type: "bar", label: t("dedit.typeBar") },
  { type: "area", label: t("dedit.typeArea") },
  { type: "pie", label: t("dedit.typePie") },
  { type: "map", label: t("dedit.typeMap") },
  { type: "pivot", label: t("dedit.typePivot") },
  { type: "table", label: t("dedit.typeTable") },
  { type: "text", label: t("dedit.text") },
]);

const metricDims = computed(() => modelDims(metricContent.value));
const isChart = computed(
  () => ["line", "bar", "area", "pie", "map"].includes(
    selected.value?.type));
const filterColumns = computed(() => {
  const wid = selected.value?.id;
  return data.value?.[wid]?.columns || [];
});
const valueOptions = computed(() => {
  const m = metricContent.value;
  if (!m) return [];
  const alias = (m.measure || {}).as || "value";
  return [...new Set([...modelDims(m), alias])];
});

function modelDims(content) {
  if (!content) return [];
  const dims = [...(content.dimensions || [])];
  const column = content.time?.column;
  if (column && !dims.includes(column)) dims.push(column);
  return dims;
}

async function load() {
  const a = await api.get(`/dashboards/${id}`);
  name.value = a.name;
  draftVersion.value = a.draft_version;
  published.value = Boolean(a.published);
  const selId = selected.value?.id;
  const draft = a.draft || {};
  content.value = {
    columns: draft.columns || 12,
    row_height: draft.row_height || 80,
    params: draft.params || [],
    widgets: draft.widgets || [],
  };
  for (const widget of content.value.widgets) {
    if (!widget.format) {
      widget.format = { legend: true, labels: false, smooth: true,
                        numberFormat: "auto" };
    }
  }
  history.reset();
  resetParams();
  selection.prune(content.value.widgets.map((w) => w.id));
  if (selId && content.value.widgets.some((w) => w.id === selId)) {
    selection.replace(selId);
  } else {
    selection.clear();
  }
  metrics.value = ((await api.get("/metrics?page_size=200")).items || [])
    .filter((m) => m.published);
  datasets.value = ((await api.get("/datasets?page_size=200")).items || [])
    .filter((d) => d.published);
  if (selected.value) await loadMetric();
  if (content.value.widgets.length) await refresh();
  draftGuard.reset();
}

function add(ty) {
  const y = content.value.widgets.reduce(
    (m, w) => Math.max(m, w.y + w.h), 0);
  const widget = {
    id: `w_${Date.now()}_${content.value.widgets.length}`,
    type: ty.type,
    title: ty.label,
    x: 0, y, w: ty.type === "card" || ty.type === "text" ? 3 : 6,
    h: ty.type === "card" || ty.type === "text" ? 2 : 4,
    filters: [],
    format: { legend: true, labels: false, smooth: true,
              numberFormat: "auto" },
  };
  if (["card", "line", "bar", "area", "pie", "map"].includes(ty.type)) {
    widget.metric_id = metrics.value[0]?.id || null;
    if (["line", "bar", "area", "pie", "map"].includes(ty.type)) {
      widget.dimension = "";
    }
  }
  if (ty.type === "map") {
    widget.geo_json = null;
    widget.name_property = "name";
  }
  if (ty.type === "pivot") {
    widget.metric_id = metrics.value[0]?.id || null;
    widget.row_dimension = "";
    widget.column_dimension = "";
  }
  if (ty.type === "table") {
    widget.dataset_id = datasets.value[0]?.id || null;
    widget.limit = 100;
  }
  if (ty.type === "text") widget.text = t("dedit.text");
  content.value.widgets.push(widget);
  selection.replace(widget.id);
  dirty.value = true;
  loadMetric();
}

function selectWidget(w, event) {
  const additive = !!(event
    && (event.shiftKey || event.ctrlKey || event.metaKey));
  if (w) selection.toggle(w.id, additive);
  else selection.clear();
  loadMetric();
}

function selectWidgetById(id, event) {
  selectWidget(content.value.widgets.find((w) => w.id === id) || null, event);
}

function selectMany(ids, { additive } = {}) {
  if (additive) selection.add(ids);
  else selection.set(ids);
  loadMetric();
}

function onDragStart(w) {
  if (!selection.isSelected(w.id)) selection.replace(w.id);
  history.pause();
}

function chooseTableMetric() {
  if (selected.value) selected.value.dataset_id = null;
  loadMetric();
}

function onDatasetChange() {
  if (selected.value) selected.value.metric_id = null;
  loadMetric();
}

function removeSelected() {
  if (!selectedIds.value.length) return false;
  const drop = new Set(selectedIds.value);
  content.value.widgets = content.value.widgets.filter(
    (w) => !drop.has(w.id));
  for (const id of drop) delete data.value[id];
  selection.clear();
  dirty.value = true;
  return true;
}

function copySelected() {
  const items = content.value.widgets.filter(
    (w) => selection.isSelected(w.id));
  if (!items.length) return false;
  putClipboard("dashboard-widget", items);
  clipboardHas.value = true;
  return true;
}

function pasteClipboard() {
  const items = readClipboard("dashboard-widget");
  if (!items.length) return false;
  const bottom = content.value.widgets.reduce(
    (max, w) => Math.max(max, w.y + w.h), 0);
  const created = [];
  items.forEach((item, index) => {
    const copy = cloneWidget(item, {
      columns: content.value.columns || 12,
      bottom: bottom + index * 4,
    });
    content.value.widgets.push(copy);
    created.push(copy.id);
  });
  selection.set(created);
  dirty.value = true;
  loadMetric();
  return true;
}

function duplicateSelected() {
  return copySelected() && pasteClipboard();
}

function nudge(dx, dy) {
  const group = content.value.widgets.filter(
    (w) => selection.isSelected(w.id));
  if (!group.length) return false;
  const minX = Math.min(...group.map((w) => w.x));
  const maxRight = Math.max(...group.map((w) => w.x + w.w));
  const minY = Math.min(...group.map((w) => w.y));
  const columns = content.value.columns || 12;
  dx = Math.max(dx, -minX);
  dx = Math.min(dx, columns - maxRight);
  dy = Math.max(dy, -minY);
  for (const w of group) {
    w.x += dx;
    w.y += dy;
  }
  for (const w of group) {
    resolveGridCollisions(content.value.widgets, w, (item) => item);
  }
  dirty.value = true;
  return true;
}

function selectAllWidgets() {
  if (!content.value.widgets.length) return false;
  selection.set(content.value.widgets.map((w) => w.id));
  return true;
}

function reorderWidget(id, dir) {
  const from = content.value.widgets.findIndex((w) => w.id === id);
  if (from < 0) return;
  moveWidget(from, from + dir);
}

function moveWidget(from, to) {
  const list = content.value.widgets;
  if (from === to || from < 0 || to < 0 || to >= list.length) return;
  const [item] = list.splice(from, 1);
  list.splice(to, 0, item);
  dirty.value = true;
}

useCanvasKeys({
  copy: copySelected,
  paste: pasteClipboard,
  duplicate: duplicateSelected,
  remove: removeSelected,
  selectAll: selectAllWidgets,
  escape: () => selection.clear(),
  nudge,
}, computed(() => !galleryOpen.value && !versionsOpen.value
  && !lineageOpen.value && !governanceOpen.value && !drillOpen.value
  && !reportOpen.value && !commentsOpen.value));

function loadGeo(uploadFile) {
  const file = uploadFile?.raw;
  if (!file) return;
  if (file.size > 1500000) {
    ElMessage.error(t("dedit.mapTooLarge"));
    return;
  }
  const reader = new FileReader();
  reader.onload = () => {
    try {
      const geo = JSON.parse(String(reader.result || ""));
      if (geo.type !== "FeatureCollection"
          || !Array.isArray(geo.features) || !geo.features.length) {
        throw new Error("invalid");
      }
      selected.value.geo_json = geo;
      dirty.value = true;
    } catch (e) {
      ElMessage.error(t("dedit.mapInvalid"));
    }
  };
  reader.readAsText(file);
}

async function loadMetric() {
  metricContent.value = null;
  const mid = selected.value?.metric_id;
  const wid = selected.value?.id;
  if (!mid) return;  try {
    const m = await api.get(`/metrics/${mid}`);
    if (!selected.value || selected.value.id !== wid
        || selected.value.metric_id !== mid) return;
    const content = m.published || m.draft;
    metricContent.value = content;
    const dims = modelDims(content);
    const alias = (content?.measure || {}).as || "value";
    const cols = [...dims, alias];
    if (!selected.value.value_column
        || !cols.includes(selected.value.value_column)) {
      selected.value.value_column = alias;
    }
    if (selected.value.dimension
        && !dims.includes(selected.value.dimension)) {
      selected.value.dimension = "";
    }
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function refresh() {
  loadingData.value = true;
  try {
    const r = await api.post(`/dashboards/${id}/data`, {
      limit: 100, params: paramValues.value, content: content.value,
    });
    data.value = r.widgets || {};
    dataGeneratedAt.value = r.generated_at || "";
    dataCached.value = Boolean(r.cached);
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    loadingData.value = false;
  }
}

function resetParams() {
  const values = {};
  for (const p of content.value.params || []) {
    if (p.name) values[p.name] = p.default ?? "";
  }
  paramValues.value = values;
}

function resetFilterParams() {
  resetParams();
  refresh();
}

function setParams(p) {
  paramValues.value = { ...p };
}

function onCanvasChangeEnd() {
  history.commit();
  history.resume();
}

function onFilter({ param, value }) {
  if (!param) return;
  paramValues.value = { ...paramValues.value, [param]: value };
  refresh();
}

function onDrill(context) {
  drill.value = context;
  drillOpen.value = true;
}

function addParam() {
  const used = new Set((content.value.params || []).map((p) => p.name));
  let n = (content.value.params || []).length + 1;
  while (used.has(`p${n}`)) n += 1;
  content.value.params = content.value.params || [];
  content.value.params.push({ name: `p${n}`, type: "string",
                              default: "", required: false });
  resetParams();
}

function removeParam(i) {
  const p = content.value.params[i];
  content.value.params.splice(i, 1);
  for (const w of content.value.widgets) {
    w.filters = (w.filters || []).filter((f) => f.param !== p.name);
    if (w.emit?.param === p.name) w.emit = null;
  }
  resetParams();
}

function addFilter() {
  if (!selected.value) return;
  selected.value.filters = selected.value.filters || [];
  selected.value.filters.push({
    column: filterColumns.value[0] || "",
    op: "=",
    param: content.value.params[0]?.name || "",
  });
}

function removeFilter(i) {
  selected.value.filters.splice(i, 1);
}

function setInteractionType(type) {
  if (!selected.value) return;
  if (type === "filter") {
    selected.value.interaction = null;
    return;
  }
  selected.value.interaction = { type, url: "" };
}

function enableEmit() {
  if (!selected.value) return;
  selected.value.emit = {
    param: content.value.params[0]?.name || "",
    from: isChart.value
      ? (selected.value.dimension || "")
      : (filterColumns.value[0] || ""),
  };
}

function syncEmit() {
  if (selected.value?.emit && isChart.value) {
    selected.value.emit.from = selected.value.dimension || "";
  }
}

async function save(silent = false) {
  try {
    const body = { content: content.value };
    if (draftVersion.value !== null) body.base_version = draftVersion.value;
    const result = await api.put(`/dashboards/${id}/draft`, body);
    draftVersion.value = result.version;
    dirty.value = false;
    if (!silent) ElMessage.success(t("dedit.savedDraft"));
    return true;
  } catch (e) {
    if (/draft changed/i.test(e.message || "")) {
      ElMessageBox.confirm(t("draft.conflict"), t("draft.conflictTitle"),
        { type: "warning" })
        .then(() => load()).catch(() => {});
    } else if (!silent) {
      ElMessage.error(errMsg(e));
    }
    return false;
  }
}

const draftGuard = useDraftSafety({ content, save });
const { dirty: draftDirty, saving: draftSaving,
        saved: draftSaved } = draftGuard;

async function rename() {
  try {
    await api.put(`/dashboards/${id}`, { name: name.value });
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function validate() {
  try {
    const r = await api.post(`/dashboards/${id}/validate`,
                             { content: content.value });
    if (r.valid) ElMessage.success(t("dedit.validated"));
    else ElMessage.error(r.errors.map((e) => e.message).join("; "));
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function publish() {
  const ok = await save();
  if (!ok) return;
  try {
    const result = await api.applyChange("publish_dashboard", id);
    await load();
    ElMessage.success(result && result.pending
      ? t("common.submittedForApproval") : t("dedit.published"));
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function loadVersions() {
  versions.value = await api.get(`/dashboards/${id}/versions`);
}

async function rollback(row) {
  try {
    await ElMessageBox.confirm(
      t("dedit.rollbackConfirm").replace("{version}", row.version),
      t("dedit.rollbackTitle"));
    await api.applyChange("rollback_dashboard", id, { version: row.version });
    await load();
    await loadVersions();
  } catch (e) {
    if (e !== "cancel") ElMessage.error(errMsg(e));
  }
}

onMounted(load);
</script>

<style scoped>
.dash-editor { height: calc(100vh - 104px); display: flex; flex-direction: column;
             background: var(--odf-canvas); border: 1px solid var(--odf-rule-soft);
             border-radius: var(--radius-md); overflow: hidden; }
.body { flex: 1; display: grid; grid-template-columns: 216px 1fr 320px;
        min-height: 0; }
.palette { background: var(--odf-surface); border-right: 1px solid var(--odf-rule-soft); padding: var(--space-3); }
.palette .label { font-size: var(--text-xs); font-weight: 600; color: var(--odf-muted);
                  margin-bottom: var(--space-2); text-transform: uppercase;
                  letter-spacing: 0.04em; }
.palette .add { width: 100%; margin: 0 0 6px; }
.canvas { overflow: auto; padding: var(--space-3); position: relative; }
.config { background: var(--odf-surface); border-left: 1px solid var(--odf-rule-soft); overflow: auto;
          padding: var(--space-3); }
.config-head { display: flex; justify-content: space-between; align-items: center; }
.freshness { display: inline-flex; align-items: center; gap: 6px;
             font-size: var(--text-xs); color: var(--odf-muted); }
h4 { margin: 0 0 var(--space-3); font-size: var(--text-sm); }
.layout { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; }
.param-row { display: flex; gap: 3px; align-items: center;
             margin-bottom: 4px; flex-wrap: wrap; }
.param-row :deep(.el-input) { width: 78px; }
.filter-list { width: 100%; }
.filter-row { display: flex; gap: 3px; align-items: center;
              margin-bottom: 4px; flex-wrap: wrap; }
.map-hint { margin-left: 8px; color: var(--odf-muted); font-size: var(--text-xs); }
</style>
