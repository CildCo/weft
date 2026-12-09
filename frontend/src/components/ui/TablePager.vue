<template>
  <div v-if="total > 0" class="table-pager">
    <el-pagination v-model:current-page="current"
                   v-model:page-size="size"
                   :total="total"
                   :page-sizes="pageSizes"
                   layout="total, sizes, prev, pager, next"
                   background small />
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  page: { type: Number, default: 1 },
  pageSize: { type: Number, default: 20 },
  total: { type: Number, default: 0 },
  pageSizes: { type: Array, default: () => [10, 20, 50, 100] },
});
const emit = defineEmits(["update:page", "update:pageSize"]);

const current = computed({
  get: () => props.page,
  set: (value) => emit("update:page", value),
});
const size = computed({
  get: () => props.pageSize,
  set: (value) => emit("update:pageSize", value),
});
</script>

<style scoped>
.table-pager {
  display: flex;
  justify-content: flex-end;
  padding: var(--space-3) var(--space-4);
}
</style>
