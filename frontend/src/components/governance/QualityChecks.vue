<template>
  <div class="quality-checks">
    <div v-for="(check, index) in rows" :key="index" class="check">
      <div class="check-head">
        <el-select v-model="check.kind" size="small" style="width: 150px"
                   @change="emitUpdate">
          <el-option v-for="kind in KINDS" :key="kind" :value="kind"
                     :label="kindLabel(kind)" />
        </el-select>
        <el-input v-if="check.kind !== 'sql'" v-model="check.column"
                  size="small" style="width: 150px"
                  :placeholder="t('gov.qualityColumn')"
                  @input="emitUpdate" />
        <el-button link type="danger" :aria-label="t('common.remove')"
                   @click="remove(index)">×</el-button>
      </div>
      <tags-field v-if="check.kind === 'accepted_values'"
                  v-model="check.valuesText" class="field"
                  :placeholder="t('gov.allowedValuesHint')"
                  @update:model-value="emitUpdate" />
      <div v-if="check.kind === 'max_null_pct'" class="field inline">
        <span class="hint">{{ t("gov.maxNullPct") }}</span>
        <el-input-number v-model="check.max_null_pct" :min="0" :max="100"
                         size="small" :controls="false" style="width: 100px"
                         @change="emitUpdate" />
      </div>
      <code-editor v-if="check.kind === 'sql'" v-model="check.sql"
                   class="field" language="sql" min-height="90px"
                   :label="t('gov.checkSql')"
                   @update:model-value="emitUpdate" />
    </div>
    <el-button link type="primary" @click="add">
      + {{ t("gov.addQualityCheck") }}
    </el-button>
  </div>
</template>

<script setup>
import { ref, watch } from "vue";
import { t } from "../../i18n";
import TagsField from "../ui/TagsField.vue";
import CodeEditor from "../ui/CodeEditor.vue";

const props = defineProps({
  modelValue: { type: Array, default: () => [] },
});
const emit = defineEmits(["update:modelValue"]);

const KINDS = ["not_null", "unique", "accepted_values", "max_null_pct", "sql"];

function normalize(check) {
  return {
    kind: check.kind || "not_null",
    column: check.column || "",
    valuesText: (check.values || []).join(", "),
    max_null_pct: check.max_null_pct ?? 10,
    sql: check.sql || "",
  };
}

const rows = ref((props.modelValue || []).map(normalize));

function kindLabel(kind) {
  return t("gov.kind." + kind);
}

function rowsToModel() {
  return rows.value.map((row) => {
    if (row.kind === "sql") return { kind: "sql", sql: row.sql };
    const out = { kind: row.kind, column: row.column.trim() };
    if (row.kind === "accepted_values") {
      out.values = String(row.valuesText || "").split(",")
        .map((item) => item.trim()).filter(Boolean);
    }
    if (row.kind === "max_null_pct") {
      out.max_null_pct = row.max_null_pct ?? 0;
    }
    return out;
  });
}

function emitUpdate() {
  emit("update:modelValue", rowsToModel());
}

watch(() => props.modelValue, (value) => {
  if (JSON.stringify(value || []) === JSON.stringify(rowsToModel())) return;
  rows.value = (value || []).map(normalize);
}, { deep: true });

function add() {
  rows.value.push(normalize({}));
  emitUpdate();
}

function remove(index) {
  rows.value.splice(index, 1);
  emitUpdate();
}
</script>

<style scoped>
.check {
  border: 1px solid var(--odf-rule-soft);
  border-radius: var(--radius-sm);
  padding: 8px;
  margin-bottom: 8px;
}
.check-head {
  display: flex;
  align-items: center;
  gap: 8px;
}
.field { display: block; margin-top: 8px; }
.field.inline {
  display: flex;
  align-items: center;
  gap: 8px;
}
.hint { color: var(--odf-muted); font-size: var(--text-xs); }
</style>
