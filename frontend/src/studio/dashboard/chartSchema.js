const CHART_TYPES = ["card", "line", "bar", "area", "pie", "map"];
const AXIS_TYPES = ["line", "bar", "area"];
const DIMENSION_TYPES = ["line", "bar", "area", "pie", "map"];

function styleFields(type) {
  const fields = [
    { kind: "select", key: "format.palette", label: "dedit.palette",
      options: "palettes", clearable: true,
      placeholder: "dedit.paletteDefault" },
    { kind: "select", key: "format.numberFormat",
      label: "dedit.numberFormat", options: "numberFormats" },
  ];
  if (type !== "card") {
    fields.push(
      { kind: "switch", key: "format.legend", label: "dedit.legend" },
      { kind: "switch", key: "format.labels", label: "dedit.labels" });
  }
  if (AXIS_TYPES.includes(type)) {
    fields.push(
      { kind: "switch", key: "format.smooth", label: "dedit.smooth" },
      { kind: "text", key: "format.xTitle", label: "dedit.xTitle" },
      { kind: "text", key: "format.yTitle", label: "dedit.yTitle" });
  }
  return fields;
}

export function chartSections(type) {
  const sections = [{
    key: "basic",
    fields: [{ kind: "text", key: "title", label: "dedit.title" }],
  }];

  if (type !== "text") {
    const behaviour = [{ kind: "filters" }];
    if (DIMENSION_TYPES.includes(type) || type === "table") {
      behaviour.push({ kind: "emit" });
    }
    behaviour.push({ kind: "interaction" });
    sections.push({ key: "behaviour", fields: behaviour });
  }

  if (CHART_TYPES.includes(type) || type === "pivot") {
    const fields = [{
      kind: "select", key: "metric_id", label: "dedit.metric",
      options: "metrics", valueKey: "id", labelKey: "name",
      filterable: true, clearable: true, change: "metric",
    }];
    if (DIMENSION_TYPES.includes(type)) {
      fields.push({
        kind: "select", key: "dimension", label: "dedit.dimension",
        options: "dims", filterable: true, change: "dimension",
      });
    }
    if (type === "pivot") {
      fields.push(
        { kind: "select", key: "row_dimension", label: "dedit.rowDimension",
          options: "dims", filterable: true },
        { kind: "select", key: "column_dimension",
          label: "dedit.columnDimension", options: "dims",
          filterable: true });
    }
    fields.push({
      kind: "select", key: "value_column", label: "dedit.valueColumn",
      options: "values", filterable: true, clearable: true,
    });
    if (type === "map") {
      fields.push(
        { kind: "map-upload" },
        { kind: "text", key: "name_property",
          label: "dedit.mapNameProperty", placeholder: "name" });
    }
    sections.push({ key: "data", fields });
  } else if (type === "table") {
    sections.push({ key: "data", fields: [
      { kind: "select", key: "dataset_id", label: "dedit.dataset",
        options: "datasets", valueKey: "id", labelKey: "name",
        filterable: true, clearable: true, change: "dataset" },
      { kind: "select", key: "metric_id", label: "dedit.metric",
        options: "metrics", valueKey: "id", labelKey: "name",
        filterable: true, clearable: true, change: "table-metric" },
      { kind: "number", key: "limit", label: "dedit.rowCount",
        min: 1, max: 10000 },
      { kind: "select", key: "drill_dimension",
        label: "dedit.drillDimension", options: "dims",
        filterable: true, clearable: true, when: "metric_id" },
    ] });
  } else if (type === "text") {
    sections.push({ key: "data", fields: [
      { kind: "textarea", key: "text", label: "dedit.text", rows: 4 },
    ] });
  }

  if (CHART_TYPES.includes(type)) {
    sections.push({
      key: "style", divider: "dedit.style",
      fields: styleFields(type),
    });
  }

  sections.push({ key: "layout", fields: [{ kind: "layout" }] });
  return sections;
}

export const PALETTE_OPTIONS = [
  { value: "blue", label: "dedit.paletteBlue" },
  { value: "green", label: "dedit.paletteGreen" },
  { value: "warm", label: "dedit.paletteWarm" },
  { value: "mono", label: "dedit.paletteMono" },
];

export const NUMBER_FORMAT_OPTIONS = [
  { value: "auto", label: "dedit.fmtAuto" },
  { value: "number", label: "dedit.fmtNumber" },
  { value: "percent", label: "dedit.fmtPercent" },
  { value: "compact", label: "dedit.fmtCompact" },
];
