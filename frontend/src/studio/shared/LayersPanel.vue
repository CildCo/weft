<template>
  <div class="layers">
    <div class="layers-head">
      <span>{{ t("studio.layers") }}</span>
      <span class="hint">{{ items.length }}</span>
    </div>
    <ul class="list">
      <li v-for="(item, index) in ordered" :key="item.id"
          :class="{ active: selectedIds.includes(item.id) }"
          draggable="true"
          @dragstart="startDrag(index, $event)"
          @dragover.prevent
          @drop="drop(index, $event)"
          @click="$emit('select', item.id, $event)">
        <span class="grip" aria-hidden="true">⋮⋮</span>
        <span class="label">{{ item.title || item.type }}</span>
        <span class="type">{{ item.type }}</span>
        <span class="ops">
          <el-button size="small" text :icon="Top"
                     :aria-label="t('studio.moveUp')"
                     @click.stop="$emit('reorder', item.id, -1)" />
          <el-button size="small" text :icon="Bottom"
                     :aria-label="t('studio.moveDown')"
                     @click.stop="$emit('reorder', item.id, 1)" />
        </span>
      </li>
    </ul>
    <div v-if="!items.length" class="empty">{{ t("studio.noLayers") }}</div>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { Bottom, Top } from "@element-plus/icons-vue";
import { t } from "../../i18n";

const props = defineProps({
  items: { type: Array, default: () => [] },
  selectedIds: { type: Array, default: () => [] },
});
const emit = defineEmits(["select", "reorder", "move"]);

const ordered = computed(() => [...props.items].reverse());
const dragIndex = ref(-1);

function startDrag(index, event) {
  dragIndex.value = index;
  event.dataTransfer.effectAllowed = "move";
  event.dataTransfer.setData("text/plain", String(index));
}

function drop(index) {
  if (dragIndex.value < 0 || dragIndex.value === index) return;
  const from = props.items.length - 1 - dragIndex.value;
  const to = props.items.length - 1 - index;
  emit("move", from, to);
  dragIndex.value = -1;
}
</script>

<style scoped>
.layers { border-top: 1px solid var(--odf-rule-soft); padding: 10px 12px; }
.layers-head { display: flex; justify-content: space-between; font-size: var(--text-xs);
               font-weight: 600; color: var(--odf-muted);
               margin-bottom: 6px; }
.list { list-style: none; margin: 0; padding: 0; max-height: 220px;
        overflow: auto; }
.list li { display: flex; align-items: center; gap: 6px; padding: 4px 6px;
           border-radius: 6px; font-size: var(--text-xs); cursor: pointer; }
.list li:hover { background: var(--odf-accent-soft, var(--odf-accent-soft)); }
.list li.active { background: var(--odf-accent-soft, var(--odf-accent-soft));
                  color: var(--odf-accent); }
.grip { color: var(--odf-muted, #9ca3af); font-size: var(--text-xs); cursor: grab; }
.label { flex: 1; overflow: hidden; text-overflow: ellipsis;
         white-space: nowrap; }
.type { color: var(--odf-muted); font-size: var(--text-xs); }
.ops { display: none; }
.list li:hover .ops, .list li.active .ops { display: inline-flex; }
.empty { font-size: var(--text-xs); color: var(--odf-muted); padding: 6px 4px; }
</style>
