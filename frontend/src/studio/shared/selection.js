import { computed, ref } from "vue";

export function useSelection() {
  const ids = ref([]);

  const primaryId = computed(
    () => ids.value[ids.value.length - 1] || "");
  const count = computed(() => ids.value.length);

  function isSelected(id) {
    return ids.value.includes(id);
  }

  function replace(id) {
    ids.value = id ? [id] : [];
  }

  function set(list) {
    const seen = new Set();
    ids.value = (list || []).filter((id) => {
      if (!id || seen.has(id)) return false;
      seen.add(id);
      return true;
    });
  }

  function toggle(id, additive = false) {
    if (!id) return;
    if (!additive) {
      ids.value = [id];
      return;
    }
    if (isSelected(id)) {
      ids.value = ids.value.filter((item) => item !== id);
      return;
    }
    ids.value = [...ids.value, id];
  }

  function add(list) {
    const next = new Set(ids.value);
    for (const id of list || []) {
      if (id) next.add(id);
    }
    ids.value = [...next];
  }

  function remove(list) {
    const drop = new Set(list || []);
    ids.value = ids.value.filter((id) => !drop.has(id));
  }

  function clear() {
    ids.value = [];
  }

  function prune(existing) {
    const keep = new Set(existing || []);
    ids.value = ids.value.filter((id) => keep.has(id));
  }

  return {
    ids, primaryId, count, isSelected, replace, set, toggle, add, remove,
    clear, prune,
  };
}
