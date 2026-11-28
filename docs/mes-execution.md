# MES execution — phases 0 & 1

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

## UI

- `/execution` — **Shop-floor execution** page (Admin, Production Manager,
  Production Planner, Supervisor, Operator): stage progress, shift output entry,
  downtime entry and recent logs.
- `/workorders` — status badge, inline status update and job-card generation in
  the work-order view.
- `/quality` — inspections tab for quality roles, with the measurements section
  and the pending → decision lifecycle.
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

## Verification

```powershell
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py test          # 101 tests
cd FPMS\client
npm run build                                    # type-check + production build
```
