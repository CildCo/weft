<template>
  <list-page bare name="files">
    <page-header icon="file" :title="t('menu.files')"
                 :intro="t('files.intro')">
      <template #actions>
        <el-button v-if="canEdit" type="primary" size="small"
                   :loading="uploading" @click="fileInput.click()">
          {{ t("files.upload") }}
        </el-button>
        <input ref="fileInput" type="file" hidden @change="onFile" />
      </template>
    </page-header>
    <filter-bar>
      <el-tag size="small" type="info">{{ t("files.storage") }}</el-tag>
      <el-input v-model="q" :placeholder="t('files.search')" clearable
                style="width: 220px" />
      <template #actions>
        <el-button v-if="canEdit" size="small" type="danger"
                   :disabled="!selected.length" @click="removeSelected">
          {{ t("files.deleteSelected").replace("{n}", selected.length) }}
        </el-button>
        <el-button size="small" @click="load" :loading="loading">
          {{ t("files.refresh") }}
        </el-button>
      </template>
    </filter-bar>

    <section-card flush>
      <el-table :data="rows" size="small" :empty-text="t('files.empty')"
                @selection-change="selected = $event">
        <el-table-column v-if="canEdit" type="selection" width="42" />
        <el-table-column :label="t('files.name')" min-width="240">
          <template #default="{ row }">
            <span class="entity-cell">
              <entity-icon type="file" :size="20" />
              <b>{{ row.name }}</b>
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="content_type" :label="t('files.type')" width="150" />
        <el-table-column :label="t('files.size')" width="110">
          <template #default="{ row }">{{ sizeText(row.size) }}</template>
        </el-table-column>
        <el-table-column prop="created_by" :label="t('files.uploader')" width="110" />
        <el-table-column :label="t('files.time')" width="170">
          <template #default="{ row }">{{ fmt(row.created_at) }}</template>
        </el-table-column>
        <el-table-column class-name="actions-cell" :label="t('files.actions')" width="130">
          <template #default="{ row }">
            <el-button link @click="download(row)">{{ t("files.download") }}</el-button>
            <el-button v-if="canEdit" link type="danger"
                       @click="remove(row)">{{ t("files.delete") }}</el-button>
          </template>
        </el-table-column>
      </el-table>
      <table-pager :page="page" :page-size="pageSize" :total="total"
                   @update:page="changePage"
                   @update:page-size="changePageSize" />
    </section-card>
  </list-page>
</template>

<script setup>
import ListPage from "../components/ui/ListPage.vue";
import { onMounted, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { api, errMsg, getRole, getToken } from "../api";
import { locale, t } from "../i18n";
import EntityIcon from "../components/EntityIcon.vue";
import PageHeader from "../components/PageHeader.vue";
import FilterBar from "../components/ui/FilterBar.vue";
import SectionCard from "../components/ui/SectionCard.vue";
import TablePager from "../components/ui/TablePager.vue";
import { usePagedList } from "../composables/usePagedList";

const canEdit = ["editor", "approver", "admin"].includes(getRole());
const selected = ref([]);
const q = ref("");
const list = usePagedList({
  pageSize: 20,
  immediate: false,
  filters: () => ({ q: q.value.trim() }),
  fetcher: ({ page, page_size, q: needle }) =>
    api.get(`/files?page=${page}&page_size=${page_size}` +
            (needle ? `&q=${encodeURIComponent(needle)}` : "")),
  onError: (error) => ElMessage.error(errMsg(error)),
});
const {
  items: rows, total, page, pageSize, loading,
  load, setPage, setPageSize, schedule,
} = list;
const uploading = ref(false);
const fileInput = ref(null);

function fmt(v) {
  if (!v) return "-";
  const d = new Date(v);
  return Number.isNaN(d.getTime()) ? v : d.toLocaleString(locale.value === "en" ? "en-US" : "zh-CN");
}
function sizeText(n) {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 / 1024).toFixed(1)} MB`;
}

watch(q, () => schedule(true));

function changePage(next) {
  selected.value = [];
  setPage(next);
}

function changePageSize(next) {
  selected.value = [];
  setPageSize(next);
}

async function onFile(event) {
  const file = event.target.files?.[0];
  if (file) await upload({ file });
  event.target.value = "";
}

async function upload({ file }) {  uploading.value = true;
  try {
    const fd = new FormData();
    fd.append("file", file);
    const r = await fetch("/api/v1/files", {
      method: "POST",
      headers: { Authorization: "Bearer " + getToken() },
      body: fd,
    });
    if (!r.ok) {
      let msg = `HTTP ${r.status}`;
      try {
        const b = await r.json();
        msg = typeof b.detail === "string" ? b.detail : msg;
      } catch (e) {
        /* ignore */
      }
      throw new Error(msg);
    }
    ElMessage.success(t("files.uploaded"));
    await load();
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    uploading.value = false;
  }
}

async function download(row) {
  try {
    const r = await fetch(`/api/v1/files/${row.id}/download`, {
      headers: { Authorization: "Bearer " + getToken() },
    });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const blob = await r.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = row.name;
    a.click();
    URL.revokeObjectURL(a.href);
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function removeSelected() {
  if (!selected.value.length) return;
  try {
    await ElMessageBox.confirm(
      t("files.deleteSelectedConfirm").replace("{n}", selected.value.length),
      t("files.deleteTitle"));
  } catch (e) {
    return;
  }
  let failed = 0;
  for (const row of selected.value) {
    try {
      await api.del(`/files/${row.id}`);
    } catch (e) {
      failed += 1;
    }
  }
  selected.value = [];
  await load();
  if (failed) {
    ElMessage.error(t("files.deleteFailed").replace("{n}", failed));
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(
      `${t("files.deleteConfirmPrefix")}${row.name}${t("files.deleteConfirmSuffix")}`,
      t("files.deleteTitle"));
    await api.del(`/files/${row.id}`);
    ElMessage.success(t("files.deleted"));
    await load();
  } catch (e) {
    if (e !== "cancel") ElMessage.error(errMsg(e));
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
.title { font-size: var(--text-md); font-weight: 700; color: var(--odf-ink); }
.spacer { flex: 1; }
.upload-button {
  display: inline-flex;
  align-items: center;
  height: var(--control-h);
  padding: 0 12px;
  border-radius: var(--radius-sm);
  background: var(--odf-accent);
  color: #fff;
  font-size: var(--text-sm);
  cursor: pointer;
}
.upload-button:hover { background: var(--odf-accent-deep, var(--odf-accent)); }
</style>
