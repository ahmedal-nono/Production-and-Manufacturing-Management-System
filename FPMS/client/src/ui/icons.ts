import type { Component } from 'vue'
import {
  Boxes,
  ChartColumn,
  Circle,
  ClipboardList,
  Cog,
  Factory,
  LayoutDashboard,
  Settings2,
  ShieldCheck,
  Timer,
  Workflow,
} from '@lucide/vue'

/** Icons referenced by `meta.nav.icon` in the router. */
const registry: Record<string, Component> = {
  LayoutDashboard,
  Factory,
  Cog,
  Workflow,
  ClipboardList,
  ShieldCheck,
  ChartColumn,
  Settings2,
  Timer,
  Boxes,
}

export function navIcon(name: string): Component {
  return registry[name] ?? Circle
}
