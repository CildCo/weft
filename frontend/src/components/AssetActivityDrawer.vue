<template>
  <el-drawer :model-value="modelValue" :title="t('asset.comments')"
             size="520px"
             @update:model-value="$emit('update:modelValue', $event)"
             @open="load">
    <el-tabs v-model="tab">
      <el-tab-pane :label="t('asset.comments')" name="comments">
        <div class="compose">
          <el-input v-model="draft" type="textarea" :rows="3"
                    :placeholder="t('asset.commentPlaceholder')" />
          <div class="compose-actions">
            <el-button size="small" type="primary"
                       :disabled="!draft.trim() || !writable"
                       :loading="saving" @click="submit">
              {{ t("asset.addComment") }}
            </el-button>
          </div>
        </div>
        <div v-for="comment in comments" :key="comment.id" class="comment"
             :class="{ resolved: comment.status === 'resolved' }">
          <div class="comment-head">
            <b>{{ comment.actor }}</b>
            <span class="muted">{{ fmt(comment.created_at) }}</span>
            <el-tag v-if="comment.status === 'resolved'" size="small"
                    type="success">{{ t("asset.resolved") }}</el-tag>
          </div>
          <div class="comment-body">{{ comment.body }}</div>
          <div class="comment-actions">
            <el-button link size="small"
                       @click="toggle(comment)">
              {{ comment.status === "resolved"
                ? t("asset.reopen") : t("asset.resolve") }}
            </el-button>
          </div>
        </div>
        <el-empty v-if="!comments.length" :image-size="48"
                  :description="t('asset.noComments')" />
      </el-tab-pane>
      <el-tab-pane :label="t('asset.activity')" name="activity">
        <div v-for="(event, index) in activity" :key="index" class="event">
          <span class="event-dot" :class="event.kind"></span>
          <div class="event-main">
            <div class="event-line">
              <b>{{ event.actor || "-" }}</b>
              <span>{{ event.action }}</span>
              <span class="muted">{{ fmt(event.at) }}</span>
            </div>
            <div v-if="event.detail?.body" class="event-detail">
              {{ event.detail.body }}
            </div>
          </div>
        </div>
        <el-empty v-if="!activity.length" :image-size="48"
                  :description="t('asset.noActivity')" />
      </el-tab-pane>
    </el-tabs>
  </el-drawer>
</template>

<script setup>
import { ref } from "vue";
import { ElMessage } from "element-plus";
import { api, canWrite, errMsg } from "../api";
import { fmtDate, t } from "../i18n";

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  assetId: { type: Number, default: 0 },
  assetType: { type: String, default: "" },
});
defineEmits(["update:modelValue"]);

const tab = ref("comments");
const comments = ref([]);
const activity = ref([]);
const draft = ref("");
const saving = ref(false);
const writable = canWrite();

async function load() {
  if (!props.assetId) return;
  try {
    const [commentRows, events] = await Promise.all([
      api.get(`/assets/${props.assetId}/comments`),
      api.get(`/assets/${props.assetId}/activity?limit=40`),
    ]);
    comments.value = commentRows || [];
    activity.value = events || [];
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function submit() {
  if (!draft.value.trim()) return;
  saving.value = true;
  try {
    await api.post(`/assets/${props.assetId}/comments`,
                   { body: draft.value.trim() });
    draft.value = "";
    await load();
    tab.value = "comments";
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    saving.value = false;
  }
}

async function toggle(comment) {
  try {
    await api.patch(`/assets/comments/${comment.id}`, {
      status: comment.status === "resolved" ? "open" : "resolved",
    });
    await load();
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

function fmt(value) {
  return value ? fmtDate(value) : "-";
}
</script>

<style scoped>
.compose { margin-bottom: 14px; }
.compose-actions { display: flex; justify-content: flex-end; margin-top: 6px; }
.comment { border: 1px solid var(--odf-rule-soft);
           border-radius: 8px; padding: 10px 12px; margin-bottom: 8px; }
.comment.resolved { opacity: 0.7; }
.comment-head { display: flex; align-items: center; gap: 8px;
                font-size: var(--text-xs); }
.comment-body { margin-top: 6px; font-size: var(--text-sm);
                color: var(--odf-ink); white-space: pre-wrap; }
.comment-actions { text-align: right; }
.muted { color: var(--odf-muted); font-size: var(--text-xs); }
.event { display: flex; gap: 10px; padding: 8px 0;
         border-bottom: 1px solid var(--odf-rule-soft, var(--odf-canvas-rule)); }
.event-dot { width: 8px; height: 8px; border-radius: 50%; margin-top: 5px;
             background: var(--odf-muted); flex: none; }
.event-dot.version { background: var(--odf-accent); }
.event-dot.comment { background: var(--odf-green); }
.event-main { flex: 1; min-width: 0; }
.event-line { display: flex; gap: 8px; align-items: baseline;
              flex-wrap: wrap; font-size: var(--text-xs); }
.event-detail { margin-top: 3px; font-size: var(--text-xs);
                color: var(--odf-muted); }
</style>
