<template>
  <list-page bare name="webhooks">
    <page-header icon="webhook" :title="t('menu.webhooks')"
                 :intro="t('hooks.intro')">
      <template #actions>
        <el-button v-if="canEdit" type="primary" size="small"
                   @click="openCreate">{{ t("hooks.create") }}</el-button>
      </template>
    </page-header>
    <filter-bar>
      <el-tag size="small" type="info">HMAC Webhook</el-tag>
      <el-input v-model="q" :placeholder="t('hooks.search')" clearable
                style="width: 220px" />
      <template #actions>
        <el-button size="small" @click="load" :loading="loading">
          {{ t("hooks.refresh") }}
        </el-button>
      </template>
    </filter-bar>

    <section-card flush>
      <el-table :data="rows" size="small" :empty-text="t('hooks.empty')">
        <el-table-column prop="name" :label="t('hooks.colName')"
                         min-width="140" />
        <el-table-column prop="url" :label="t('hooks.colUrl')" min-width="240"
                         show-overflow-tooltip />
        <el-table-column :label="t('hooks.colEvents')" min-width="180">
          <template #default="{ row }">
            <span v-if="!row.events?.length" class="hint">
              {{ t("hooks.allEvents") }}
            </span>
            <el-tag v-for="e in row.events" :key="e" size="small"
                    style="margin-right: 4px">{{ e }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column :label="t('hooks.colStatus')" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="row.enabled ? 'success' : 'info'">
              {{ row.enabled ? t("hooks.enabled") : t("hooks.disabled") }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column :label="t('hooks.colLastDelivery')" width="110">
          <template #default="{ row }">
            <el-tag v-if="row.last_status" size="small"
                    :type="row.last_status === 'success' ? 'success'
                      : 'danger'">
              {{ row.last_status }}
            </el-tag>
            <span v-else class="hint">-</span>
          </template>
        </el-table-column>
        <el-table-column class-name="actions-cell" :label="t('hooks.colActions')" width="150">
          <template #default="{ row }">
            <el-button link @click="showDeliveries(row)">
              {{ t("hooks.records") }}
            </el-button>
            <action-menu :items="rowActions" @command="onRowCommand(row, $event)" />
          </template>
        </el-table-column>
      </el-table>
      <table-pager :page="page" :page-size="pageSize" :total="total"
                   @update:page="setPage"
                   @update:page-size="setPageSize" />
    </section-card>

    <el-dialog v-model="dialog"
               :title="form.id ? t('hooks.editTitle') : t('hooks.createTitle')"
               width="560px">
      <el-form label-width="96px">
        <el-form-item :label="t('hooks.name')" required>
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item :label="t('hooks.url')" required>
          <el-input v-model="form.url"
                    placeholder="https://example.com/hooks/odf" />
        </el-form-item>
        <el-form-item :label="t('hooks.events')">
          <el-select v-model="form.events" multiple clearable
                     :placeholder="t('hooks.eventsPlaceholder')"
                     style="width: 100%">
            <el-option v-for="e in eventOptions" :key="e" :value="e"
                       :label="e" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('hooks.enable')">
          <el-switch v-model="form.enabled" />
        </el-form-item>
        <el-form-item v-if="!form.id" :label="t('hooks.signingSecret')">
          <el-input v-model="form.secret"
                    :placeholder="t('hooks.secretPlaceholder')" />
        </el-form-item>
        <el-form-item v-else :label="t('hooks.secret')">
          <el-checkbox v-model="form.rotate_secret">
            {{ t("hooks.rotateSecret") }}
          </el-checkbox>
        </el-form-item>
      </el-form>
      <el-alert v-if="createdSecret" type="success" :closable="false"
                :title="t('hooks.secretAlert')">
        <div class="mono">{{ createdSecret }}</div>
      </el-alert>
      <template #footer>
        <el-button @click="dialog = false">{{ t("hooks.cancel") }}</el-button>
        <el-button type="primary" :loading="saving" @click="save">
          {{ t("hooks.save") }}
        </el-button>
      </template>
    </el-dialog>

    <el-drawer v-model="drawer" :title="t('hooks.drawerTitle')" size="620px"
               @open="loadDeliveries">
      <el-table :data="deliveries" size="small"
                :empty-text="t('hooks.emptyDeliveries')">
        <el-table-column prop="event" :label="t('hooks.colEvent')"
                         width="150" />
        <el-table-column :label="t('hooks.colStatus')" width="90">
          <template #default="{ row }">
            <el-tag size="small" :type="row.status === 'success'
              ? 'success' : (row.status === 'failed' ? 'danger' : 'warning')">
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="attempts" :label="t('hooks.colAttempts')"
                         width="70" />
        <el-table-column prop="response_status" label="HTTP" width="70" />
        <el-table-column prop="error" :label="t('hooks.colError')"
                         min-width="160" show-overflow-tooltip />
        <el-table-column :label="t('hooks.colTime')" width="160">
          <template #default="{ row }">{{ fmt(row.created_at) }}</template>
        </el-table-column>
      </el-table>
      <table-pager :page="deliveryPage" :page-size="deliveryPageSize"
                   :total="deliveryTotal" :page-sizes="[10, 20, 50]"
                   @update:page="setDeliveryPage"
                   @update:page-size="setDeliveryPageSize" />
    </el-drawer>
  </list-page>
</template>

<script setup>
import ListPage from "../components/ui/ListPage.vue";
import { computed, onMounted, reactive, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { api, errMsg, getRole } from "../api";
import { fmtDate, t } from "../i18n";
import PageHeader from "../components/PageHeader.vue";
import FilterBar from "../components/ui/FilterBar.vue";
import SectionCard from "../components/ui/SectionCard.vue";
import ActionMenu from "../components/ui/ActionMenu.vue";
import TablePager from "../components/ui/TablePager.vue";
import { usePagedList } from "../composables/usePagedList";

function tr(key, vars = {}) {
  return Object.entries(vars).reduce(
    (s, [k, v]) => s.split(`{${k}}`).join(v ?? ""), t(key));
}

const canEdit = ["editor", "approver", "admin"].includes(getRole());
const rowActions = computed(() => {
  const items = [];
  if (canEdit) {
    items.push({ key: "test", label: t("hooks.test") },
               { key: "edit", label: t("hooks.edit") });
  }
  if (canEdit) {
    items.push({ divider: true },
               { key: "delete", label: t("hooks.delete"), danger: true });
  }
  return items;
});

function onRowCommand(row, command) {
  if (command === "test") test(row);
  else if (command === "edit") openEdit(row);
  else if (command === "delete") remove(row);
}
const q = ref("");
const list = usePagedList({
  pageSize: 20,
  immediate: false,
  filters: () => ({ q: q.value.trim() }),
  fetcher: ({ page, page_size, q: needle }) =>
    api.get(`/webhooks?page=${page}&page_size=${page_size}` +
            (needle ? `&q=${encodeURIComponent(needle)}` : "")),
  onError: (error) => ElMessage.error(errMsg(error)),
});
const {
  items: rows, total, page, pageSize, loading,
  load, setPage, setPageSize, schedule,
} = list;
watch(q, () => schedule(true));
const eventOptions = ref([]);
const saving = ref(false);
const dialog = ref(false);
const drawer = ref(false);
const current = ref(null);
const deliveryList = usePagedList({
  pageSize: 10,
  immediate: false,
  fetcher: ({ page, page_size }) => api.get(
    `/webhooks/${current.value?.id}/deliveries?page=${page}` +
    `&page_size=${page_size}`),
  onError: (error) => ElMessage.error(errMsg(error)),
});
const {
  items: deliveries, total: deliveryTotal, page: deliveryPage,
  pageSize: deliveryPageSize, load: loadDeliveryPage,
  setPage: setDeliveryPage, setPageSize: setDeliveryPageSize,
} = deliveryList;
const createdSecret = ref("");
const form = reactive({ id: null, name: "", url: "", events: [],
                        enabled: true, secret: "", rotate_secret: false });

function fmt(v) {
  if (!v) return "-";
  return fmtDate(v);
}

async function loadEvents() {
  try {
    eventOptions.value = await api.get("/webhooks/events");
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

function reset() {
  Object.assign(form, { id: null, name: "", url: "", events: [],
                        enabled: true, secret: "", rotate_secret: false });
  createdSecret.value = "";
}

function openCreate() {
  reset();
  dialog.value = true;
}

function openEdit(row) {
  reset();
  Object.assign(form, { id: row.id, name: row.name, url: row.url,
                        events: [...(row.events || [])],
                        enabled: row.enabled });
  dialog.value = true;
}

async function save() {
  if (!form.name.trim() || !form.url.trim()) {
    ElMessage.error(t("hooks.nameUrlRequired"));
    return;
  }
  saving.value = true;
  try {
    let r;
    if (form.id) {
      r = await api.put(`/webhooks/${form.id}`, {
        name: form.name, url: form.url, events: form.events,
        enabled: form.enabled, rotate_secret: form.rotate_secret,
      });
    } else {
      r = await api.post("/webhooks", {
        name: form.name, url: form.url, events: form.events,
        enabled: form.enabled, secret: form.secret || null,
      });
    }
    if (r?.secret) {
      createdSecret.value = r.secret;
      form.id = r.id;
      form.rotate_secret = false;
    } else {
      dialog.value = false;
    }
    ElMessage.success(t("hooks.saved"));
    await load();
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    saving.value = false;
  }
}

async function test(row) {
  try {
    await api.post(`/webhooks/${row.id}/test`);
    ElMessage.success(t("hooks.testQueued"));
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(
      tr("hooks.deleteConfirm", { name: row.name }), t("hooks.deleteTitle"));
    await api.del(`/webhooks/${row.id}`);
    ElMessage.success(t("hooks.deleted"));
    await load();
  } catch (e) {
    if (e !== "cancel") ElMessage.error(errMsg(e));
  }
}

async function showDeliveries(row) {
  current.value = row;
  drawer.value = true;
}

function loadDeliveries() {
  if (!current.value) return;
  return loadDeliveryPage(true);
}

onMounted(() => { load(); loadEvents(); });
</script>

<style scoped>
.title { font-size: var(--text-md); font-weight: 700; color: var(--odf-ink); }
.spacer { flex: 1; }
.mono { font-family: ui-monospace, monospace; font-size: var(--text-xs);
        word-break: break-all; }
</style>
