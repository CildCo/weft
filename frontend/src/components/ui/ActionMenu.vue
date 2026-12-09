<template>
  <el-dropdown class="action-menu" trigger="click" placement="bottom-end"
               @command="$emit('command', $event)">
    <el-button text class="action-menu-trigger" :aria-label="label">
      <el-icon><MoreFilled /></el-icon>
    </el-button>
    <template #dropdown>
      <el-dropdown-menu>
        <template v-for="(item, index) in items" :key="item.key || index">
          <el-dropdown-item v-if="item.divider" divided :disabled="true">
            <span class="divider" />
          </el-dropdown-item>
          <el-dropdown-item :command="item.key"
                            :disabled="item.disabled"
                            :class="{ danger: item.danger }">
            {{ item.label }}
          </el-dropdown-item>
        </template>
      </el-dropdown-menu>
    </template>
  </el-dropdown>
</template>

<script setup>
import { MoreFilled } from "@element-plus/icons-vue";
import { t } from "../../i18n";

defineProps({
  items: { type: Array, default: () => [] },
  label: { type: String, default: () => t("common.more") },
});
defineEmits(["command"]);
</script>

<style scoped>
.action-menu {
  display: inline-flex;
  align-items: center;
  height: 24px;
  vertical-align: middle;
  margin-left: var(--space-1);
}
.action-menu-trigger {
  min-height: 24px;
  padding: 0 var(--space-1);
  border: 0;
  color: var(--odf-muted);
}
.action-menu-trigger:hover {
  color: var(--odf-accent);
  background: var(--odf-accent-soft);
}
:deep(.el-dropdown-menu__item.danger) { color: var(--odf-red); }
.divider { display: block; width: 100%; }
</style>
