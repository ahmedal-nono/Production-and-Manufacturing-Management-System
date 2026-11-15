import type { Component } from 'vue'
import {
  ChartColumn,
  Circle,
  ClipboardList,
  Factory,
  LayoutDashboard,
  Settings2,
  ShieldCheck,
  Workflow,
} from '@lucide/vue'

/** Icons referenced by `meta.nav.icon` in the router. */
const registry: Record<string, Component> = {
  LayoutDashboard,
  Factory,
  Workflow,
  ClipboardList,
  ShieldCheck,
  ChartColumn,
  Settings2,
}

export function navIcon(name: string): Component {
  return registry[name] ?? Circle
}
