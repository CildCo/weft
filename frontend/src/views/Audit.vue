<template>
  <admin-shell name="admin-audit">
    <page-header icon="audit" :title="t('menu.audit')"
                 :intro="t('audit.intro')" />
    <div class="toolbar">
      <el-input v-model="actor" :placeholder="t('audit.filterActor')" clearable
                style="width: 200px" />
      <el-input v-model="action" :placeholder="t('audit.filterAction')" clearable
                style="width: 200px" />
      <el-input v-model="q" :placeholder="t('audit.filterQ')" clearable
                style="width: 220px" @keyup.enter="load" />
      <div class="spacer" />
      <el-popover placement="bottom" :width="190" trigger="click">
        <template #reference>
          <el-button>{{ t("audit.columns") }}</el-button>
        </template>
        <el-checkbox v-for="col in columnOptions" :key="col.key"
                     :model-value="visible.columns.includes(col.key)"
                     @change="toggleColumn(col.key)">
          {{ col.label }}
        </el-checkbox>
      </el-popover>
      <el-button @click="load" :loading="loading">{{ t("audit.query") }}</el-button>
      <el-button @click="exportCsv">{{ t("audit.export") }}</el-button>
    </div>

    <el-card class="card" shadow="never">
      <div ref="tableWrap" class="audit-table">
        <el-skeleton v-if="loading && !rows.length" :rows="6" animated />
        <el-table-v2 v-else-if="rows.length" :columns="v2Columns"
                     :data="rows" :width="tableWidth" :height="520"
                     :row-height="42" :header-height="40" row-key="id" fixed
                     :row-event-handlers="rowHandlers" />
        <empty-state v-else :title="t('audit.empty')" />
      </div>
      <table-pager :page="page" :page-size="pageSize" :total="total"
                   @update:page="setPage"
                   @update:page-size="setPageSize" />
    </el-card>

    <el-drawer v-model="drawer" :title="t('audit.drawerTitle')" size="520px">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="ID">{{ current.id }}</el-descriptions-item>
        <el-descriptions-item :label="t('audit.actor')">{{ current.actor }}</el-descriptions-item>
        <el-descriptions-item :label="t('audit.action')">{{ current.action }}</el-descriptions-item>
        <el-descriptions-item :label="t('audit.target')">{{ current.target }}</el-descriptions-item>
        <el-descriptions-item :label="t('audit.at')">{{ fmtDate(current.at) }}</el-descriptions-item>
      </el-descriptions>
      <h4>{{ t("audit.detail") }}</h4>
      <json-view :value="current.detail || {}" />
    </el-drawer>
  </admin-shell>
</template>

<script setup>
import AdminShell from "../components/shell/AdminShell.vue";
import { computed, h, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { api, errMsg, getToken } from "../api";
import { fmtDate, t } from "../i18n";
import { loadPrefs, savePrefs } from "../prefs";
import EmptyState from "../components/EmptyState.vue";
import JsonView from "../components/JsonView.vue";
import PageHeader from "../components/PageHeader.vue";
import TablePager from "../components/ui/TablePager.vue";
import { usePagedList } from "../composables/usePagedList";

const prefs = loadPrefs("audit", { actor: "", action: "", q: "",
                                    pageSize: 20, columns: null });
const columnOptions = computed(() => [
  { key: "id", label: "ID" },
  { key: "actor", label: t("audit.actor") },
  { key: "action", label: t("audit.action") },
  { key: "target", label: t("audit.target") },
  { key: "at", label: t("audit.at") },
  { key: "detail", label: t("audit.detail") },
]);
const visible = ref({
  columns: Array.isArray(prefs.columns) && prefs.columns.length
    ? prefs.columns : columnOptions.value.map((col) => col.key),
});
const tableWrap = ref(null);
const tableWidth = ref(1000);
let observer = null;

const v2Columns = computed(() => {
  const shown = visible.value.columns;
  const cols = [];
  if (shown.includes("id")) {
    cols.push({ key: "id", dataKey: "id", title: "ID", width: 80 });
  }
  if (shown.includes("actor")) {
    cols.push({ key: "actor", dataKey: "actor", title: t("audit.actor"),
                width: 150 });
  }
  if (shown.includes("action")) {
    cols.push({ key: "action", dataKey: "action", title: t("audit.action"),
                width: 190 });
  }
  if (shown.includes("target")) {
    cols.push({ key: "target", dataKey: "target", title: t("audit.target"),
                width: 160 });
  }
  if (shown.includes("at")) {
    cols.push({ key: "at", dataKey: "at", title: t("audit.at"), width: 200,
                cellRenderer: ({ cellData }) => h("span", fmtDate(cellData)) });
  }
  if (shown.includes("detail")) {
    cols.push({ key: "detail", dataKey: "detail", title: t("audit.detail"),
                width: 0, flexGrow: 1,
                cellRenderer: ({ cellData }) =>
                  h("span", { class: "mono" }, JSON.stringify(cellData)) });
  }
  return cols;
});

const rowHandlers = { onClick: ({ rowData }) => showDetail(rowData) };

function toggleColumn(key) {
  const current = visible.value.columns;
  visible.value.columns = current.includes(key)
    ? current.filter((item) => item !== key)
    : [...current, key];
}
const actor = ref(prefs.actor);
const action = ref(prefs.action);
const q = ref(prefs.q);
const audit = usePagedList({
  pageSize: prefs.pageSize || 20,
  immediate: false,
  filters: () => ({
    actor: actor.value.trim(),
    action: action.value.trim(),
    q: q.value.trim(),
  }),
  fetcher: ({ page, page_size, actor: byActor, action: byAction, q: needle }) => {
    const params = new URLSearchParams({
      page: String(page), page_size: String(page_size),
    });
    if (byActor) params.set("actor", byActor);
    if (byAction) params.set("action", byAction);
    if (needle) params.set("q", needle);
    return api.get(`/audit?${params.toString()}`);
  },
  onError: (error) => ElMessage.error(errMsg(error)),
});
const {
  items: rows, total, page, pageSize, loading,
  load, setPage, setPageSize, schedule,
} = audit;
watch([q, actor, action], () => schedule(true));
watch([q, actor, action, pageSize, visible], () => savePrefs("audit", {
  actor: actor.value, action: action.value, q: q.value,
  pageSize: pageSize.value, columns: visible.value.columns,
}), { deep: true });
const drawer = ref(false);
const current = ref({});

async function exportCsv() {
  try {
    const p = new URLSearchParams({ limit: "5000" });
    if (actor.value) p.set("actor", actor.value);
    if (action.value) p.set("action", action.value);
    if (q.value) p.set("q", q.value);
    const r = await fetch("/api/v1/audit/export?" + p.toString(), {
      headers: { Authorization: "Bearer " + getToken() },
    });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const blob = await r.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "audit.csv";
    a.click();
    URL.revokeObjectURL(a.href);
  } catch (e) {
    ElMessage.error(t("audit.exportFailed") + ": " + errMsg(e));
  }
}
function showDetail(row) {
  current.value = row;
  drawer.value = true;
}
onMounted(() => {
  load();
  if (tableWrap.value) {
    tableWidth.value = tableWrap.value.clientWidth;
    observer = new ResizeObserver((entries) => {
      tableWidth.value = Math.max(320,
        Math.floor(entries[0].contentRect.width));
    });
    observer.observe(tableWrap.value);
  }
});

onBeforeUnmount(() => observer?.disconnect());
</script>

<style scoped>
.audit-table { width: 100%; }
.audit-table :deep(.el-table-v2__row) { cursor: pointer; }
.audit-table :deep(.mono) {
  font-family: Consolas, "Courier New", monospace;
  font-size: var(--text-xs);
}
.card {
  border-radius: 0;
  border: 1px solid var(--odf-rule-soft);
}
.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 10px;
}
.mono {
  font-family: Consolas, monospace;
  font-size: var(--text-xs);
}
.detail {
  background: var(--odf-ink);
  color: var(--odf-rule-soft);
  padding: 14px;
  border-radius: 0;
  font-size: var(--text-xs);
  overflow: auto;
}
:deep(.clickable) {
  cursor: pointer;
}
</style>
