import { onBeforeUnmount, onMounted } from "vue";
import { t } from "../i18n";

const KEYS = ["flow.zoomIn", "flow.zoomOut", "flow.fit", "flow.lock"];

export function useFlowControlLabels() {
  let timer = null;

  function apply() {
    const buttons = document.querySelectorAll(".vue-flow__controls-button");
    buttons.forEach((button, index) => {
      const label = t(KEYS[index] || "flow.action");
      if (!button.getAttribute("aria-label")) {
        button.setAttribute("aria-label", label);
      }
      if (!button.getAttribute("title")) {
        button.setAttribute("title", label);
      }
    });
  }

  onMounted(() => {
    apply();
    timer = setTimeout(apply, 400);
  });

  onBeforeUnmount(() => {
    if (timer) clearTimeout(timer);
  });
}
