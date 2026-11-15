import type { Component } from 'vue'

export interface TabItem {
  label: string
  value?: string
  to?: string | { name: string }
  icon?: Component
}
