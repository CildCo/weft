<template>
  <div class="binding-hint" @click.stop>
    <span class="prefix">{{ t("binding.preview") }}</span>
    <template v-for="token in evaluation.tokens" :key="token.path + token.raw">
      <span v-if="token.ok" class="chip ok" :title="token.raw">
        {{ token.display === "" ? "∅" : token.display }}
      </span>
      <span v-else class="chip missing" :title="token.raw">
        {{ token.path }}
      </span>
    </template>
    <span v-if="evaluation.missing.length" class="warn">
      {{ t("binding.missing") }}
    </span>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { t } from "../../i18n";
import { evaluateBinding } from "./bindings";

const props = defineProps({
  value: { type: String, default: "" },
  params: { type: Object, default: () => ({}) },
  components: { type: Object, default: () => ({}) },
});

const evaluation = computed(
  () => evaluateBinding(props.value, props.params, props.components));
</script>

<style scoped>
.binding-hint { display: flex; flex-wrap: wrap; align-items: center;
                gap: 4px; margin: -2px 0 6px 76px; font-size: var(--text-xs); }
.prefix { color: var(--odf-muted); }
.chip { padding: 0 6px; border-radius: var(--radius-sm); background: var(--odf-accent-soft);
        color: var(--odf-accent); max-width: 160px; overflow: hidden;
        text-overflow: ellipsis; white-space: nowrap; }
.chip.missing { background: var(--odf-accent-soft); color: var(--odf-red); }
.warn { color: var(--odf-red); }
</style>
