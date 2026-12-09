<template>
  <list-page bare name="dashboards">
    <page-header icon="dashboard" :title="t('menu.dashboards')">
      <template #actions>
        <el-button v-if="canEdit" size="small" @click="templateOpen = true">
          {{ t("tpl.button") }}
        </el-button>
        <el-button v-if="canEdit" size="small" type="primary"
                   @click="create">{{ t("dash.new") }}</el-button>
      </template>
    </page-header>
    <filter-bar>
      <el-input v-model="q" :placeholder="t('dash.search')" clearable
                style="width: 260px" @keyup.enter="search"
                @clear="search" />
      <template #actions>
        <el-button size="small" @click="load" :loading="loading">
          {{ t("dash.refresh") }}
        </el-button>
      </template>
    </filter-bar>
    <section-card flush>
      <el-table :data="rows" size="small" v-loading="loading">
        <el-table-column prop="name" :label="t('dash.name')" min-width="180" />
        <el-table-column prop="key" :label="t('dash.key')" min-width="240">
          <template #default="{ row }">
            <span class="mono">{{ row.key }}</span>
          </template>
        </el-table-column>
        <el-table-column :label="t('dash.status')" width="110">
          <template #default="{ row }">
            <el-tag :type="row.published ? 'success' : 'info'" size="small">
              {{ row.published ? t("dash.published") : t("dash.draft") }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column class-name="actions-cell" :label="t('dash.actions')" width="230">
          <template #default="{ row }">
            <el-button link @click="$router.push(`/dashboards/${row.id}`)">
              {{ t("dash.edit") }}
            </el-button>
            <el-button v-if="canEdit" link type="danger" @click="remove(row)">
              {{ t("dash.delete") }}
            </el-button>
            <el-button link :disabled="!row.published"
                       @click="$router.push(`/dashboards/${row.id}/run`)">
              {{ t("dash.run") }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <table-pager :page="page" :page-size="pageSize" :total="total"
                   @update:page="changePage"
                   @update:page-size="changePageSize" />
      <el-empty v-if="!loading && !rows.length" :description="t('dash.empty')" />
    </section-card>
    <template-dialog v-model="templateOpen" mode="dashboard"
                     @created="openTemplate" />
  </list-page>
</template>

<script setup>
import ListPage from "../components/ui/ListPage.vue";
import TablePager from "../components/ui/TablePager.vue";
import { onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { api, canWrite, errMsg } from "../api";
import { t } from "../i18n";
import TemplateDialog from "../components/TemplateDialog.vue";
import PageHeader from "../components/PageHeader.vue";
import FilterBar from "../components/ui/FilterBar.vue";
import SectionCard from "../components/ui/SectionCard.vue";

const router = useRouter();
const route = useRoute();
const rows = ref([]);
const total = ref(0);
const page = ref(1);
const pageSize = ref(50);
const canEdit = canWrite();
const q = ref("");
const loading = ref(false);
const templateOpen = ref(false);

function openTemplate(result) {
  if (result?.id) router.push(`/dashboards/${result.id}`);
  else load();
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(
      t("dash.deleteConfirm").replace("{name}", row.name),
      t("dash.deleteTitle"), { type: "warning" });
  } catch (e) {
    return;
  }
  try {
    await api.del(`/dashboards/${row.id}`);
    ElMessage.success(t("dash.deleted"));
    await load();
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function load() {
  loading.value = true;
  try {
    const params = new URLSearchParams({
      page: String(page.value), page_size: String(pageSize.value),
    });
    if (q.value.trim()) params.set("q", q.value.trim());
    const result = await api.get(`/dashboards?${params.toString()}`);
    rows.value = result.items || [];
    total.value = result.total || 0;
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    loading.value = false;
  }
}

function search() {
  page.value = 1;
  load();
}

function changePage(next) {
  page.value = next;
  load();
}

function changePageSize(next) {
  pageSize.value = next;
  page.value = 1;
  load();
}

async function create() {
  try {
    const { value } = await ElMessageBox.prompt(t("dash.namePrompt"), t("dash.new"), {
      inputPattern: /\S+/, inputErrorMessage: t("dash.nameRequired"),
    });
    const r = await api.post("/dashboards", { name: value });
    router.push(`/dashboards/${r.id}`);
  } catch (e) {
    if (e !== "cancel") ElMessage.error(errMsg(e));
  }
}

onMounted(load);
onMounted(() => { if (route.query.new && canEdit) create(); });
</script>

<style scoped>
.spacer { flex: 1; }
.mono { font-family: ui-monospace, monospace; font-size: var(--text-xs); }
.pager { margin-top: 12px; justify-content: flex-end; }
</style>
