<template>
  <div class="visual">
    <form-section :title="t('apic.source')">
      <el-form label-width="96px" size="small">
        <el-form-item :label="t('apic.datasource')">
          <el-select v-model="q.datasource_id" style="width: 100%"
                     :aria-label="t('ded.datasource')"
                     @change="loadTables(true)">
            <el-option v-for="d in datasources" :key="d.id" :value="d.id"
                       :label="d.name" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('apic.table')">
          <el-select v-model="q.table" filterable style="width: 100%"
                     :aria-label="t('cat.tabTables')"
                     @change="pickTable(true)">
            <el-option v-for="t in tables" :key="tableValue(t)"
                       :value="tableValue(t)" :label="tableValue(t)" />
          </el-select>
        </el-form-item>
      </el-form>
    </form-section>

    <form-section :title="t('apic.joins')" :default-open="false">
      <div v-for="(join, index) in joins" :key="index" class="join-box">
        <div class="row">
          <el-select v-model="join.type" style="width: 120px"
                     :aria-label="t('apic.joinType')">
            <el-option value="inner" :label="t('apic.joinInner')" />
            <el-option value="left" :label="t('apic.joinLeft')" />
            <el-option value="right" :label="t('apic.joinRight')" />
            <el-option value="full" :label="t('apic.joinFull')" />
          </el-select>
          <el-select v-model="join.table" filterable style="flex: 1"
                     :placeholder="t('apic.joinTable')"
                     @change="joinTableChanged(join)">
            <el-option v-for="t in tables" :key="tableValue(t)"
                       :value="tableValue(t)" :label="tableValue(t)" />
          </el-select>
          <el-input v-model="join.alias" style="width: 110px"
                    :placeholder="t('apic.joinAlias')"
                    @change="pruneRefs" />
          <el-button link type="danger" :aria-label="t('common.remove')"
                     @click="removeJoin(index)">×</el-button>
        </div>
        <div class="row">
          <el-select v-model="join.left" filterable style="flex: 1"
                     :placeholder="t('apic.leftColumn')">
            <el-option v-for="c in availableColumns" :key="c" :value="c"
                       :label="c" />
          </el-select>
          <span class="join-eq">=</span>
          <el-select v-model="join.right" filterable style="flex: 1"
                     :placeholder="t('apic.rightColumn')">
            <el-option v-for="c in rightColumns(join)" :key="c" :value="c"
                       :label="c" />
          </el-select>
        </div>
      </div>
      <div class="row">
        <el-button link type="primary" :disabled="joins.length >= 8"
                   @click="addJoin">{{ t("apic.addJoin") }}</el-button>
        <span class="hint">{{ t("apic.joinHint") }}</span>
      </div>
    </form-section>

    <form-section :title="t('apic.fields')">
      <div v-for="(s, i) in q.select" :key="i" class="row">
        <el-select v-model="s.column" filterable style="width: 180px"
                   :aria-label="t('ded.column')">
          <el-option v-for="c in availableColumns" :key="c" :value="c"
                     :label="c" />
          <el-option v-if="!joins.length" value="*" label="*" />
        </el-select>
        <el-select v-model="s.agg" clearable :placeholder="t('apic.aggregate')"
                   :aria-label="t('apic.aggregate')"
                   style="width: 100px">
          <el-option v-for="a in aggs" :key="a" :value="a" :label="a" />
        </el-select>
        <el-input v-model="s.as" :placeholder="t('apic.alias')"
                  style="width: 120px" />
        <el-button link type="danger"
                   :aria-label="t('common.remove')"
                   @click="q.select.splice(i, 1)">×</el-button>
      </div>
      <el-button link type="primary" @click="q.select.push({ column: '' })">
        {{ t("apic.addField") }}
      </el-button>
    </form-section>

    <form-section :title="t('apic.filters')" :default-open="false">
      <div v-for="(f, i) in q.filters" :key="i" class="row">
        <el-select v-model="f.column" filterable style="width: 160px"
                   :aria-label="t('ded.column')">
          <el-option v-for="c in availableColumns" :key="c" :value="c"
                     :label="c" />
        </el-select>
        <el-select v-model="f.op" style="width: 110px"
                   :aria-label="t('ded.operation')">
          <el-option v-for="o in ops" :key="o" :value="o" :label="o" />
        </el-select>
        <el-input v-if="f.op === 'in'" :model-value="inText(f)"
                  :placeholder="t('apic.commaSeparated')"
                  style="width: 160px"
                  @update:model-value="setIn(f, $event)" />
        <el-select v-else-if="!isNull(f.op)" v-model="f.param" clearable
                   :placeholder="t('apic.param')" style="width: 120px">
          <el-option v-for="p in params" :key="p.name" :value="p.name"
                     :label="p.name" />
        </el-select>
        <el-input v-if="!isNull(f.op) && !f.param"
                  v-model="f.value" :placeholder="t('apic.fixedValue')"
                  style="width: 120px" />
        <el-button link type="danger" :aria-label="t('common.remove')"
                   @click="q.filters.splice(i, 1)">×</el-button>
      </div>
      <el-button link type="primary"
                 @click="q.filters.push({ column: '', op: '=' , value: '' })">
        {{ t("apic.addFilter") }}
      </el-button>
    </form-section>

    <form-section :title="t('apic.groupSortLimit')" :default-open="false">
      <el-select v-model="q.group_by" multiple filterable
                 :placeholder="t('apic.groupFields')"
                 :aria-label="t('apic.groupFields')" style="width: 100%">
        <el-option v-for="c in availableColumns" :key="c" :value="c"
                   :label="c" />
      </el-select>
      <div v-for="(o, i) in q.order_by" :key="i" class="row"
           style="margin-top: 8px">
        <el-select v-model="o.column" filterable style="width: 180px"
                   :aria-label="t('apic.orderBy')">
          <el-option v-for="c in orderColumns" :key="c" :value="c"
                     :label="c" />
        </el-select>
        <el-select v-model="o.dir" style="width: 100px"
                   :aria-label="t('apic.orderBy')">
          <el-option value="asc" :label="t('apic.asc')" />
          <el-option value="desc" :label="t('apic.desc')" />
        </el-select>
        <el-button link type="danger" :aria-label="t('common.remove')"
                   @click="q.order_by.splice(i, 1)">×</el-button>
      </div>
      <el-button link type="primary"
                 @click="q.order_by.push({ column: '', dir: 'asc' })">
        {{ t("apic.addSort") }}
      </el-button>
      <el-form label-width="96px" size="small" style="margin-top: 12px">
        <el-form-item :label="t('apic.maxRows')">
          <el-input-number v-model="q.limit" :min="1" :max="10000" />
        </el-form-item>
      </el-form>
    </form-section>
  </div>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { api } from "../../api";
import { t } from "../../i18n";
import FormSection from "../../components/ui/FormSection.vue";

const props = defineProps({
  content: { type: Object, required: true },
  datasources: { type: Array, default: () => [] },
});
const q = computed(() => props.content.query);
const params = computed(() => props.content.params || []);
const tables = ref([]);
const columns = ref([]);
const aggs = ["sum", "count", "avg", "min", "max"];
const ops = ["=", "!=", ">", ">=", "<", "<=", "in", "like",
             "is null", "is not null"];

const joins = computed(() => {
  if (!Array.isArray(q.value.joins)) q.value.joins = [];
  return q.value.joins;
});

const tableMap = computed(() => new Map(
  tables.value.map((item) => [tableValue(item), item])));

const joinColumns = computed(() => {
  const out = {};
  for (const join of joins.value) {
    const item = tableMap.value.get(join.table);
    out[join.alias] = item
      ? (item.columns || []).map((column) => column.name) : [];
  }
  return out;
});

const availableColumns = computed(() => {
  if (!joins.value.length) return columns.value;
  const out = columns.value.map((column) => `t.${column}`);
  for (const [alias, names] of Object.entries(joinColumns.value)) {
    out.push(...names.map((name) => `${alias}.${name}`));
  }
  return out;
});

const orderColumns = computed(() => {
  const aliases = (q.value.select || []).map((s) => s.as).filter(Boolean);
  return [...new Set([...availableColumns.value, ...aliases])];
});

function isNull(op) { return op === "is null" || op === "is not null"; }
function inText(f) {
  return Array.isArray(f.value) ? f.value.join(", ") : (f.value || "");
}
function setIn(f, text) {
  f.value = text.split(",").map((s) => s.trim()).filter(Boolean);
}
function tableValue(t) {
  return t.schema && t.schema !== "public" && t.schema !== "main"
    ? `${t.schema}.${t.table}` : t.table;
}

function rightColumns(join) {
  return (joinColumns.value[join.alias] || []).map(
    (name) => `${join.alias}.${name}`);
}

async function loadTables(clear = true) {
  if (clear) {
    q.value.table = "";
    columns.value = [];
  }
  if (!q.value.datasource_id) return;
  tables.value = await api.tablesOf(q.value.datasource_id);
  if (!clear) pickTable(false);
}

function pickTable(reset = false) {
  const found = tables.value.find((x) => tableValue(x) === q.value.table
    || `${x.schema}.${x.table}` === q.value.table
    || x.table === q.value.table);
  columns.value = found ? (found.columns || []).map((c) => c.name) : [];
  if (reset) {
    q.value.joins = [];
    delete q.value.alias;
    pruneRefs();
  }
}

function ensureAlias() {
  if (joins.value.length) {
    if (!q.value.alias) q.value.alias = "t";
  } else {
    delete q.value.alias;
  }
}

function addJoin() {
  const used = new Set(joins.value.map((join) => join.alias));
  let index = joins.value.length + 1;
  let alias = `j${index}`;
  while (used.has(alias)) {
    index += 1;
    alias = `j${index}`;
  }
  joins.value.push({ type: "inner", table: "", alias, left: "", right: "" });
  ensureAlias();
}

function removeJoin(index) {
  joins.value.splice(index, 1);
  ensureAlias();
  pruneRefs();
}

function joinTableChanged(join) {
  const used = new Set(joins.value
    .filter((item) => item !== join).map((item) => item.alias));
  const base = (join.table.split(".").pop() || "j")
    .replace(/\W/g, "_").slice(0, 24) || "j";
  if (!join.alias || /^j\d+$/.test(join.alias) || used.has(join.alias)) {
    let alias = base;
    let suffix = 1;
    while (used.has(alias)) {
      suffix += 1;
      alias = `${base}${suffix}`;
    }
    join.alias = alias;
  }
  join.left = "";
  join.right = "";
  ensureAlias();
  pruneRefs();
}

function pruneRefs() {
  const allowed = new Set(availableColumns.value);
  q.value.select = (q.value.select || []).filter(
    (item) => allowed.has(item.column)
      || (item.column === "*" && !joins.value.length));
  q.value.filters = (q.value.filters || []).filter(
    (item) => allowed.has(item.column));
  q.value.group_by = (q.value.group_by || []).filter(
    (item) => allowed.has(item));
  for (const join of joins.value) {
    if (join.left && !allowed.has(join.left)) join.left = "";
    if (join.right && !rightColumns(join).includes(join.right)) {
      join.right = "";
    }
  }
}

watch(() => q.value.datasource_id, (v) => { if (v) loadTables(false); },
      { immediate: true });
</script>

<style scoped>
.visual { padding: var(--space-3); }
.row { display: flex; gap: 6px; margin-bottom: 6px; align-items: center;
       flex-wrap: wrap; }
.join-box { border: 1px solid var(--odf-rule-soft);
            border-radius: var(--radius-sm);
            padding: var(--space-2) var(--space-2) var(--space-1);
            margin-bottom: var(--space-2); }
.join-eq { color: var(--odf-muted); font-family: var(--odf-mono); }
.hint { color: var(--odf-muted); font-size: var(--text-xs); }
</style>
