<template>
  <div class="hud" role="toolbar" :aria-label="t('studio.selection')">
    <span class="count">{{ count }}</span>
    <el-tooltip :content="t('studio.duplicate')" placement="top">
      <el-button size="small" text :icon="CopyDocument"
                 :aria-label="t('studio.duplicate')"
                 @click="$emit('duplicate')" />
    </el-tooltip>
    <el-tooltip :content="t('studio.copy')" placement="top">
      <el-button size="small" text :icon="DocumentCopy"
                 :aria-label="t('studio.copy')"
                 @click="$emit('copy')" />
    </el-tooltip>
    <el-tooltip v-if="canPaste" :content="t('studio.paste')" placement="top">
      <el-button size="small" text :icon="DocumentAdd"
                 :aria-label="t('studio.paste')"
                 @click="$emit('paste')" />
    </el-tooltip>
    <el-tooltip :content="t('studio.delete')" placement="top">
      <el-button size="small" text type="danger" :icon="Delete"
                 :aria-label="t('studio.delete')"
                 @click="$emit('delete')" />
    </el-tooltip>
  </div>
</template>

<script setup>
import { CopyDocument, Delete, DocumentAdd, DocumentCopy }
  from "@element-plus/icons-vue";
import { t } from "../../i18n";

defineProps({
  count: { type: Number, default: 0 },
  canPaste: Boolean,
});
defineEmits(["duplicate", "copy", "paste", "delete"]);
</script>

<style scoped>
.hud { display: inline-flex; align-items: center; gap: 2px;
       padding: 2px 6px; background: var(--odf-surface);
       border: 1px solid var(--odf-rule-soft); border-radius: 8px;
       box-shadow: var(--odf-shadow, 0 6px 20px rgba(15, 23, 42, .12)); }
.count { min-width: 20px; text-align: center; font-size: var(--text-xs);
         font-weight: 600; color: var(--odf-accent); }
</style>
