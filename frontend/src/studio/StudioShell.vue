<template>
  <div v-if="raw" class="studio-raw" data-archetype="canvas" :data-page="name">
    <slot />
  </div>
  <div v-else class="studio"
       :class="{ 'has-tree': showTree, 'has-config': showConfig,
                 'has-console': showConsole }"
       data-archetype="canvas" :data-page="name">
    <page-toolbar>
      <template #left>
        <el-button link @click="$router.push(back)"
                   :aria-label="t('common.back')">←</el-button>
        <slot name="toolbar-left">
          <el-input :model-value="title" size="small" style="width: 200px"
                    :aria-label="t('shell.title')"
                    @update:model-value="$emit('rename', $event)"
                    @change="$emit('rename-save', $event)" />
          <el-tag size="small" :type="published ? 'success' : 'info'">
            {{ published ? t("shell.published") : t("shell.draft") }}
          </el-tag>
          <save-state :dirty="dirty" :saving="saving" :saved="saved" />
          <favorite-button v-if="assetType && assetId" :type="assetType"
                           :id="assetId" />
        </slot>
      </template>
      <template #right>
        <slot name="toolbar-right">
          <history-controls :can-undo="canUndo" :can-redo="canRedo"
                            @undo="$emit('undo')" @redo="$emit('redo')" />
          <el-button v-if="showCron" size="small"
                     :title="cron || t('shell.cronPlaceholder')"
                     @click="openCron">{{ t("cron.button") }}</el-button>
          <el-button v-if="showValidate" size="small"
                     @click="$emit('validate')">
            {{ t("shell.validate") }}
          </el-button>
          <el-button v-if="showRun" size="small" @click="$emit('run')">
            {{ t("shell.run") }}
          </el-button>
          <el-button size="small" :loading="saving" @click="$emit('save')">
            {{ t("shell.save") }}
          </el-button>
          <el-button size="small" type="primary" @click="$emit('publish')">
            {{ t("shell.publish") }}
          </el-button>
          <action-menu :items="headerActions" @command="onHeaderCommand" />
        </slot>
      </template>
    </page-toolbar>
    <div class="studio-body">
      <aside v-if="showTree" class="tree"><slot name="tree" /></aside>
      <main class="canvas"><slot /></main>
      <aside v-if="showConfig" class="config"><slot name="config" /></aside>
    </div>
    <footer v-if="showConsole" class="console"><slot name="console" /></footer>
    <el-dialog v-if="showCron" v-model="cronOpen" :title="t('cron.title')"
               width="560px">
      <cron-builder v-model="cronDraft" />
      <template #footer>
        <el-button @click="cronOpen = false">{{ t("common.cancel") }}</el-button>
        <el-button type="primary" :disabled="!cronDraft"
                   @click="applyCron">{{ t("cron.apply") }}</el-button>
      </template>
    </el-dialog>
    <asset-activity-drawer v-model="commentsOpen" :asset-id="assetId"
                           :asset-type="assetType" />
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import HistoryControls from "../components/HistoryControls.vue";
import FavoriteButton from "../components/FavoriteButton.vue";
import CronBuilder from "../components/CronBuilder.vue";
import AssetActivityDrawer from "../components/AssetActivityDrawer.vue";
import PageToolbar from "../components/ui/PageToolbar.vue";
import ActionMenu from "../components/ui/ActionMenu.vue";
import SaveState from "../components/ui/SaveState.vue";
import { t } from "../i18n";

const props = defineProps({
  name: { type: String, default: "" },
  back: { type: String, default: "/pipelines" },
  raw: { type: Boolean, default: false },
  title: { type: String, default: "" },
  cron: { type: String, default: "" },
  published: Boolean,
  enabled: Boolean,
  saving: Boolean,
  dirty: Boolean,
  saved: Boolean,
  canUndo: Boolean,
  canRedo: Boolean,
  assetType: { type: String, default: "" },
  assetId: { type: Number, default: 0 },
  showCron: { type: Boolean, default: true },
  showValidate: { type: Boolean, default: true },
  showRun: { type: Boolean, default: true },
  showConsole: { type: Boolean, default: true },
  showTree: { type: Boolean, default: true },
  showConfig: { type: Boolean, default: true },
});
const emit = defineEmits(["save", "validate", "preview", "run", "backfill",
                          "cursors", "toggle", "publish", "versions",
                          "rename", "rename-save", "schedule", "governance",
                          "undo", "redo"]);

const cronOpen = ref(false);
const cronDraft = ref("");
const commentsOpen = ref(false);
const headerActions = computed(() => [
  { key: "preview", label: t("shell.preview") },
  { key: "backfill", label: t("shell.backfill") },
  { key: "cursors", label: t("shell.cursors") },
  { key: "toggle",
    label: props.enabled ? t("shell.disable") : t("shell.enable") },
  { key: "versions", label: t("shell.versions") },
  { key: "comments", label: t("asset.comments") },
  { key: "governance", label: t("gov.button") },
]);

function onHeaderCommand(command) {
  if (command === "comments") {
    commentsOpen.value = true;
    return;
  }
  emit(command);
}

function openCron() {
  cronDraft.value = props.cron || "0 0 8 * * *";
  cronOpen.value = true;
}

function applyCron() {
  emit("schedule", cronDraft.value);
  cronOpen.value = false;
}
</script>

<style scoped>
.studio-raw {
  box-sizing: border-box;
  min-height: 100%;
  padding: var(--page-y) var(--page-x);
}
@media (max-width: 800px) {
  .studio-raw { padding: 14px 16px; }
}
@media (max-width: 640px) {
  .studio-raw { padding: 12px; }
}
.studio {
  height: calc(100vh - 56px);
  margin: 0;
  padding: var(--page-y) var(--page-x);
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  background: var(--odf-paper);
  border: 0;
  border-radius: 0;
  overflow: hidden;
}
.studio-body {
  flex: 1;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  grid-template-rows: minmax(0, 1fr);
  min-height: 0;
}
.studio.has-tree .studio-body {
  grid-template-columns: 218px minmax(0, 1fr);
}
.studio.has-config .studio-body {
  grid-template-columns: minmax(0, 1fr) 318px;
}
.studio.has-tree.has-config .studio-body {
  grid-template-columns: 218px minmax(0, 1fr) 318px;
}
.studio.has-console .studio-body { grid-template-rows: minmax(0, 1fr); }
.tree, .config { background: var(--odf-surface); overflow: auto; }
.tree { border-right: 1px solid var(--odf-rule); }
.config { border-left: 1px solid var(--odf-rule); }
.canvas { min-width: 0; position: relative; background: #f8f9fb; }
.console {
  height: 214px;
  flex: none;
  background: var(--odf-surface);
  border-top: 1px solid var(--odf-rule);
  overflow: auto;
}
@media (max-width: 1180px) {
  .studio { padding: var(--page-y) var(--page-x);
            height: calc(100vh - 56px); }
  .studio.has-tree .studio-body {
    grid-template-columns: 180px minmax(0, 1fr);
  }
  .studio.has-config .studio-body {
    grid-template-columns: minmax(0, 1fr) 280px;
  }
  .studio.has-tree.has-config .studio-body {
    grid-template-columns: 180px minmax(0, 1fr) 280px;
  }
}
@media (max-width: 900px) {
  .studio { padding: 12px; height: auto; min-height: calc(100vh - 56px); }
  .studio.has-tree .studio-body,
  .studio.has-config .studio-body,
  .studio.has-tree.has-config .studio-body {
    grid-template-columns: 1fr;
  }
  .tree, .config { display: none; }
  .console { height: 180px; }
}
</style>
