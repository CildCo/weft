<template>
  <admin-shell name="admin-users">
    <page-header icon="user" :title="t('menu.users')"
                 :intro="t('users.intro')">
      <template #actions>
        <el-button size="small" @click="openMembers">
          {{ t("users.members") }}
        </el-button>
        <el-button size="small" type="primary" @click="dialog = true">
          {{ t("users.create") }}
        </el-button>
      </template>
    </page-header>
    <filter-bar>
      <el-input v-model="q" :placeholder="t('users.searchPlaceholder')" clearable
                style="width: 220px" :prefix-icon="Search" />
      <template #actions>
        <el-button size="small" @click="load" :loading="loading">
          {{ t("users.refresh") }}
        </el-button>
      </template>
    </filter-bar>

    <section-card flush>
      <el-table :data="rows" size="small" v-loading="loading">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column :label="t('users.username')" min-width="190">
          <template #default="{ row }">
            <span class="entity-cell">
              <entity-icon type="user" :size="20" />
              <b>{{ row.username }}</b>
            </span>
          </template>
        </el-table-column>
        <el-table-column :label="t('users.role')" width="180">
          <template #default="{ row }">
            <el-select :model-value="row.role" size="small" style="width: 140px"
                       :aria-label="t('users.projectRole')"
                       :disabled="locked(row)" :title="lockReason(row)"
                       @change="(v) => changeRole(row, v)">
              <el-option value="viewer" label="viewer" />
              <el-option value="editor" label="editor" />
              <el-option value="approver" label="approver" />
              <el-option value="admin" label="admin" />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column :label="t('users.active')" width="100">
          <template #default="{ row }">
            <el-switch :model-value="row.active" :disabled="locked(row)"
                       :aria-label="t('users.active')"
                       :title="lockReason(row)"
                       @change="(v) => changeActive(row, v)" />
          </template>
        </el-table-column>
        <el-table-column :label="t('users.platformAdmin')" width="150">
          <template #default="{ row }">
            <el-switch :model-value="row.platform_admin"
                       :aria-label="t('users.platformAdmin')"
                       :disabled="platformLocked(row)"
                       :title="platformLockReason(row)"
                       @change="(v) => changePlatformAdmin(row, v)" />
          </template>
        </el-table-column>
      </el-table>
      <table-pager :page="page" :page-size="pageSize" :total="total"
                   @update:page="setPage"
                   @update:page-size="setPageSize" />
      <el-empty v-if="!loading && !rows.length"
                :description="t('users.empty')" />
    </section-card>

    <el-dialog v-model="dialog" :title="t('users.create')" width="480px">
      <el-form label-width="96px">
        <el-form-item :label="t('users.username')" required>
          <el-input v-model="form.username" />
        </el-form-item>
        <el-form-item :label="t('users.password')" required>
          <el-input v-model="form.password" type="password" show-password />
        </el-form-item>
        <el-form-item :label="t('users.role')">
          <el-select v-model="form.role" style="width: 100%"
                     :aria-label="t('users.projectRole')">
            <el-option value="viewer" label="viewer" />
            <el-option value="editor" label="editor" />
            <el-option value="approver" label="approver" />
            <el-option value="admin" label="admin" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog = false">{{ t("users.cancel") }}</el-button>
        <el-button type="primary" :loading="saving" @click="create">{{ t("users.save") }}</el-button>
      </template>
    </el-dialog>

    <el-drawer v-model="membersOpen" :title="t('users.members')" size="560px"
               @open="loadProjects">
      <el-select v-model="memberProject" style="width: 100%"
                 :aria-label="t('users.selectProject')"
                 :placeholder="t('users.selectProject')" @change="loadMembers">
        <el-option v-for="p in projects" :key="p.id" :value="p.id"
                   :label="`${p.name} (${p.code})`" />
      </el-select>
      <div class="member-add">
        <el-select v-model="memberForm.user_id" filterable
                   :aria-label="t('users.selectUser')"
                   :placeholder="t('users.selectUser')" style="width: 200px">
          <el-option v-for="u in userOptions" :key="u.id" :value="u.id"
                     :label="u.username" />
        </el-select>
        <el-select v-model="memberForm.role" style="width: 120px">
          <el-option value="viewer" label="viewer" />
          <el-option value="editor" label="editor" />
          <el-option value="approver" label="approver" />
          <el-option value="admin" label="admin" />
        </el-select>
        <el-button type="primary" :disabled="!memberProject"
                   @click="addMember">{{ t("users.add") }}</el-button>
      </div>
      <el-table :data="memberItems" size="small" v-loading="memberLoading">
        <el-table-column :label="t('users.user')" min-width="150">
          <template #default="{ row }">{{ userName(row.user_id) }}</template>
        </el-table-column>
        <el-table-column prop="role" :label="t('users.projectRole')" width="120" />
        <el-table-column class-name="actions-cell" :label="t('users.actions')" width="90">
          <template #default="{ row }">
            <el-button link type="danger" @click="removeMember(row)">
              {{ t("users.remove") }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <table-pager :page="memberPage" :page-size="memberPageSize"
                   :total="memberTotal" :page-sizes="[10, 20, 50]"
                   @update:page="setMemberPage"
                   @update:page-size="setMemberPageSize" />
      <el-empty v-if="!memberItems.length" :description="t('users.emptyMembers')"
                :image-size="60" />
    </el-drawer>
  </admin-shell>
</template>

<script setup>
import AdminShell from "../components/shell/AdminShell.vue";
import { onMounted, reactive, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { Search } from "@element-plus/icons-vue";
import { api, errMsg } from "../api";
import { t } from "../i18n";
import PageHeader from "../components/PageHeader.vue";
import FilterBar from "../components/ui/FilterBar.vue";
import SectionCard from "../components/ui/SectionCard.vue";
import TablePager from "../components/ui/TablePager.vue";
import EntityIcon from "../components/EntityIcon.vue";
import { usePagedList } from "../composables/usePagedList";

const saving = ref(false);
const dialog = ref(false);
const q = ref("");
const me = ref("");
const userOptions = ref([]);

const users = usePagedList({
  pageSize: 20,
  immediate: false,
  filters: () => ({ q: q.value.trim() }),
  fetcher: ({ page, page_size, q: needle }) => api.get(
    `/users?page=${page}&page_size=${page_size}` +
    (needle ? `&q=${encodeURIComponent(needle)}` : "")),
  onError: (error) => ElMessage.error(errMsg(error)),
});
const {
  items: rows, total, page, pageSize, loading,
  load, setPage, setPageSize, schedule,
} = users;

function locked(row) {
  if (row.self ?? (row.username === me.value)) return true;
  if (row.last_admin !== undefined) return row.last_admin;
  return false;
}

function platformLocked(row) {
  if (row.self ?? (row.username === me.value)) return true;
  if (row.last_platform_admin !== undefined) return row.last_platform_admin;
  return false;
}

function platformLockReason(row) {
  if (row.self) return t("users.selfPlatformHint");
  if (platformLocked(row)) return t("users.lastPlatformHint");
  return "";
}

function lockReason(row) {
  if (row.self) return t("users.selfLockHint");
  if (locked(row)) return t("users.lastAdminHint");
  return "";
}
const form = reactive({ username: "", password: "", role: "viewer" });
const membersOpen = ref(false);
const projects = ref([]);
const memberProject = ref(null);
const memberForm = reactive({ user_id: null, role: "viewer" });

const memberList = usePagedList({
  pageSize: 10,
  immediate: false,
  fetcher: ({ page: memberPage, page_size: memberPageSize }) =>
    api.get(`/projects/${memberProject.value}/members` +
            `?page=${memberPage}&page_size=${memberPageSize}`),
  onError: (error) => ElMessage.error(errMsg(error)),
});
const {
  items: memberItems, total: memberTotal, page: memberPage,
  pageSize: memberPageSize, loading: memberLoading,
  load: loadMemberPage, setPage: setMemberPage,
  setPageSize: setMemberPageSize,
} = memberList;

function userName(id) {
  const found = rows.value.find((x) => x.id === id)
    || userOptions.value.find((x) => x.id === id);
  return found ? found.username : `${t("users.user")} ${id}`;
}

function openMembers() {
  membersOpen.value = true;
}

async function loadUserOptions() {
  try {
    const out = await api.get("/users?page=1&page_size=200");
    userOptions.value = out.items || [];
  } catch (e) {
    userOptions.value = [];
  }
}

async function loadProjects() {
  try {
    projects.value = await api.get("/projects");
    await loadUserOptions();
    if (!memberProject.value && projects.value.length) {
      memberProject.value = projects.value[0].id;
      await loadMemberPage(true);
    }
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function loadMembers() {
  if (!memberProject.value) return;
  await loadMemberPage(true);
}

async function addMember() {
  if (!memberProject.value || !memberForm.user_id) {
    ElMessage.warning(t("users.selectProjectUser"));
    return;
  }
  try {
    await api.post(`/projects/${memberProject.value}/members`,
                   { user_id: memberForm.user_id, role: memberForm.role });
    memberForm.user_id = null;
    await loadMemberPage();
    ElMessage.success(t("users.added"));
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

async function removeMember(row) {
  try {
    await ElMessageBox.confirm(
      t("users.removeConfirm").replace("{name}", userName(row.user_id)),
      t("users.removeTitle"),
      { type: "warning" });
  } catch (e) {
    return;
  }
  try {
    await api.del(`/projects/${memberProject.value}/members/${row.user_id}`);
    await loadMemberPage();
    ElMessage.success(t("users.removed"));
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

watch(q, () => schedule(true));

async function loadMe() {
  try {
    me.value = (await api.get("/auth/me")).username || "";
  } catch (e) {
    me.value = "";
  }
}

async function refresh() {
  await load();
  await loadMe();
  await loadUserOptions();
}

async function create() {
  if (!form.username || !form.password) {
    ElMessage.warning(t("users.requiredUserPass"));
    return;
  }
  saving.value = true;
  try {
    await api.post("/users", form);
    dialog.value = false;
    form.username = "";
    form.password = "";
    form.role = "viewer";
    await refresh();
    ElMessage.success(t("users.created"));
  } catch (e) {
    ElMessage.error(errMsg(e));
  } finally {
    saving.value = false;
  }
}

async function changeRole(row, role) {
  try {
    await ElMessageBox.confirm(
      t("users.changeRoleConfirm")
        .replace("{name}", row.username).replace("{role}", role),
      t("users.changeRoleTitle"), { type: "warning" });
    await api.put(`/users/${row.id}/role?role=${encodeURIComponent(role)}`);
    await refresh();
    ElMessage.success(t("users.updated"));
  } catch (e) {
    if (e !== "cancel") ElMessage.error(errMsg(e));
  }
}

async function changePlatformAdmin(row, value) {
  try {
    await api.put(
      `/users/${row.id}/platform-admin?platform_admin=${value ? "true" : "false"}`);
    await refresh();
    ElMessage.success(t("users.updated"));
  } catch (e) {
    ElMessage.error(errMsg(e));
    await refresh();
  }
}

async function changeActive(row, active) {
  try {
    await api.put(`/users/${row.id}/active?active=${active ? "true" : "false"}`);
    await refresh();
    ElMessage.success(t(active ? "users.enabled" : "users.disabled"));
  } catch (e) {
    ElMessage.error(errMsg(e));
  }
}

onMounted(refresh);
</script>

<style scoped>
.entity-cell {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.card {
  border-radius: var(--radius-lg);
  border: 1px solid var(--odf-rule-soft);
}
.member-add {
  display: flex;
  gap: 8px;
  align-items: center;
  margin: 14px 0;
}
</style>
