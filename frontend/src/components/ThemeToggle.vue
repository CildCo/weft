<template>
  <el-dropdown trigger="click" @command="setTheme">
    <el-button link :aria-label="t('theme.title')" class="theme-button">
      <el-icon :size="16">
        <Moon v-if="themeMode === 'dark'" />
        <Sunny v-else-if="themeMode === 'light'" />
        <Monitor v-else />
      </el-icon>
    </el-button>
    <template #dropdown>
      <el-dropdown-menu>
        <el-dropdown-item command="light">
          <el-icon><Sunny /></el-icon> {{ t("theme.light") }}
        </el-dropdown-item>
        <el-dropdown-item command="dark">
          <el-icon><Moon /></el-icon> {{ t("theme.dark") }}
        </el-dropdown-item>
        <el-dropdown-item command="system">
          <el-icon><Monitor /></el-icon> {{ t("theme.system") }}
        </el-dropdown-item>
      </el-dropdown-menu>
    </template>
  </el-dropdown>
</template>

<script setup>
import { Monitor, Moon, Sunny } from "@element-plus/icons-vue";
import { t } from "../i18n";
import { setTheme, themeMode } from "../theme";
</script>

<style scoped>
.theme-button { color: var(--odf-muted); }
</style>
