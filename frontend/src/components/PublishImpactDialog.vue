<template>
  <el-dialog :model-value="modelValue" :title="t('impact.title')"
             width="560px"
             @update:model-value="$emit('update:modelValue', $event)"
             @open="load">
    <p class="intro">{{ t("impact.intro") }}</p>
    <el-alert v-if="loading" type="info" :closable="false"
              :title="t('impact.loading')" />
    <template v-else>
      <el-alert v-if="!assets.length" type="success" :closable="false"
                :title="t('impact.empty')" />
      <template v-else>
        <div class="summary">
          {{ t("impact.summary").replace("{n}", assets.length) }}
        </div>
        <el-table :data="assets" size="small" max-height="300">
          <el-table-column prop="name" :label="t('impact.name')"
                           min-width="180" show-overflow-tooltip />
          <el-table-column prop="type" :label="t('impact.type')" width="110" />
          <el-table-column :label="t('impact.status')" width="100">
            <template #default="{ row }">
              <el-tag size="small" :type="row.published ? 'success' : 'info'">
                {{ row.published ? t("impact.published") : t("impact.draft") }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column :label="t('impact.contract')" width="110">
            <template #default="{ row }">
              <el-tag v-if="row.has_contract" size="small" type="warning">
                {{ t("impact.hasContract") }}
              </el-tag>
              <span v-else class="muted">-</span>
            </template>
          </el-table-column>
        </el-table>
        <div v-if="contracts.length" class="contracts">
          {{ t("impact.contractHint").replace("{n}", contracts.length) }}
        </div>
      </template>
    </template>
    <template #footer>
      <el-button @click="$emit('update:modelValue', false)">
        {{ t("common.cancel") }}
      </el-button>
      <el-button type="primary" :disabled="loading" @click="confirm">
        {{ t("impact.confirm") }}
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref } from "vue";
import { ElMessage } from "element-plus";
import { api, errMsg } from "../api";
import { t } from "../i18n";

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  assetId: { type: Number, default: 0 },
});
const emit = defineEmits(["update:modelValue", "confirm"]);

const assets = ref([]);
const contracts = ref([]);
const loading = ref(false);

async function load() {
  assets.value = [];
  contracts.value = [];
  if (!props.assetId) return;
  loading.value = true;
  try {
    const result = await api.get(`/assets/${props.assetId}/impact`);
    assets.value = result.assets || [];
    contracts.value = result.contracts || [];
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    loading.value = false;
  }
}

function confirm() {
  emit("update:modelValue", false);
  emit("confirm");
}
</script>

<style scoped>
.intro { margin: 0 0 12px; color: var(--odf-muted);
         font-size: var(--text-sm); }
.summary { margin-bottom: 8px; font-size: var(--text-sm); }
.contracts { margin-top: 10px; font-size: var(--text-xs);
             color: var(--odf-amber); }
.muted { color: var(--odf-muted); }
</style>
