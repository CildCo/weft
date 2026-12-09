import { nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { onBeforeRouteLeave } from "vue-router";
import { ElMessageBox } from "element-plus";
import { t } from "./i18n";

export function useDraftSafety({ content, save, delay = 2500 }) {
  const dirty = ref(false);
  const saving = ref(false);
  const saved = ref(false);
  let timer = null;
  let savedTimer = null;
  let armed = false;
  let ignoring = false;

  function markSaved() {
    saved.value = true;
    if (savedTimer) clearTimeout(savedTimer);
    savedTimer = setTimeout(() => {
      saved.value = false;
    }, 2000);
  }

  function onBeforeUnload(event) {
    if (!dirty.value) return;
    event.preventDefault();
    event.returnValue = "";
  }

  async function flush() {
    if (!dirty.value || saving.value) return true;
    saving.value = true;
    try {
      const ok = await save(true);
      if (ok) {
        dirty.value = false;
        markSaved();
      }
      return ok;
    } finally {
      saving.value = false;
    }
  }

  watch(content, () => {
    if (!armed || ignoring) return;
    dirty.value = true;
    if (timer) clearTimeout(timer);
    timer = setTimeout(flush, delay);
  }, { deep: true });

  onMounted(() => {
    armed = true;
    window.addEventListener("beforeunload", onBeforeUnload);
  });

  onBeforeUnmount(() => {
    if (timer) clearTimeout(timer);
    if (savedTimer) clearTimeout(savedTimer);
    window.removeEventListener("beforeunload", onBeforeUnload);
  });

  onBeforeRouteLeave(async () => {
    if (!dirty.value) return true;
    if (timer) clearTimeout(timer);
    if (await flush()) return true;
    try {
      await ElMessageBox.confirm(t("save.leaveFailed"), t("save.leaveTitle"), {
        type: "warning",
        confirmButtonText: t("save.leave"),
        cancelButtonText: t("save.stay"),
      });
      return true;
    } catch {
      return false;
    }
  });

  function reset() {
    dirty.value = false;
    saved.value = false;
    ignoring = true;
    nextTick(() => {
      ignoring = false;
    });
    if (timer) clearTimeout(timer);
    if (savedTimer) clearTimeout(savedTimer);
    timer = null;
    savedTimer = null;
  }

  return { dirty, saving, saved, flush, reset };
}
