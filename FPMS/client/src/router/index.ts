import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { canAccess, homeRouteName } from './access'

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
    meta: { title: 'Sign in', layout: 'auth', public: true },
  },
  {
    path: '/',
    name: 'dashboard',
    component: () => import('@/pages/Dashboard.vue'),
    meta: {
      title: 'Dashboard',
      layout: 'app',
      nav: { group: 'Overview', order: 10, icon: 'LayoutDashboard' },
    },
  },
  {
    path: '/workcenters',
    name: 'workcenters',
    component: () => import('@/pages/user/WorkcentersWorkstationsManagement.vue'),
    meta: {
      title: 'Workcenters',
      layout: 'app',
      roles: ['Production Manager'],
      nav: { group: 'Operations', order: 20, icon: 'Factory' },
    },
  },
  {
    path: '/production',
    name: 'production',
    component: () => import('@/pages/user/Production.vue'),
    meta: {
      title: 'Production',
      layout: 'app',
      roles: ['Production Planner', 'Production Manager'],
      nav: { group: 'Operations', order: 30, icon: 'Workflow' },
    },
  },
  {
    path: '/workorders',
    name: 'workorders',
    component: () => import('@/pages/user/Workorders.vue'),
    meta: {
      title: 'Workorders',
      layout: 'app',
      roles: ['Production Manager'],
      nav: { group: 'Operations', order: 40, icon: 'ClipboardList' },
    },
  },
  {
    path: '/quality',
    name: 'quality',
    component: () => import('@/pages/user/QualityManagement.vue'),
    meta: {
      title: 'Quality',
      layout: 'app',
      roles: ['Quality Control Manager', 'Production Manager', 'Operator'],
      nav: { group: 'Quality', order: 50, icon: 'ShieldCheck' },
    },
  },
  {
    path: '/reports',
    name: 'reports',
    component: () => import('@/pages/user/Reports.vue'),
    meta: {
      title: 'Reports',
      layout: 'app',
      roles: ['Quality Control Manager', 'Quality Control Inspector', 'Production Manager'],
      nav: { group: 'Quality', order: 60, icon: 'ChartColumn' },
    },
  },
  {
    path: '/admin',
    name: 'admin',
    component: () => import('@/pages/admin/SystemAdministration.vue'),
    meta: {
      title: 'Administration',
      layout: 'app',
      roles: ['Admin'],
      nav: { group: 'System', order: 70, icon: 'Settings2' },
    },
  },

  /* Compatibility redirects for previously shared links. */
  { path: '/home', redirect: { name: 'dashboard' } },
  { path: '/dashboard', redirect: { name: 'dashboard' } },

  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/pages/NotFound.vue'),
    meta: { title: 'Page not found', layout: 'auth', public: true },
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

router.afterEach((to) => {
  const base = 'FPMS'
  document.title = to.meta.title ? `${to.meta.title} · ${base}` : base
})

export default router
