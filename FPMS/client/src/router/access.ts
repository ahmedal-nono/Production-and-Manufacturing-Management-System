/**
 * Single source of truth for the landing page of each role.
 * Keep in sync with `meta.roles` in the router.
 */
export const roleHomes: Record<string, string> = {
  Admin: 'dashboard',
  'Production Manager': 'production',
  'Production Planner': 'production',
  Supervisor: 'execution',
  'Quality Control Manager': 'quality',
  'Quality Control Inspector': 'quality',
  Operator: 'execution',
}

/** The administrator is never locked out of an operational module. */
export const ADMIN_ROLE = 'Admin'

export function homeRouteName(role?: string | null): string {
  if (role && roleHomes[role]) return roleHomes[role]
  return 'dashboard'
}

export function canAccess(role: string | null | undefined, roles?: string[]): boolean {
  if (!roles || roles.length === 0) return true
  if (role === ADMIN_ROLE) return true
  return Boolean(role && roles.includes(role))
}
