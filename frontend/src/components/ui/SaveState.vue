<template>
  <span v-if="saving || dirty || saved" class="save-state"
        :class="{ saving, dirty, saved }" role="status" aria-live="polite">
    <span class="dot" aria-hidden="true" />
    {{ label }}
  </span>
</template>

<script setup>
import { computed } from "vue";
import { t } from "../../i18n";

const props = defineProps({
  dirty: Boolean,
  saving: Boolean,
  saved: Boolean,
});

const label = computed(() => props.saving
  ? t("save.saving")
  : props.dirty ? t("save.unsaved") : t("save.saved"));
</script>

<style scoped>
.save-state {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: var(--text-xs);
  color: var(--odf-muted);
  white-space: nowrap;
}
.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
  opacity: 0.7;
}
.dirty { color: var(--odf-amber); }
.saved { color: var(--odf-green); }
</style>
