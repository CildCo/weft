import { computed, onBeforeUnmount, ref } from "vue";

export function usePagedList({
  fetcher,
  filters = () => ({}),
  pageSize = 20,
  debounce = 300,
  onError = null,
  immediate = true,
} = {}) {
  const items = ref([]);
  const total = ref(0);
  const page = ref(1);
  const size = ref(pageSize);
  const loading = ref(false);
  const error = ref("");
  let token = 0;
  let timer = null;

  async function load(reset = false) {
    if (reset) page.value = 1;
    const current = ++token;
    loading.value = true;
    error.value = "";
    try {
      const result = await fetcher({
        page: page.value,
        page_size: size.value,
        ...filters(),
      });
      if (current !== token) return;
      if (Array.isArray(result)) {
        items.value = result;
        total.value = result.length;
      } else {
        items.value = result?.items || [];
        total.value = result?.total || 0;
      }
    } catch (cause) {
      if (current !== token) return;
      error.value = cause?.message || String(cause);
      if (onError) onError(cause);
    } finally {
      if (current === token) loading.value = false;
    }
  }

  function schedule(reset = true) {
    clearTimeout(timer);
    timer = setTimeout(() => load(reset), debounce);
  }

  function setPage(next) {
    page.value = next;
    load();
  }

  function setPageSize(next) {
    size.value = next;
    page.value = 1;
    load();
  }

  function reset() {
    page.value = 1;
    return load();
  }

  onBeforeUnmount(() => clearTimeout(timer));

  if (immediate) load();

  return {
    items,
    rows: items,
    total,
    page,
    pageSize: size,
    loading,
    error,
    load,
    schedule,
    setPage,
    setPageSize,
    reset,
    hasPrev: computed(() => page.value > 1),
    hasNext: computed(() => page.value * size.value < total.value),
  };
}
