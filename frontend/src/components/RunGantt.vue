<template>
  <div class="gantt">
    <div class="axis">
      <span v-for="tick in ticks" :key="tick" class="tick"
            :style="{ left: tick.left }">{{ tick.label }}</span>
    </div>
    <div v-for="job in rows" :key="job.id" class="row"
         :title="tooltip(job)" @click="$emit('select', job)">
      <span class="row-label">#{{ job.id }} {{ job.target_name || job.asset_id }}</span>
      <div class="track">
        <span class="bar" :class="job.status" :style="barStyle(job)" />
      </div>
      <span class="row-state">{{ job.status }}</span>
    </div>
    <div v-if="!rows.length" class="empty">{{ t("ops.noJobsGantt") }}</div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { t } from "../i18n";

const props = defineProps({
  jobs: { type: Array, default: () => [] },
});
defineEmits(["select"]);

function timeOf(value) {
  const time = value ? new Date(value).getTime() : NaN;
  return Number.isFinite(time) ? time : null;
}

const rows = computed(() => props.jobs.filter(
  (job) => timeOf(job.run_at) !== null));

const range = computed(() => {
  const times = [];
  for (const job of rows.value) {
    const start = timeOf(job.run_at);
    const end = timeOf(job.finished_at) || start + 60000;
    times.push(start, Math.max(end, start + 1000));
  }
  if (!times.length) {
    const now = Date.now();
    return { start: now - 3600000, end: now };
  }
  const start = Math.min(...times);
  const end = Math.max(...times);
  return end > start ? { start, end } : { start, end: start + 60000 };
});

function barStyle(job) {
  const { start, end } = range.value;
  const span = end - start || 1;
  const jobStart = timeOf(job.run_at);
  const jobEnd = Math.max(timeOf(job.finished_at) || jobStart + 60000,
                           jobStart + 500);
  const left = ((jobStart - start) / span) * 100;
  const width = Math.max(0.8, ((jobEnd - jobStart) / span) * 100);
  return {
    left: `${Math.min(99, left)}%`,
    width: `${Math.min(100 - Math.min(99, left), width)}%`,
  };
}

const ticks = computed(() => {
  const { start, end } = range.value;
  return [0, 0.25, 0.5, 0.75, 1].map((ratio) => {
    const time = new Date(start + (end - start) * ratio);
    return {
      left: `${ratio * 100}%`,
      label: time.toLocaleTimeString([], {
        hour: "2-digit", minute: "2-digit",
      }),
    };
  });
});

function tooltip(job) {
  const start = job.run_at ? new Date(job.run_at).toLocaleString() : "-";
  const end = job.finished_at
    ? new Date(job.finished_at).toLocaleString() : t("ops.runningNow");
  return `#${job.id} ${job.target_name || ""}\n${job.status}\n${start} → ${end}`;
}
</script>

<style scoped>
.gantt { border: 1px solid var(--odf-rule-soft);
         border-radius: 8px; padding: 10px 12px 6px;
         background: var(--odf-surface); }
.axis { position: relative; height: 18px; margin-left: 200px;
        margin-right: 70px; border-bottom: 1px solid var(--odf-rule-soft); }
.tick { position: absolute; transform: translateX(-50%); font-size: var(--text-xs);
        color: var(--odf-muted); top: 0; }
.row { display: flex; align-items: center; gap: 8px; height: 26px;
       cursor: pointer; }
.row:hover .row-label { color: var(--odf-accent); }
.row-label { width: 192px; flex: none; font-size: var(--text-xs);
             overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
             color: var(--odf-ink); }
.track { position: relative; flex: 1; height: 12px;
         background: var(--odf-canvas); border-radius: 6px; }
.bar { position: absolute; top: 0; height: 12px; border-radius: 6px;
       background: var(--odf-muted); min-width: 3px; }
.bar.success { background: var(--odf-green); }
.bar.failed { background: var(--odf-red); }
.bar.running { background: var(--odf-amber); }
.bar.queued { background: var(--odf-accent); }
.row-state { width: 62px; flex: none; font-size: var(--text-xs);
             color: var(--odf-muted); }
.empty { padding: 12px; font-size: var(--text-xs); color: var(--odf-muted); }
</style>
