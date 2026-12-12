import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { canAccess, homeRouteName } from './access'
import { i18n } from '@/i18n'
import { brandingName } from '@/branding'

declare module 'vue-router' {
  interface RouteMeta {
    /** Page title used by the topbar, the document title and the sidebar. */
    title?: string
    /** Which chrome wraps the page. */
    layout?: 'app' | 'auth'
    /** Reachable without a session. */
    public?: boolean
    /** Roles allowed to open the page. Empty/undefined means every authenticated user. */
    roles?: string[]
    /** Show in the sidebar navigation. */
    nav?: { group: string; order: number; icon: string }
  }
}

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/pages/Login.vue'),
    meta: { title: 'nav.items.login', layout: 'auth', public: true },
  },
  {
    path: '/',
    name: 'dashboard',
    component: () => import('@/pages/Dashboard.vue'),
    meta: {
      title: 'nav.items.dashboard',
      layout: 'app',
      nav: { group: 'nav.groups.overview', order: 10, icon: 'LayoutDashboard' },
    },
  },
  {
    path: '/workcenters',
    name: 'workcenters',
    component: () => import('@/pages/user/WorkcentersWorkstationsManagement.vue'),
    meta: {
      title: 'nav.items.workcenters',
      layout: 'app',
      roles: ['Admin', 'Production Manager'],
      nav: { group: 'nav.groups.operations', order: 20, icon: 'Factory' },
    },
  },
  {
    path: '/machines',
    name: 'machines',
    component: () => import('@/pages/user/MachinesManagement.vue'),
    meta: {
      title: 'nav.items.machines',
      layout: 'app',
      roles: ['Admin', 'Production Manager', 'Supervisor'],
      nav: { group: 'nav.groups.operations', order: 26, icon: 'Cog' },
    },
  },
  {
    path: '/production',
    name: 'production',
    component: () => import('@/pages/user/Production.vue'),
    meta: {
      title: 'nav.items.production',
      layout: 'app',
      roles: ['Admin', 'Production Planner', 'Production Manager', 'Supervisor'],
      nav: { group: 'nav.groups.operations', order: 30, icon: 'Workflow' },
    },
  },
  {
    path: '/workorders',
    name: 'workorders',
    component: () => import('@/pages/user/Workorders.vue'),
    meta: {
      title: 'nav.items.workorders',
      layout: 'app',
      roles: [
        'Admin',
        'Production Manager',
        'Production Planner',
        'Supervisor',
        'Operator',
      ],
      nav: { group: 'nav.groups.operations', order: 40, icon: 'ClipboardList' },
    },
  },
  {
    path: '/execution',
    name: 'execution',
    component: () => import('@/pages/user/ProductionExecution.vue'),
    meta: {
      title: 'nav.items.execution',
      layout: 'app',
      roles: [
        'Admin',
        'Production Manager',
        'Production Planner',
        'Supervisor',
        'Operator',
      ],
      nav: { group: 'nav.groups.operations', order: 45, icon: 'Timer' },
    },
  },
  {
    path: '/inventory',
    name: 'inventory',
    component: () => import('@/pages/user/Inventory.vue'),
    meta: {
      title: 'nav.items.inventory',
      layout: 'app',
      roles: [
        'Admin',
        'Production Manager',
        'Production Planner',
        'Supervisor',
        'Operator',
      ],
      nav: { group: 'nav.groups.operations', order: 48, icon: 'Boxes' },
    },
  },
  {
    path: '/quality',
    name: 'quality',
    component: () => import('@/pages/user/QualityManagement.vue'),
    meta: {
      title: 'nav.items.quality',
      layout: 'app',
      roles: [
        'Admin',
        'Quality Control Manager',
        'Quality Control Inspector',
        'Production Manager',
        'Supervisor',
        'Operator',
      ],
      nav: { group: 'nav.groups.quality', order: 50, icon: 'ShieldCheck' },
    },
  },
  {
    path: '/reports',
    name: 'reports',
    component: () => import('@/pages/user/Reports.vue'),
    meta: {
      title: 'nav.items.reports',
      layout: 'app',
      roles: [
        'Admin',
        'Quality Control Manager',
        'Quality Control Inspector',
        'Production Manager',
        'Production Planner',
        'Supervisor',
      ],
      nav: { group: 'nav.groups.quality', order: 60, icon: 'ChartColumn' },
    },
  },
  {
    path: '/admin',
    name: 'admin',
    component: () => import('@/pages/admin/SystemAdministration.vue'),
    meta: {
      title: 'nav.items.admin',
      layout: 'app',
      roles: ['Admin'],
      nav: { group: 'nav.groups.system', order: 70, icon: 'Settings2' },
    },
  },

  /* Compatibility redirects for previously shared links. */
  { path: '/home', redirect: { name: 'dashboard' } },
  { path: '/dashboard', redirect: { name: 'dashboard' } },

  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/pages/NotFound.vue'),
    meta: { title: 'nav.items.notFound', layout: 'auth', public: true },
  },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior(_to, _from, savedPosition) {
    return savedPosition ?? { top: 0 }
  },
})

router.beforeEach((to) => {
  const { isAuthenticated, user } = useUserStore()
  const role = user?.role ?? null

  if (to.meta.public) {
    if (to.name === 'login' && isAuthenticated) {
      return { name: homeRouteName(role) }
    }
    return true
  }

  if (!isAuthenticated) {
    return { name: 'login', query: to.fullPath === '/' ? {} : { redirect: to.fullPath } }
  }

  if (!canAccess(role, to.meta.roles)) {
    return { name: homeRouteName(role) }
  }

  return true
})

/** Keeps the browser tab title in sync with the active route, language and brand. */
export function syncDocumentTitle(to = router.currentRoute.value) {
  const key = to.meta.title
  const name = brandingName()
  document.title = key
    ? i18n.global.t('app.documentTitle', { page: i18n.global.t(key), name })
    : name
}

router.afterEach((to) => {
  syncDocumentTitle(to)
})

export default router

