<template>
  <list-page name="apis" icon="api"
             :title="t('menu.apis')" :intro="t('api.intro')">
    <template #actions>
      <el-button v-if="canEdit" size="small" type="primary"
                 @click="create">{{ t("api.new") }}</el-button>
    </template>
    <template #filters>
      <el-input v-model="q" :placeholder="t('api.search')" clearable
                style="width: 260px" @keyup.enter="search"
                @clear="search" />
    </template>
    <template #filters-actions>
      <el-button size="small" @click="openGraphql">
        {{ t("api.graphql") }}
      </el-button>
      <el-button size="small" @click="load" :loading="loading">
        {{ t("api.refresh") }}
      </el-button>
    </template>
    <el-table :data="rows" size="small" v-loading="loading">
        <el-table-column :label="t('api.name')" min-width="210">
          <template #default="{ row }">
            <span class="entity-cell">
              <entity-icon type="api" :size="20" />
              <b>{{ row.name }}</b>
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="key" :label="t('api.key')" min-width="240">
          <template #default="{ row }">
            <span class="mono">{{ row.key }}</span>
            <el-button link @click="copy(row.key)">{{ t("api.copy") }}</el-button>
          </template>
        </el-table-column>
        <el-table-column :label="t('api.status')" width="120">
          <template #default="{ row }">
            <status-dot :status="row.enabled"
                        :label="row.enabled
                          ? t('api.published') : t('api.draft')" />
          </template>
        </el-table-column>
        <el-table-column class-name="actions-cell" :label="t('api.actions')" width="180">
          <template #default="{ row }">
            <el-button link @click="$router.push(`/apis/${row.id}`)">
              {{ t("api.edit") }}
            </el-button>
            <el-button v-if="canEdit" link type="danger" @click="remove(row)">
              {{ t("api.delete") }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <table-pager :page="page" :page-size="pageSize" :total="total"
                   @update:page="changePage"
                   @update:page-size="changePageSize" />
      <empty-state v-if="!loading && !rows.length"
                   :title="t('api.empty')" :description="t('api.intro')"
                   :action-text="canEdit ? t('api.new') : ''" @action="create" />
    <el-dialog v-model="graphqlOpen" :title="t('api.graphql')" width="760px">
      <el-descriptions :column="1" border size="small">
        <el-descriptions-item :label="t('api.graphqlEndpoint')">
          <span class="mono">{{ graphql.endpoint }}</span>
          <el-button link @click="copy(graphql.endpoint)">
            {{ t("api.copy") }}
          </el-button>
        </el-descriptions-item>
      </el-descriptions>
      <h4>{{ t("api.graphqlExample") }}</h4>
      <el-input :model-value="graphql.example" type="textarea" :rows="5"
                readonly />
      <h4>{{ t("api.graphqlSchema") }}</h4>
      <el-input :model-value="graphql.sdl" type="textarea" :rows="10"
                readonly />
      <template #footer>
        <el-button @click="copy(graphql.example)">
          {{ t("api.copyExample") }}
        </el-button>
        <el-button type="primary" @click="graphqlOpen = false">
          {{ t("api.close") }}
        </el-button>
      </template>
    </el-dialog>
  </list-page>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { api, canWrite, errMsg } from "../api";
import { t } from "../i18n";
import EmptyState from "../components/EmptyState.vue";
import EntityIcon from "../components/EntityIcon.vue";
import ListPage from "../components/ui/ListPage.vue";
import TablePager from "../components/ui/TablePager.vue";
import StatusDot from "../components/StatusDot.vue";

const route = useRoute();
const router = useRouter();
const rows = ref([]);
const total = ref(0);
const page = ref(1);
const pageSize = ref(50);
const canEdit = canWrite();
const q = ref("");
const loading = ref(false);
const graphqlOpen = ref(false);
const graphql = ref({ endpoint: "", example: "", sdl: "" });

async function remove(row) {
  try {
    await ElMessageBox.confirm(
      t("api.deleteConfirm").replace("{name}", row.name),
      t("api.deleteTitle"), { type: "warning" });
  } catch (e) {
    return;
  }
  try {
    await api.del(`/apis/${row.id}`);
    ElMessage.success(t("api.deleted"));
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
    const result = await api.get(`/apis?${params.toString()}`);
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
    const { value } = await ElMessageBox.prompt(t("api.namePrompt"), t("api.new"), {
      inputPattern: /\S+/, inputErrorMessage: t("api.nameRequired"),
    });
    const r = await api.post("/apis", { name: value });
    router.push(`/apis/${r.id}`);
  } catch (e) {
    if (e !== "cancel") ElMessage.error(errMsg(e));
  }
}

async function openGraphql() {
  try {
    graphql.value = await api.get("/apis/graphql/schema");
    graphqlOpen.value = true;
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
    ElMessage.success(t("api.copied"));
  } catch (e) {
    ElMessage.error(t("api.copyFailed"));
  }
}

onMounted(async () => {
  await load();
  if (route.query.new && canEdit) create();
});
</script>

<style scoped>
.entity-cell {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.spacer { flex: 1; }
.mono { font-family: ui-monospace, monospace; font-size: var(--text-xs); }
.pager { margin-top: 12px; justify-content: flex-end; }
</style>
