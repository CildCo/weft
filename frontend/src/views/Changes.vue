<template>
  <list-page bare name="changes">
    <page-header icon="change" :title="t('menu.changes')"
                 :intro="t('changes.intro')" />
    <filter-bar>
      <el-select v-model="status" clearable
                 :aria-label="t('changes.allStatus')"
                 :placeholder="t('changes.allStatus')" style="width: 150px"
                 @change="load">
        <el-option value="proposed" :label="t('changes.statusProposed')" />
        <el-option value="applied" :label="t('changes.statusApplied')" />
        <el-option value="withdrawn" :label="t('changes.statusWithdrawn')" />
      </el-select>
      <template #actions>
        <el-button size="small" @click="load" :loading="loading">
          {{ t("changes.refresh") }}
        </el-button>
      </template>
    </filter-bar>

    <section-card flush>
      <el-table :data="rows" size="small" v-loading="loading">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="action" :label="t('changes.colAction')"
                         width="170">
          <template #default="{ row }">{{ actionLabel(row.action) }}</template>
        </el-table-column>
        <el-table-column :label="t('changes.colTarget')" width="200">
          <template #default="{ row }">
            <span v-if="row.target_name">{{ row.target_name }}</span>
            <span v-else>{{ row.target }}</span>
            <span class="muted"> #{{ row.target }}</span>
          </template>
        </el-table-column>
        <el-table-column :label="t('changes.colActor')" width="130">
          <template #default="{ row }">
            {{ row.actor_name || row.actor }}
          </template>
        </el-table-column>
        <el-table-column prop="status" :label="t('changes.colStatus')"
                         width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">
              {{ statusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column :label="t('changes.colTime')" width="200">
          <template #default="{ row }">{{ fmtDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column class-name="actions-cell" :label="t('changes.colActions')" width="180"
                         fixed="right">
          <template #default="{ row }">
            <el-button link :disabled="row.status !== 'proposed'"
                       @click="approveAndApply(row)">
              {{ t("changes.approveAndApply") }}
            </el-button>
            <action-menu :items="rowActions" @command="onRowCommand(row, $event)" />
          </template>
        </el-table-column>
      </el-table>
      <table-pager :page="page" :page-size="pageSize" :total="total"
                   @update:page="setPage"
                   @update:page-size="setPageSize" />
      <empty-state v-if="!loading && !rows.length"
                   :title="t('changes.empty')"
                   :description="t('changes.emptyHint')"
                   :action-text="t('changes.emptyAction')"
                   @action="$router.push('/catalog')" />
    </section-card>

  </list-page>
</template>

<script setup>
import ListPage from "../components/ui/ListPage.vue";
import { computed, onMounted, reactive, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { api, errMsg } from "../api";
import { fmtDate, t } from "../i18n";
import PageHeader from "../components/PageHeader.vue";
import FilterBar from "../components/ui/FilterBar.vue";
import SectionCard from "../components/ui/SectionCard.vue";
import ActionMenu from "../components/ui/ActionMenu.vue";
import EmptyState from "../components/EmptyState.vue";
import TablePager from "../components/ui/TablePager.vue";
import { usePagedList } from "../composables/usePagedList";

const status = ref("");
const list = usePagedList({
  pageSize: 20,
  immediate: false,
  filters: () => ({ status: status.value }),
  fetcher: ({ page, page_size, status: state }) =>
    api.get(`/changes?page=${page}&page_size=${page_size}` +
            (state ? `&status=${encodeURIComponent(state)}` : "")),
  onError: (error) => ElMessage.error(errMsg(error)),
});
const {
  items: rows, total, page, pageSize, loading,
  load: loadPage, setPage, setPageSize,
} = list;
const rowActions = computed(() => [
  { key: "approve", label: t("changes.approve") },
  { key: "apply", label: t("changes.apply") },
  { divider: true },
  { key: "withdraw", label: t("changes.withdraw"), danger: true },
]);

function onRowCommand(row, command) {
  if (row.status !== "proposed") return;
  if (command === "approve") approve(row);
  else if (command === "apply") apply(row);
  else if (command === "withdraw") withdraw(row);
}
const tokens = reactive({});

function actionLabel(a) {
  return {
    publish_metric: t("changes.actionPublishMetric"),
    rollback_metric: t("changes.actionRollbackMetric"),
    publish_dataset: t("changes.actionPublishDataset"),
    rollback_dataset: t("changes.actionRollbackDataset"),
    publish_pipeline: t("changes.actionPublishPipeline"),
    pause_pipeline: t("changes.actionPausePipeline"),
    resume_pipeline: t("changes.actionResumePipeline"),
    publish_api: t("changes.actionPublishApi"),
    rollback_api: t("changes.actionRollbackApi"),
    enable_api: t("changes.actionEnableApi"),
    revoke_api: t("changes.actionRevokeApi"),
    publish_dashboard: t("changes.actionPublishDashboard"),
    publish_app: t("changes.actionPublishApp"),
  }[a] || a;
}

function load() {
  return loadPage(true);
}

function statusType(s) {
  return s === "applied" ? "success" : s === "withdrawn" ? "info" : "warning";
}

function statusLabel(s) {
  return {
    applied: t("changes.statusApplied"),
    proposed: t("changes.statusProposed"),
    withdrawn: t("changes.statusWithdrawn"),
  }[s] || s;
}

async function withdraw(row) {
  try {
    await ElMessageBox.confirm(
      t("changes.withdrawConfirm").replace("{action}", actionLabel(row.action)),
      t("changes.withdrawTitle"), { type: "warning" });
    await api.post(`/changes/${row.id}/withdraw`);
    await loadPage();
    ElMessage.success(t("changes.withdrawnMsg"));
  } catch (e) {
    if (e !== "cancel") ElMessage.error(errMsg(e));
  }
}

async function approve(row) {
  try {
    const a = await api.post(`/changes/${row.id}/approve`, {});
    tokens[row.id] = a.approval_token;
    ElMessage.success(t("changes.approvedCanApply"));
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function apply(row) {
  const token = tokens[row.id];
  if (!token) {
    ElMessage.warning(t("changes.approveFirst"));
    return;
  }
  try {
    await api.post(`/changes/${row.id}/apply?approval_token=${encodeURIComponent(token)}`, {});
    delete tokens[row.id];
    await loadPage();
    ElMessage.success(t("changes.appliedMsg"));
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function approveAndApply(row) {
  try {
    const a = await api.post(`/changes/${row.id}/approve`, {});
    await api.post(`/changes/${row.id}/apply?approval_token=${encodeURIComponent(a.approval_token)}`, {});
    await loadPage();
    ElMessage.success(t("changes.approvedAndApplied"));
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

onMounted(load);
</script>

<style scoped>
.card {
  border-radius: var(--radius-lg);
  border: 1px solid var(--odf-rule-soft);
}
</style>
