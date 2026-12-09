# Frontend

The console is a Vue 3 single-page application built with Vite and served by
the FastAPI process at `/ui/`.

## Development

```bash
npm ci
npm run dev
```

The dev server proxies API calls to `http://127.0.0.1:18080`. Start the backend
first (see the root README).

## Build

```bash
npm run build
```

The build is written to `../impl/odf/static` and is served by the API. Use
`npm run preview` to inspect a production build locally.

## Browser tests

Playwright starts a disposable backend from `../scripts/e2e_server.py`.

```bash
npx playwright install chromium
npm run test:e2e
```

The acceptance suite uses an external acceptance environment and is run only
when `playwright.acceptance.config.js` points at one.

## Console quality gates

```bash
npm run check:layout   # static shell and token contract
npm run check:ui       # font sizes and shared tokens
npm run test:layout    # layout rule unit tests
npm run test:visual    # deterministic screenshot baselines
npm run audit:layout   # runtime composition, overflow, a11y and axe audit
```

## Structure

- `src/views/` — routed pages (datasources, catalog, pipelines, APIs, models,
  dashboards, apps, operations, governance, workspace).
- `src/studio/` — shared editors and runtime shells.
- `src/components/ui/` — shared page primitives, pager, code editor and tags.
- `src/components/shell/` — page, list, studio, run and administration shells.
- `src/composables/` — shared list, history and canvas state.
- `src/styles.css` — the design tokens, Element Plus overrides and shared
  layout grammar.
- `audit/` — route manifest, static rules, runtime audit and visual baselines.
- `e2e/` — Playwright specs.
