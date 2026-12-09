<template>
  <el-drawer :model-value="modelValue" :title="t('diff.title')"
             size="620px"
             @update:model-value="$emit('update:modelValue', $event)"
             @open="load">
    <div class="diff-head">
      <span>{{ t("diff.subtitle").replace("{version}", `v${version}`) }}</span>
      <el-tag v-if="count" size="small" type="warning">
        {{ t("diff.changes").replace("{n}", count) }}
      </el-tag>
    </div>
    <el-alert v-if="truncated" type="info" :closable="false"
              :title="t('diff.truncated')" style="margin-bottom: 10px" />
    <diff-view :changes="changes" :empty-text="t('diff.empty')" />
  </el-drawer>
</template>

<script setup>
import { ref } from "vue";
import { ElMessage } from "element-plus";
import { api, errMsg } from "../api";
import { t } from "../i18n";
import DiffView from "../components/DiffView.vue";
import { diffObjects } from "../utils/diff";

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  assetId: { type: Number, default: 0 },
  version: { type: Number, default: 0 },
  current: { type: Object, default: () => ({}) },
});
defineEmits(["update:modelValue"]);

const changes = ref([]);
const count = ref(0);
const truncated = ref(false);

async function load() {
  changes.value = [];
  count.value = 0;
  truncated.value = false;
  if (!props.assetId || !props.version) return;
  try {
    const version = await api.get(
      `/assets/${props.assetId}/versions/${props.version}`);
    const result = diffObjects(version.content || {}, props.current || {});
    changes.value = result.changes.map((item) => ({
      key: item.key,
      published: item.before,
      draft: item.after,
    }));
    count.value = changes.value.length;
    truncated.value = result.truncated;
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}
</script>

<style scoped>
.diff-head { display: flex; align-items: center; gap: 8px;
             margin-bottom: 10px; font-size: var(--text-sm);
             color: var(--odf-muted); }
</style>
