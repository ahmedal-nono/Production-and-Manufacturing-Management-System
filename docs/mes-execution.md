# MES execution — phases 0–4

This document describes the manufacturing execution layer added on top of the
existing planning modules. Everything runs inside FPMS; there is no external ERP
integration, and inventory/material data stays in the local database.

## Scope

- **Phase 0 — roles and governance:** role-aware routing, a real assignee list,
  separation of quality sign-off from production management, and shop-floor
  write permissions.
- **Phase 1 — execution cycle:** production order stages, shift-based output
  logging, downtime capture, job-card execution, gated quality inspection, and
  rescheduling that moves both the order and its open work orders.
- **Phase 2 — capacity and performance:** shift-level capacity against planned
  stage windows, plus OEE, availability and downtime reporting.
- **Phase 3 — inventory and materials:** warehouses, materials, stock balances,
  immutable receipt/issue/return/adjustment movements, reorder-point alerts and
  per-order material requirements fed by the product BOM.

## Data model

| Model | Purpose |
| --- | --- |
| `workflow.Shift` | Plant shift definition (`name`, `name_ar`, `start_time`, `end_time`, `sequence`, `is_active`). Overnight shifts are supported; `duration_minutes` wraps past midnight. |
| `workflow.ProductionOrderStage` | Per-order execution of a workflow stage: planned/actual start and end, status, progress, assigned work center, inspection checkpoints. |
| `workflow.ProductionLog` | Actual output for a date + shift + line: good / scrapped / reworked quantities, operator, optional order, work order and stage. |
| `workflow.DowntimeEvent` | Downtime window per line/order/work order with reason, start/end and notes. |
| `work_instructions.WorkOrder` | Gains `quantity_completed`, `quantity_scrapped`, `quantity_reworked`, `released_at`, `started_at`, `completed_at` and lifecycle statuses. |
| `work_instructions.JobCard` | Gains `operator`, planned/actual timestamps, `quantity_completed` and status transitions. |
| `quality_control.Inspection` | Gains `approved_by` / `approved_at`; decisions are `pending → approve / reject / rework`. |
| `quality_control.ReworkRequest` | Statuses are `pending, in_progress, completed, approved, rejected`. |
| `inventory.Warehouse` | Stock location (`code`, bilingual name/location, `is_active`). |
| `inventory.Material` | Item master: category (`raw`, `component`, `packaging`, `consumable`), unit, unit cost, reorder point, safety stock. |
| `inventory.StockBalance` | On-hand quantity per material + warehouse, recalculated by every movement. |
| `inventory.StockMovement` | Immutable receipt / issue / return / adjustment, optionally linked to a production order and stage execution. |
| `inventory.OrderMaterial` | Required vs. issued quantity per production order and material; `issued_quantity` is derived from linked issue minus return movements. |
| `workflow.Component.material` | Optional link from a BOM component to an inventory material, enabling BOM explosion into order requirements. |

Three standard shifts (Day 06:00–14:00, Evening 14:00–22:00, Night 22:00–06:00)
are created by the `workflow/0011_seed_default_shifts` data migration. Existing
shifts are never overwritten; the migration is idempotent.

## Execution rules

1. **Output comes from logs.** `ProductionLog` is the single source of actual
   quantities. `ProductionOrder.recalculate_execution()` and
   `WorkOrder.recalculate_from_logs()` roll shift logs up into the order and
   work-order headers. Card status alone never increments produced quantity.
2. **Stage progress drives the order.** When every stage execution is
   `Completed`, the order becomes `Completed` and its actual end is stamped.
   Starting a stage moves the order to `In Progress`; `hold` / `resume` actions
   pause and continue it.
3. **Job-card generation.** `POST /api/work_orders/{id}/generate_job_cards/`
   first uses the linked production order's stages (name, work center, planned
   window). Without an order it falls back to the work instruction's
   `task_steps`, preserving legacy behaviour.
4. **Quality is gated.** An inspection is created as `pending`. Checklist items
   and measurements are recorded with `PATCH`, then a final decision is applied.
   Approval requires every checklist item answered and an inspected quantity;
   sample size and defect quantity cannot exceed the inspected quantity. Only
   quality roles may approve or reject.
5. **Rescheduling is one operation.** `POST /api/rescheduling/` validates the
   new window, records the reason, updates the order dates through
   `ProductionOrderSerializer`, and shifts `due_date` of open (non-closed) work
   orders plus planned stage windows.
6. **Movements are the ledger.** `StockMovement` rows cannot be edited
   (`PUT`/`PATCH` are rejected). Deleting a movement reverses its effect on the
   balance, and a balance can never go negative. `receipt`, `issue` and
   `return` require a positive quantity; `adjustment` accepts a negative one to
   write stock down.
7. **Requirements follow the BOM.** `POST /api/inventory/requirements/generate/`
   explodes the product BOM into `OrderMaterial` rows (`component.quantity ×
   order.quantity`) for components linked to a material. Re-running it updates
   required quantities without losing issues.
8. **Issues update requirements.** Issuing from a requirement creates an
   `issue` movement for the order (optionally tied to a stage) and recalculates
   `issued_quantity`; returning stock reverses it. Low-stock flags compare
   total on-hand against the material reorder point.

## Permissions

Read access is available to any authenticated user. Writes require one of the
listed roles (the `admin` role and superusers always pass).

| Area | Write roles |
| --- | --- |
| Production order, stages, shifts, rescheduling, planning masters | `admin`, `production_manager`, `production_planner` |
| Production order execution (`sync_stages`, `hold`, `resume`) | `admin`, `production_manager`, `production_planner`, `supervisor` |
| Production logs, downtime events | `admin`, `production_manager`, `production_planner`, `supervisor`, `operator` (operators may only log their own output) |
| Work orders | `admin`, `production_manager`, `production_planner`, `supervisor` |
| Job cards | `admin`, `production_manager`, `supervisor`, `operator` (operators are limited to their own or unassigned cards) |
| Inspections, checklists, rework | `admin`, `quality_control_manager`, `quality_control_inspector` |
| Inventory masters (warehouses, materials), requirements | `admin`, `production_manager`, `production_planner`, `supervisor` |
| Stock movements (receipt / issue / return / adjustment) | `admin`, `production_manager`, `production_planner`, `supervisor`, `operator` |
| Deleting a stock movement | `admin`, `production_manager`, `supervisor` (operators can only record) |

## API additions

| Endpoint | Notes |
| --- | --- |
| `/api/shifts/` | Shift CRUD; `?is_active=true` filter. |
| `/api/production-order-stages/` | Stage execution CRUD; filter by `production_order`, `status`, `assigned_work_center`. |
| `/api/production-logs/` | Output logging; filter by `date`, `shift`, `production_line`, `production_order`, `work_order`, and `from` / `to` date range. |
| `/api/downtime-events/` | Downtime capture; filter by line, order, work order, reason. |
| `/api/production-orders/{id}/sync_stages/` | Rebuild stage executions from the product workflow. |
| `/api/production-orders/{id}/hold/` · `resume/` | Pause and resume execution. |
| `/api/work_orders/{id}/release/` | Release a pending/held work order (requires a line). |
| `/api/work_orders/{id}/generate_job_cards/` | Generate or top up job cards. |
| `/api/assignees/` | Lightweight user list (`id`, `full_name`, `email`, `role`) for assignment pickers. |
| `/api/reports/production/kpi/` | Output, scrap, first-pass yield and downtime KPIs per line for a date range (`?from=&to=`). |
| `/api/inventory/warehouses/` | Warehouse CRUD. |
| `/api/inventory/materials/` | Material CRUD with derived `on_hand` / `is_low_stock`; `?low_stock=true` and `?category=` filters. |
| `/api/inventory/stock-balances/` | On-hand per material/warehouse; filters `material`, `warehouse`, `low_stock`. |
| `/api/inventory/stock-movements/` | List / create / delete only (no updates); filters `material`, `warehouse`, `movement_type`, `production_order`, `stage_execution`. |
| `/api/inventory/requirements/` | Order material requirements; filters `production_order`, `shortages=true`. |
| `/api/inventory/requirements/generate/` | Explode the product BOM into requirements for a production order. |
| `/api/inventory/requirements/{id}/issue/` | Issue stock against a requirement (warehouse, quantity, optional stage). |
| `/api/inventory/requirements/{id}/return/` | Return issued stock to a warehouse; reduces the issued quantity. |
| `/api/inventory/transfers/` | Move stock between warehouses as a linked issue + receipt pair. |
| `/api/inventory/stocktakes/` | Post a counted quantity and adjust the balance by the difference. |
| `/api/inventory/summary/` | Stock value, material/warehouse counts, low-stock count and open shortages. |

## UI

- `/execution` — **Shop-floor execution** page (Admin, Production Manager,
  Production Planner, Supervisor, Operator): stage progress, shift output entry,
  downtime entry and recent logs.
- `/workorders` — status badge, inline status update and job-card generation in
  the work-order view.
- `/quality` — inspections tab for quality roles, with the measurements section
  and the pending → decision lifecycle.
- `/inventory` — **Inventory** page (Admin, Production Manager, Production
  Planner, Supervisor, Operator): stock balances with reorder alerts, movement
  ledger and entry form, material and warehouse management, and order material
  requirements with BOM explosion and issuing.
- `/execution` also shows material consumption for the selected order: required
  vs. issued quantities per material and a per-stage breakdown of issued stock.
- Assignment pickers use `/api/assignees/`; the placeholder employee store was
  removed.

All new screens reuse the existing design tokens, support RTL/LTR and the
320–1536 px range, and honour the per-user language preference.

## Capacity and performance (phase 2)

### Shift capacity

`GET /api/production-lines/{id}/capacity/?from=YYYY-MM-DD&to=YYYY-MM-DD`
(default 7 days, maximum 90) returns the planned load of a line per day and
shift:

* Load is the overlap between each active shift's window and the planned
  windows of open stage executions (`Pending`, `In Progress`, `On Hold`).
* Each row carries planned/available minutes, capacity and planned units,
  `load_percent`, `overloaded` and the number of contributing stages.
* Overnight shifts are handled by wrapping the window past midnight.
* The summary aggregates planned/available hours, total load and the number of
  overloaded shifts.

The UI lives in **Production → Capacity** (`/production?tab=capacity`): line and
date filters, summary cards, and per-day cards with load bars and overload
badges.

### OEE and downtime

`GET /api/reports/production/kpi/` now also accepts `from` / `to` and reports
`planned_minutes` (active shift minutes × days), `availability_planned`
(planned time minus downtime) and `downtime_rate` alongside the existing
run-time availability, performance, quality and OEE figures.

`GET /api/reports/downtime/?days=30` (or `from` / `to`, optional
`production_line`) groups downtime minutes by reason and by line, with event
counts, shares and open events.

The UI lives in **Reports → Performance** (`/reports?tab=performance`): OEE and
availability cards, per-line output/quality table (cards on small screens), and
a downtime-by-reason breakdown.

## Inventory and materials (phase 3)

The `inventory` app owns every material and stock figure inside FPMS. There is
no external ERP sync.

### Stock rules

* A movement is posted once and never edited; correcting a mistake means
  deleting it (the balance is reversed) and recording a new one.
* Balances are per material + warehouse and can never go negative. An issue
  larger than the available quantity is rejected with a clear message.
* `receipt`, `issue` and `return` require a positive quantity. `adjustment`
  accepts a negative quantity to write stock down.
* A material is **low stock** when its total on-hand (all warehouses) is at or
  below its reorder point; a reorder point of `0` disables the alert.
* Stock value is on-hand × unit cost, summarised on the inventory page.
* Issuing above the remaining requirement is blocked by default. An explicit
  `allow_over_issue=true` is accepted only for `admin`, `production_manager`
  and `supervisor`; the UI asks those roles to confirm before sending it.
* A warehouse transfer creates one `issue` and one `receipt` that share a
  `transfer_group` UUID. Deleting either leg deletes and reverses both.
* A stocktake compares the counted quantity with the system balance and posts
  the difference as a single `adjustment` movement (`COUNT-YYYYMMDD`). A zero
  difference posts nothing.
* Recording a movement needs `admin`, `production_manager`,
  `production_planner`, `supervisor` or `operator`; deleting one is limited to
  `admin`, `production_manager` and `supervisor`. The UI hides the delete
  column for the other roles.

### Requirements and consumption

* `Component.material` links a BOM line to an inventory material. The link is
  chosen in the BOM editor (Production → BOMs) as **Stock material**, and is
  kept on every save. BOM explosion creates `OrderMaterial` rows with
  `required = component.quantity × order.quantity`; components without a stock
  link are skipped.
* Issuing from the requirements tab creates an `issue` movement tied to the
  order (and optionally to a stage execution), then recalculates issued and
  remaining quantities. Returns reverse it.
* The **Order materials** tab lists requirements with progress bars, highlights
  shortages, and disables issuing once a line is complete.
* The execution page shows the same requirements for the selected order, plus
  net issued quantities grouped by stage so shop-floor users can see what each
  stage consumed.

### UI

`/inventory` has five tabs — **Stock**, **Movements**, **Materials**,
**Warehouses** and **Order materials** — with summary cards (stock value,
materials, low stock, open shortages), search/filters, responsive tables and
mobile cards. The Stock tab offers **Transfer** (between warehouses) and a
per-row **Count** (stocktake) action. Order materials supports **Issue** and
**Return**, and asks for confirmation before an authorised over-issue. The
execution page links directly to the order's requirements.

### Pagination and filtering

Stock balances, movements, materials and warehouses use the shared
`composables/usePaginatedList.ts` and `ui/Pagination.vue`. Filters (search,
category, warehouse, movement type, low stock, production order) are sent to
the API; the composable debounces input by 300 ms, cancels stale requests and
returns to page 1 whenever a filter changes. Pages request 25 rows by default
(25/50/100 selectable) and are rendered with a "Showing X–Y of Z" counter that
matches the API `count`. The API opts into pagination only when `page` or
`page_size` is sent, so older callers still receive a plain list. The **Order
materials** tab stays scoped to the selected order and is not paginated.

## Production readiness (phase 4)

Phase 4 turns the development setup into something that can be deployed and
monitored. The full runbook — environment matrix, MySQL, backups, HTTPS and CI
— lives in [`operations.md`](operations.md); the essentials:

* `DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` and
  `CORS_ALLOWED_ORIGINS` come from the environment (`.env` is git-ignored). With
  `DEBUG=False`, startup fails unless a non-default `SECRET_KEY` and a host list
  are provided. Cross-origin access is never wildcard: development allows the
  Vite origin, production must list explicit origins (empty means same-origin).
* `HTTPS=1` enables SSL redirect, secure session/CSRF cookies and one-year HSTS;
  `USE_X_FORWARDED_PROTO=1` trusts `X-Forwarded-Proto` only behind a proxy that
  overwrites it.
* `python manage.py seed_base` creates the `MAIN` warehouse idempotently, and
  `--demo` adds two materials with opening stock, a BOM, a routing, a production
  line and the `PO-DEMO-0001` order. Running it twice never duplicates rows or
  stock.
* `GET /health/` (also `/health`) is a public readiness probe that answers
  `{"status": "ok", "database": "ok"}` or `503` when the database is
  unreachable.
* `.github/workflows/ci.yml` runs the Django checks, migration check and test
  suite on SQLite, plus `npm ci`, `npm run type-check` and `npm run build` for
  the client, on every push and pull request to `main`.

## Feed mill demo data

`seed_feed_demo` loads a complete feed-mill scenario without touching the
baseline seed. It creates three warehouses (raw materials, additives,
packaging), seven work centres, three production lines, nineteen materials,
ten finished feeds with approved BOMs and routings, and a month of production:
three orders per day, two shift logs per order, work orders, job cards,
quality inspections (with two rework lots), downtime events and the matching
receipts, issues, returns and month-end count adjustments.

```powershell
.venv\Scripts\python.exe manage.py seed_feed_demo --days 30
.venv\Scripts\python.exe manage.py seed_feed_demo --days 30 --end-date 2026-12-01
.venv\Scripts\python.exe manage.py seed_feed_demo --days 30 --reset
```

The command is all-or-nothing and refuses to run twice unless `--reset` is
passed. Every row it owns carries an `FF-` prefix, so `--reset` removes only
the feed demo and leaves other data intact. The seven role users are reused
when present and created at `*@fpms.local` (password `fpms1234`) otherwise.
A 30-day run produces roughly 33,000 planned tonnes, 175 shift logs and 1,300
stock movements on SQLite/MySQL in a few minutes.

## Verification

```powershell
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.venv\Scripts\python.exe manage.py test          # 137 tests
cd FPMS\client
npm run build                                    # type-check + production build
```
