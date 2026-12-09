import { onBeforeUnmount, unref } from "vue";

const TYPING = 'input, textarea, select, [contenteditable="true"], '
  + '.cm-editor, .cm-content, .el-select__input';

function isTyping(target) {
  return !!(target && target.closest && target.closest(TYPING));
}

export function useCanvasKeys(handlers, enabled = true) {
  function onKey(event) {
    if (!unref(enabled)) return;
    const key = String(event.key || "").toLowerCase();
    const meta = event.ctrlKey || event.metaKey;
    if (meta && key === "z") return;
    if (meta && key === "y") return;
    if (meta && key === "s") return;
    if (isTyping(event.target)) return;
    if (meta && key === "c" && handlers.copy) {
      if (handlers.copy()) event.preventDefault();
      return;
    }
    if (meta && key === "v" && handlers.paste) {
      if (handlers.paste()) event.preventDefault();
      return;
    }
    if (meta && key === "d" && handlers.duplicate) {
      if (handlers.duplicate()) event.preventDefault();
      return;
    }
    if (meta && key === "a" && handlers.selectAll) {
      if (handlers.selectAll()) event.preventDefault();
      return;
    }
    if (key === "delete" || key === "backspace") {
      if (handlers.remove && handlers.remove()) event.preventDefault();
      return;
    }
    if (key === "escape" && handlers.escape) {
      handlers.escape();
      return;
    }
    const moves = {
      arrowleft: [-1, 0],
      arrowright: [1, 0],
      arrowup: [0, -1],
      arrowdown: [0, 1],
    };
    const move = moves[key];
    if (move && handlers.nudge) {
      const step = event.shiftKey ? 4 : 1;
      if (handlers.nudge(move[0] * step, move[1] * step)) {
        event.preventDefault();
      }
    }
  }

  window.addEventListener("keydown", onKey);
  onBeforeUnmount(() => window.removeEventListener("keydown", onKey));
}
