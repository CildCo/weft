<template>
  <slot v-if="!failed" />
  <div v-else class="fallback">
    <el-alert :title="t('boundary.title')" type="error" :closable="false"
              show-icon>
      <div class="detail">{{ message }}</div>
    </el-alert>
    <el-button size="small" text class="retry" @click="retry">
      {{ t("boundary.retry") }}
    </el-button>
  </div>
</template>

<script setup>
import { onErrorCaptured, ref } from "vue";
import { t } from "../../i18n";

const failed = ref(false);
const message = ref("");

onErrorCaptured((error) => {
  failed.value = true;
  message.value = error?.message || String(error);
  return false;
});

function retry() {
  failed.value = false;
  message.value = "";
}
</script>

<style scoped>
.fallback { padding: 8px; }
.detail { font-size: var(--text-xs); color: var(--odf-muted);
          margin-top: 4px; word-break: break-word; }
.retry { margin-top: 4px; }
</style>
