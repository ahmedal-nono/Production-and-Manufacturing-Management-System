"""Endpoint catalogue for the FPMS load tests.

Every path was taken from the real Vue client or from the DRF routers, so the
load mirrors what the application actually calls. Groups keep the report
readable and let a scenario focus on one area (quality, reports, ...).

Path placeholders:
    {user_id}   filled from the token row
"""

ALL_ROLES = (
    "admin",
    "production_manager",
    "production_planner",
    "supervisor",
    "operator",
    "quality_control_manager",
    "quality_control_inspector",
)

# ---------------------------------------------------------------------------
# GET paths per group: (path, weight)
# ---------------------------------------------------------------------------
GROUPS = {
    "public": [
        ("/health", 3),
        ("/api/branding/", 1),
    ],
    "auth": [
        ("/api/admin/users/me/", 1),
    ],
    "notifications": [
        ("/notifications/?user={user_id}", 1),
    ],
    "dashboard": [
        ("/api/reports/production/performance/", 3),
        ("/api/reports/orders/status/", 3),
    ],
    "orders": [
        ("/api/production-orders/", 5),
        ("/api/production-orders/?status=in_progress", 2),
        ("/api/production-orders/?page=1&page_size=25", 3),
        ("/api/production-orders/?search=FF", 2),
        ("/api/production-order-stages/", 3),
        ("/api/production-order-stages/?status=in_progress", 2),
        ("/api/production-lines/", 2),
        ("/api/rescheduling/", 1),
        ("/api/products/", 2),
        ("/api/boms/", 1),
        ("/api/workflows/", 1),
        ("/api/stages/", 1),
    ],
    "execution": [
        ("/api/production-logs/", 4),
        ("/api/production-logs/?page=1&page_size=25", 2),
        ("/api/downtime-events/", 3),
        ("/api/shifts/", 1),
    ],
    "inventory": [
        ("/api/inventory/summary/", 3),
        ("/api/inventory/warehouses/", 2),
        ("/api/inventory/materials/?page=1&page_size=25", 3),
        ("/api/inventory/stock-balances/?page=1&page_size=25", 4),
        ("/api/inventory/stock-balances/?low_stock=1&page=1&page_size=25", 2),
        ("/api/inventory/stock-movements/?page=1&page_size=25", 3),
        ("/api/inventory/requirements/", 2),
    ],
    "quality": [
        ("/api/inspections/", 4),
        ("/api/workorders/", 3),
        ("/api/rework-requests/", 3),
        ("/api/assignees/", 1),
        ("/api/work_orders/", 3),
        ("/api/job_cards/?page=1&page_size=25", 3),
        ("/api/work_instructions/", 2),
    ],
    "workcentre": [
        ("/api/workcentre/workcenters/", 2),
        ("/api/workcentre/workstations/", 2),
        ("/api/workcentre/maintenances/", 2),
        ("/api/workcentre/machines/", 2),
        ("/api/workcentre/machines/summary/", 1),
        ("/api/workcentre/machine-events/", 1),
    ],
    "instructions": [
        ("/api/work_orders/", 3),
        ("/api/job_cards/?page=1&page_size=25", 4),
        ("/api/work_instructions/", 3),
    ],
    "reports": [
        ("/api/reports/production/kpi/?days=30", 3),
        ("/api/reports/downtime/?days=30", 3),
        ("/api/reports/workflow/analysis/", 2),
        ("/api/reports/stages/durations/", 2),
        ("/api/reports/issues/", 2),
        ("/api/reports/reports/", 2),
        ("/api/reports/templates/", 1),
        ("/api/reports/scheduled/", 1),
    ],
    "admin": [
        ("/api/admin/users/", 3),
        ("/api/admin/roles/", 2),
        ("/api/admin/departments/", 2),
        ("/api/admin/settings/", 2),
        ("/api/admin/activity-logs/?page=1&page_size=3", 4),
        ("/api/admin/health-metrics/current/", 3),
        ("/api/admin/rum/summary/?days=7", 2),
        ("/api/admin/jobs/", 2),
        ("/api/admin/backups/", 2),
    ],
}

# Detail pages opened from a list row: {order_id} and friends are real ids
# collected by the bootstrap step.
DETAILS = {
    "orders": [
        ("/api/production-orders/{order_id}/", 4),
    ],
}

# ---------------------------------------------------------------------------
# Which areas each role really uses (intersected with the scenario's groups)
# ---------------------------------------------------------------------------
ROLE_GROUPS = {
    "operator": ["public", "auth", "notifications", "dashboard", "execution",
                 "inventory", "quality", "instructions"],
    "supervisor": ["public", "auth", "notifications", "dashboard", "orders",
                   "execution", "inventory", "quality", "workcentre",
                   "instructions", "reports"],
    "production_planner": ["public", "auth", "notifications", "dashboard",
                           "orders", "execution", "inventory", "reports"],
    "production_manager": ["public", "auth", "notifications", "dashboard",
                           "orders", "execution", "inventory", "quality",
                           "workcentre", "instructions", "reports"],
    "quality_control_inspector": ["public", "auth", "notifications",
                                  "dashboard", "orders", "execution",
                                  "quality", "reports"],
    "quality_control_manager": ["public", "auth", "notifications",
                                "dashboard", "orders", "quality", "reports"],
    "admin": ["public", "auth", "notifications", "dashboard", "orders",
              "execution", "inventory", "quality", "workcentre",
              "instructions", "reports", "admin"],
}

# ---------------------------------------------------------------------------
# Bootstrap requests: real ids collected once per virtual user
# ---------------------------------------------------------------------------
BOOTSTRAP = {
    "orders": "/api/production-orders/?page=1&page_size=50",
    "materials": "/api/inventory/materials/?page=1&page_size=10",
    "warehouses": "/api/inventory/warehouses/",
    "stages": "/api/production-order-stages/?page=1&page_size=50",
    "work_orders": "/api/work_orders/?page=1&page_size=5",
    "shifts": "/api/shifts/",
    "lines": "/api/production-lines/",
    "notifications": "/notifications/?user={user_id}",
}

# Which bootstrap keys a virtual user needs (writes only request the extra
# ones, so read-only users stay cheap).
BOOTSTRAP_READ = ("orders", "materials", "warehouses", "notifications")
BOOTSTRAP_WRITE = ("stages", "work_orders", "shifts", "lines")

# ---------------------------------------------------------------------------
# Write permissions (mirrors the DRF permission classes)
# ---------------------------------------------------------------------------
WRITE_ROLES = {
    # SHOP_FLOOR_ROLES in workflow/views.py
    "production_log": {"admin", "production_manager", "production_planner",
                       "supervisor", "operator"},
    "downtime": {"admin", "production_manager", "production_planner",
                 "supervisor", "operator"},
    # StockMovementPermission.record_roles in administration/permissions.py
    "stock_movement": {"admin", "production_manager", "production_planner",
                       "supervisor", "operator"},
    # QUALITY_ROLES in quality_control/views.py
    "inspection": {"admin", "quality_control_manager",
                   "quality_control_inspector"},
    "notification": set(ALL_ROLES),
}


def groups_for_role(role, allowed_groups=None):
    groups = ROLE_GROUPS.get(role, ROLE_GROUPS["operator"])
    if allowed_groups:
        allowed = set(allowed_groups)
        groups = [group for group in groups if group in allowed]
    return groups


def paths_for_groups(groups):
    paths = []
    for group in groups:
        paths.extend(GROUPS.get(group, []))
    return paths


def details_for_groups(groups):
    paths = []
    for group in groups:
        paths.extend(DETAILS.get(group, []))
    return paths


def can_write(role, kind):
    return role in WRITE_ROLES.get(kind, set())


# ---------------------------------------------------------------------------
# Group lookup used by the report
# ---------------------------------------------------------------------------

def _normalize(name):
    text = str(name or "").split(" [")[0].strip()
    if text.upper().startswith("POST "):
        text = text[5:]
    elif text.upper().startswith("PATCH "):
        text = text[6:]
    elif text.upper().startswith("GET "):
        text = text[4:]
    return text.split("?")[0]


def group_for_name(name):
    text = _normalize(name)
    for group, entries in GROUPS.items():
        for path, _weight in entries:
            base = path.split("?")[0].replace("{user_id}", "")
            if text == base or text.startswith(base):
                return group
    for group, entries in DETAILS.items():
        for path, _weight in entries:
            base = path.split("{")[0]
            if text.startswith(base):
                return group
    if text.startswith("/notifications"):
        return "notifications"
    if text.startswith("/health"):
        return "public"
    return "other"


GROUP_LABELS = {
    "public": "العام والفحص الصحي",
    "auth": "الحساب",
    "notifications": "التنبيهات",
    "dashboard": "لوحة المعلومات",
    "orders": "أوامر الإنتاج",
    "execution": "التنفيذ والورديات",
    "inventory": "المخزون",
    "quality": "الجودة وأوامر العمل",
    "workcentre": "مراكز العمل",
    "instructions": "تعليمات العمل",
    "reports": "التقارير",
    "admin": "الإدارة",
    "other": "غير مصنّف",
}
