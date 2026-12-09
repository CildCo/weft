<template>
  <list-page name="tools" icon="tool"
             :title="t('menu.tools')" :intro="t('tools.intro')">
    <template #filters>
      <el-input v-model="q" :placeholder="t('tools.searchPlaceholder')"
                clearable style="width: 240px" />
    </template>
    <template #filters-actions>
      <el-button @click="load" :loading="loading">
        {{ t("tools.refresh") }}
      </el-button>
    </template>
    <el-table :data="filtered" size="small" v-loading="loading">
      <el-table-column prop="name" :label="t('tools.colTool')"
                       width="220" />
      <el-table-column :label="t('tools.colType')" width="90">
        <template #default="{ row }">
          <el-tag :type="row.write ? 'warning' : 'success'" size="small">
            {{ row.write ? t("tools.write") : t("tools.readOnly") }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="description" :label="t('tools.colDescription')"
                       min-width="260" />
      <el-table-column :label="t('tools.colParams')" min-width="320">
        <template #default="{ row }">
          <span class="mono">
            {{ row.parameters.map(p => p.name + ":" + p.type
               + (p.required ? "" : "?")).join(", ") }}
          </span>
        </template>
      </el-table-column>
    </el-table>
  </list-page>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { api, errMsg } from "../api";
import { t } from "../i18n";
import ListPage from "../components/ui/ListPage.vue";

const rows = ref([]);
const q = ref("");
const loading = ref(false);
const filtered = computed(() => rows.value.filter(
  (r) => !q.value || (r.name + r.description).toLowerCase()
    .includes(q.value.toLowerCase())));

async function load() {
  loading.value = true;
  try {
    rows.value = await api.get("/mcp/tools");
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    loading.value = false;
  }
}
onMounted(load);
</script>

<style scoped>
.spacer { flex: 1; }
.mono { font-family: ui-monospace, monospace; font-size: var(--text-xs); }
</style>
