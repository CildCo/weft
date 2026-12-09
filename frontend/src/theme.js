import { ref, watch } from "vue";

const KEY = "odf_theme";
const media = typeof window !== "undefined" && window.matchMedia
  ? window.matchMedia("(prefers-color-scheme: dark)")
  : null;

export const themeMode = ref(readStored());

function readStored() {
  try {
    const value = localStorage.getItem(KEY);
    return ["light", "dark", "system"].includes(value) ? value : "system";
  } catch (error) {
    return "system";
  }
}

function isDark(mode) {
  return mode === "dark" || (mode === "system" && Boolean(media?.matches));
}

export function applyTheme(mode = themeMode.value) {
  const dark = isDark(mode);
  const root = document.documentElement;
  root.dataset.theme = dark ? "dark" : "light";
  root.classList.toggle("dark", dark);
  root.style.colorScheme = dark ? "dark" : "light";
  window.dispatchEvent(new CustomEvent("odf-theme", { detail: { dark } }));
}

export function setTheme(mode) {
  themeMode.value = mode;
  try {
    localStorage.setItem(KEY, mode);
  } catch (error) {
    // storage may be unavailable in private browsing
  }
  applyTheme(mode);
}

export function initTheme() {
  applyTheme(themeMode.value);
  if (media) {
    const onChange = () => {
      if (themeMode.value === "system") applyTheme("system");
    };
    if (media.addEventListener) media.addEventListener("change", onChange);
    else if (media.addListener) media.addListener(onChange);
  }
  watch(themeMode, (mode) => applyTheme(mode));
}

export function currentDark() {
  return document.documentElement.dataset.theme === "dark";
}
