<template>
  <div ref="host" class="code-editor" :style="hostStyle"></div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { EditorView, basicSetup } from "codemirror";
import { sql } from "@codemirror/lang-sql";
import { python } from "@codemirror/lang-python";
import { json } from "@codemirror/lang-json";

const props = defineProps({
  modelValue: { type: String, default: "" },
  language: { type: String, default: "text" },
  schema: { type: Object, default: null },
  label: { type: String, default: "" },
  minHeight: { type: String, default: "220px" },
  readonly: { type: Boolean, default: false },
});
const emit = defineEmits(["update:modelValue"]);
const host = ref(null);
let view = null;

const hostStyle = computed(() => ({ "--code-min-height": props.minHeight }));

function languageOf() {
  if (props.language === "sql") {
    return sql(props.schema && Object.keys(props.schema).length
      ? { schema: props.schema } : {});
  }
  if (props.language === "python") return python();
  if (props.language === "json") return json();
  return [];
}

function build() {
  const doc = props.modelValue || "";
  const cursor = view ? view.state.selection.main.head : null;
  if (view) view.destroy();
  view = new EditorView({
    doc,
    selection: cursor === null ? undefined
      : { anchor: Math.min(cursor, doc.length) },
    extensions: [
      basicSetup,
      languageOf(),
      EditorView.editable.of(!props.readonly),
      EditorView.contentAttributes.of({
        "aria-label": props.label || props.language,
      }),
      EditorView.updateListener.of((update) => {
        if (update.docChanged && !props.readonly) {
          emit("update:modelValue", update.state.doc.toString());
        }
      }),
    ],
    parent: host.value,
  });
}

onMounted(build);
watch(() => [props.language, props.schema], build, { deep: true });
watch(() => props.readonly, build);

watch(() => props.modelValue, (value) => {
  if (view && value !== view.state.doc.toString()) {
    view.dispatch({ changes: {
      from: 0, to: view.state.doc.length, insert: value || "",
    } });
  }
});

defineExpose({ focus: () => view?.focus() });

onBeforeUnmount(() => view?.destroy());
</script>

<style scoped>
.code-editor {
  display: flex;
  flex-direction: column;
  height: var(--code-min-height);
  min-height: var(--code-min-height);
  border: 1px solid var(--odf-rule-soft);
  overflow: hidden;
}
.code-editor :deep(.cm-editor) {
  flex: 1 1 auto;
  height: auto;
  min-height: 0;
  font-size: var(--text-sm);
}
.code-editor :deep(.cm-scroller) {
  flex: 1 1 auto;
  min-height: 0;
  font-family: ui-monospace, monospace;
}
.code-editor :deep(.cm-editor.cm-focused) { outline: none; }
</style>
