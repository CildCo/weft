<template>
  <el-dialog :model-value="modelValue" :title="t('tpl.title')" width="680px"
             @update:model-value="close" @open="load">
    <div class="market-bar">
      <el-input v-model="query" size="small" clearable
                :placeholder="t('tpl.search')" style="width: 240px" />
      <div class="tag-row">
        <button type="button" class="tag-chip"
                :class="{ active: !activeTag }" @click="activeTag = ''">
          {{ t("tpl.allTags") }}
        </button>
        <button v-for="tag in allTags" :key="tag" type="button"
                class="tag-chip" :class="{ active: activeTag === tag }"
                @click="activeTag = activeTag === tag ? '' : tag">
          {{ tag }}
        </button>
      </div>
    </div>
    <div class="tpl-grid">
      <button v-for="item in shown" :key="item.id" type="button"
              class="tpl-card" :class="{ active: selected === item.id }"
              @click="pick(item)">
        <span class="kind">{{ item.type }}</span>
        <b>{{ text(item, 'title') }}</b>
        <span>{{ text(item, 'description') }}</span>
        <span class="tags">
          <el-tag v-for="tag in item.tags || []" :key="tag" size="small"
                  type="info">{{ tag }}</el-tag>
        </span>
      </button>
    </div>
    <el-empty v-if="!shown.length" :description="t('tpl.empty')"
              :image-size="48" />
    <el-form v-if="selected" label-width="96px" class="tpl-form">
      <el-form-item :label="t('tpl.name')">
        <el-input v-model="form.name" />
      </el-form-item>
      <el-form-item v-if="isData" :label="mode === 'pipeline'
                      ? t('tpl.sourceDatasource') : t('tpl.datasource')">
        <el-select v-model="form.datasource_id" style="width: 100%">
          <el-option v-for="d in sourceOptions" :key="d.id" :value="d.id"
                     :label="`${d.name} (${d.kind})`" />
        </el-select>
      </el-form-item>
      <el-form-item v-if="isData" :label="mode === 'pipeline'
                      ? t('tpl.sourceTable') : t('tpl.table')">
        <el-input v-model="form.table" placeholder="schema.table" />
      </el-form-item>
      <template v-if="mode === 'pipeline'">
        <el-form-item :label="t('tpl.targetDatasource')">
          <el-select v-model="form.target_datasource_id" style="width: 100%">
            <el-option v-for="d in sinkOptions" :key="d.id" :value="d.id"
                       :label="`${d.name} (${d.kind})`" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('tpl.targetTable')">
          <el-input v-model="form.target_table" placeholder="schema.table" />
        </el-form-item>
        <el-form-item label="PK">
          <el-input v-model="form.pk" placeholder="id" />
        </el-form-item>
      </template>
      <el-form-item v-else-if="isData" :label="t('tpl.schema')">
        <el-input v-model="form.schema_name"
                  :placeholder="t('tpl.schemaHint')" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="close(false)">{{ t("common.cancel") }}</el-button>
      <el-button type="primary" :loading="saving" :disabled="!selected"
                 @click="submit">
        {{ t("tpl.create") }}
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { computed, reactive, ref } from "vue";
import { ElMessage } from "element-plus";
import { api, errMsg } from "../api";
import { locale, t } from "../i18n";

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  mode: { type: String, default: "model" },
});
const emit = defineEmits(["update:modelValue", "created"]);
const templates = ref([]);
const datasources = ref([]);
const selected = ref("");
const query = ref("");
const activeTag = ref("");
const saving = ref(false);
const form = reactive({
  name: "", datasource_id: null, table: "", schema_name: "",
  target_datasource_id: null, target_table: "", pk: "id",
});

const isData = computed(() =>
  ["model", "pipeline"].includes(props.mode));
const allTags = computed(() => {
  const seen = new Set();
  for (const item of templates.value) {
    for (const tag of item.tags || []) seen.add(tag);
  }
  return [...seen];
});
const shown = computed(() => {
  const needle = query.value.trim().toLowerCase();
  return templates.value.filter((item) => {
    if (activeTag.value && !(item.tags || []).includes(activeTag.value)) {
      return false;
    }
    if (!needle) return true;
    return [item.title, item.title_en, item.description,
            item.description_en, ...(item.tags || [])]
      .filter(Boolean)
      .some((value) => String(value).toLowerCase().includes(needle));
  });
});
const sourceOptions = computed(() => datasources.value.filter(
  (d) => d.capabilities && (props.mode === "pipeline"
    ? d.capabilities.source : d.capabilities.query)));
const sinkOptions = computed(() => datasources.value.filter(
  (d) => d.capabilities && d.capabilities.sink));

function text(item, key) {
  if (locale.value === "en") return item[`${key}_en`] || item[key];
  return item[key];
}

function close(value) {
  emit("update:modelValue", value);
}

async function load() {
  try {
    const list = await api.get(`/templates?type=${props.mode}`);
    templates.value = list.items || [];
    if (isData.value) datasources.value = await api.get("/datasources");
    if (templates.value.length && !selected.value) pick(templates.value[0]);
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

function pick(item) {
  selected.value = item.id;
  form.name = text(item, "title");
}

const selectedItem = computed(
  () => templates.value.find((item) => item.id === selected.value) || null);

async function submit() {
  if (isData.value && (!form.datasource_id || !form.table)) {
    ElMessage.error(t("tpl.required"));
    return;
  }
  saving.value = true;
  try {
    const result = await api.post(`/templates/${selected.value}/apply`, {
      name: form.name,
      datasource_id: form.datasource_id,
      table: form.table,
      schema_name: form.schema_name,
      target_datasource_id: form.target_datasource_id,
      target_table: form.target_table,
      pk: form.pk,
    });
    ElMessage.success(t("tpl.created"));
    close(false);
    emit("created", result);
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    saving.value = false;
  }
}
</script>

<style scoped>
.market-bar { display: flex; flex-direction: column; gap: 8px;
              margin-bottom: 12px; }
.tag-row { display: flex; gap: 6px; flex-wrap: wrap; }
.tag-chip { border: 1px solid var(--odf-rule-soft);
            background: var(--odf-surface);
            color: var(--odf-muted); border-radius: var(--radius-sm);
            padding: 1px 10px; font-size: var(--text-xs); cursor: pointer; }
.tag-chip.active { border-color: var(--odf-accent);
                   color: var(--odf-accent);
                   background: var(--odf-accent-soft, var(--odf-accent-soft)); }
.tpl-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px;
            margin-bottom: 14px; }
.tpl-card { text-align: left; border: 1px solid var(--odf-rule-soft);
            border-radius: 8px; background: var(--odf-surface);
            padding: 10px 12px; cursor: pointer; display: flex;
            flex-direction: column; gap: 4px; }
.tpl-card b { font-size: var(--text-sm); color: var(--odf-ink); }
.tpl-card span { font-size: var(--text-xs); color: var(--odf-muted); }
.tpl-card .kind { font-size: var(--text-xs); text-transform: uppercase;
                  color: var(--odf-accent); }
.tpl-card .tags { display: flex; gap: 4px; flex-wrap: wrap; margin-top: 2px; }
.tpl-card.active { border-color: var(--odf-accent);
                   box-shadow: 0 0 0 1px var(--odf-accent); }
</style>
