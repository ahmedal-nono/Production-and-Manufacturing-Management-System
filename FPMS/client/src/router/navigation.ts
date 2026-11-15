import router from '@/router'

export interface NavItem {
  name: string
  path: string
  label: string
  icon: string
  group: string
  order: number
}

export interface NavGroup {
  label: string
  items: NavItem[]
}

/**
 * Builds the sidebar from the router itself so role rules live in exactly one place
 * (`meta.roles` on each route).
 */
export function navItemsForRole(role?: string | null): NavItem[] {
  return router
    .getRoutes()
    .filter((route) => route.meta.nav && typeof route.name === 'string')
    .filter((route) => {
      const roles = route.meta.roles
      if (!roles || roles.length === 0) return true
      return Boolean(role && roles.includes(role))
    })
    .map((route) => ({
      name: String(route.name),
      path: route.path,
      label: route.meta.title ?? String(route.name),
      icon: route.meta.nav?.icon ?? 'Circle',
      group: route.meta.nav?.group ?? 'General',
      order: route.meta.nav?.order ?? 999,
    }))
    .sort((a, b) => a.order - b.order)
}

export function groupNavItems(items: NavItem[]): NavGroup[] {
  const groups = new Map<string, NavItem[]>()
  for (const item of items) {
    const list = groups.get(item.group) ?? []
    list.push(item)
    groups.set(item.group, list)
  }
  return [...groups.entries()].map(([label, groupItems]) => ({ label, items: groupItems }))
}
