/**
 * Single source of truth for the landing page of each role.
 * Keep in sync with `meta.roles` in the router.
 */
export const roleHomes: Record<string, string> = {
  Admin: 'dashboard',
  'Production Manager': 'workcenters',
  'Production Planner': 'production',
  'Quality Control Manager': 'quality',
  'Quality Control Inspector': 'reports',
  Operator: 'quality',
}

export function homeRouteName(role?: string | null): string {
  if (role && roleHomes[role]) return roleHomes[role]
  return 'dashboard'
}

export function canAccess(role: string | null | undefined, roles?: string[]): boolean {
  if (!roles || roles.length === 0) return true
  return Boolean(role && roles.includes(role))
}
