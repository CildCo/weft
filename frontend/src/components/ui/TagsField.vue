<template>
  <el-select :model-value="values" multiple filterable allow-create
             default-first-option clearable style="width: 100%"
             :size="size" :placeholder="placeholder"
             @update:model-value="update">
    <el-option v-for="item in options" :key="item" :value="item"
               :label="item" />
  </el-select>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  modelValue: { type: String, default: "" },
  options: { type: Array, default: () => [] },
  placeholder: { type: String, default: "" },
  size: { type: String, default: "default" },
});
const emit = defineEmits(["update:modelValue"]);

const values = computed(() => (props.modelValue || "")
  .split(",").map((item) => item.trim()).filter(Boolean));

function update(items) {
  emit("update:modelValue", items.join(","));
}
</script>
