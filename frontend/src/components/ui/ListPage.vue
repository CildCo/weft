<template>
  <page-shell archetype="list" :name="name">
    <template v-if="!bare && title">
      <page-header :icon="icon" :title="title" :intro="intro">
        <template #actions>
          <slot name="actions" />
        </template>
      </page-header>
      <filter-bar>
        <slot name="filters" />
        <template #actions>
          <slot name="filters-actions" />
        </template>
      </filter-bar>
      <section-card flush class="list-surface">
        <slot />
      </section-card>
    </template>
    <slot v-else />
  </page-shell>
</template>

<script setup>
import PageShell from "../shell/PageShell.vue";
import PageHeader from "../PageHeader.vue";
import FilterBar from "./FilterBar.vue";
import SectionCard from "./SectionCard.vue";

defineProps({
  name: { type: String, required: true },
  bare: { type: Boolean, default: false },
  icon: { type: String, default: "" },
  title: { type: String, default: "" },
  intro: { type: String, default: "" },
});
</script>

<style scoped>
.list-surface :deep(.el-table) { border-radius: 0; }
</style>
