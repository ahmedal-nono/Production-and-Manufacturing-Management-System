/**
 * System-wide identity (company name, logo, palette).
 *
 * This module stays free of router/pinia imports so the router can read the
 * brand name for the document title without a circular dependency.
 */
import { reactive } from 'vue'

import { apiOrigin } from '@/api'
import { currentLocale } from '@/i18n'

export interface Branding {
  company_name: string
  company_name_ar: string
  logo: string | null
  light_primary: string
  light_secondary: string
  dark_primary: string
  dark_secondary: string
  version: number
}

/** The fields an admin can change (everything except the cached logo URL). */
export type BrandingDraft = Omit<Branding, 'logo' | 'version'>

export const DEFAULT_BRANDING: BrandingDraft = {
  company_name: 'FPMS',
  company_name_ar: 'FPMS',
  light_primary: '#c2410c',
  light_secondary: '#1e293b',
  dark_primary: '#fb923c',
  dark_secondary: '#0a101c',
}

export const BRANDING_STORAGE_KEY = 'fpms-branding'

export const HEX_COLOR_RE = /^#[0-9a-f]{6}$/i

export const branding = reactive<Branding>({
  ...DEFAULT_BRANDING,
  logo: null,
  version: 0,
})

export function isHexColor(value: unknown): value is string {
  return typeof value === 'string' && HEX_COLOR_RE.test(value)
}

/** Accepts `#abc`, `abc`, `#AABBCC` and returns `#aabbcc` (or null). */
export function normalizeHex(value: string): string | null {
  const raw = value.trim().replace(/^#/, '')
  if (/^[0-9a-f]{3}$/i.test(raw)) {
    const expanded = raw
      .split('')
      .map((char) => char + char)
      .join('')
    return `#${expanded.toLowerCase()}`
  }
  if (/^[0-9a-f]{6}$/i.test(raw)) return `#${raw.toLowerCase()}`
  return null
}

function clamp(value: number): number {
  return Math.min(255, Math.max(0, Math.round(value)))
}

export function hexToRgb(hex: string): [number, number, number] {
  const value = normalizeHex(hex) ?? DEFAULT_BRANDING.light_primary
  return [
    parseInt(value.slice(1, 3), 16),
    parseInt(value.slice(3, 5), 16),
    parseInt(value.slice(5, 7), 16),
  ]
}

function rgbToHex(red: number, green: number, blue: number): string {
  return `#${[red, green, blue]
    .map((channel) => clamp(channel).toString(16).padStart(2, '0'))
    .join('')}`
}

/** Mixes `amount` (0..1) of `target` into `source`. */
export function mixHex(source: string, target: string, amount: number): string {
  const [r1, g1, b1] = hexToRgb(source)
  const [r2, g2, b2] = hexToRgb(target)
  return rgbToHex(
    r1 + (r2 - r1) * amount,
    g1 + (g2 - g1) * amount,
    b1 + (b2 - b1) * amount,
  )
}

function channelLuminance(channel: number): number {
  const value = channel / 255
  return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4
}

export function relativeLuminance(hex: string): number {
  const [red, green, blue] = hexToRgb(hex)
  return (
    0.2126 * channelLuminance(red) +
    0.7152 * channelLuminance(green) +
    0.0722 * channelLuminance(blue)
  )
}

/** WCAG 2.1 contrast ratio between two opaque colors (1..21). */
export function contrastRatio(foreground: string, background: string): number {
  const first = relativeLuminance(foreground)
  const second = relativeLuminance(background)
  const lighter = Math.max(first, second)
  const darker = Math.min(first, second)
  return (lighter + 0.05) / (darker + 0.05)
}

/** Picks white or near-black, whichever reads better on `background`. */
export function accentForeground(background: string): string {
  return contrastRatio('#ffffff', background) >= contrastRatio('#0f172a', background)
    ? '#ffffff'
    : '#0f172a'
}

/** Near-white text derived from a rail background. */
export function railForeground(background: string): string {
  return mixHex(background, '#ffffff', 0.84)
}

export interface PreviewPalette {
  primary: string
  secondary: string
  accentFg: string
  railFg: string
  railMuted: string
  railAccent: string
  hover: string
  soft: string
}

/** Derived colors for the in-panel live preview. */
export function previewPalette(primary: string, secondary: string, mode: 'light' | 'dark'): PreviewPalette {
  return {
    primary,
    secondary,
    accentFg: accentForeground(primary),
    railFg: railForeground(secondary),
    railMuted: mixHex(secondary, '#ffffff', 0.55),
    railAccent: mixHex(primary, '#ffffff', mode === 'dark' ? 0.28 : 0.58),
    hover: mode === 'dark' ? mixHex(primary, '#ffffff', 0.16) : mixHex(primary, '#000000', 0.14),
    soft: mode === 'dark' ? mixHex(primary, '#0b1220', 0.8) : mixHex(primary, '#ffffff', 0.9),
  }
}

function paletteVars(primary: string, secondary: string, mode: 'light' | 'dark'): Record<string, string> {
  const palette = previewPalette(primary, secondary, mode)
  return {
    '--accent': palette.primary,
    '--accent-hover': palette.hover,
    '--accent-fg': palette.accentFg,
    '--accent-soft': palette.soft,
    '--ring': palette.primary,
    '--rail': palette.secondary,
    '--rail-strong': mixHex(secondary, '#000000', mode === 'dark' ? 0.4 : 0.3),
    '--rail-fg': palette.railFg,
    '--rail-muted': palette.railMuted,
    '--rail-hover': mixHex(secondary, '#ffffff', 0.07),
    '--rail-active': mixHex(secondary, '#ffffff', 0.14),
    '--rail-accent': palette.railAccent,
  }
}

function serializeVars(vars: Record<string, string>): string {
  return Object.entries(vars)
    .map(([name, value]) => `${name}:${value}`)
    .join(';')
}

/** CSS for both themes; `html.dark` wins over the base `.dark` rule. */
export function buildBrandingCss(draft: BrandingDraft): string {
  const light = serializeVars(paletteVars(draft.light_primary, draft.light_secondary, 'light'))
  const dark = serializeVars(paletteVars(draft.dark_primary, draft.dark_secondary, 'dark'))
  return `:root{${light}}\nhtml.dark{${dark}}`
}

/** Defensive parser for API responses and cached values. */
export function normalizeBranding(raw: unknown): Branding {
  const source = raw && typeof raw === 'object' ? (raw as Record<string, unknown>) : {}
  const pick = (key: keyof BrandingDraft): string => {
    const value = source[key]
    return typeof value === 'string' && value.trim() ? value.trim() : DEFAULT_BRANDING[key]
  }
  const pickColor = (key: keyof BrandingDraft): string => {
    const value = source[key]
    return typeof value === 'string' && isHexColor(value)
      ? value.toLowerCase()
      : DEFAULT_BRANDING[key]
  }
  const logo = source.logo
  const version = source.version
  return {
    company_name: pick('company_name'),
    company_name_ar: pick('company_name_ar'),
    light_primary: pickColor('light_primary'),
    light_secondary: pickColor('light_secondary'),
    dark_primary: pickColor('dark_primary'),
    dark_secondary: pickColor('dark_secondary'),
    logo: typeof logo === 'string' && logo.trim() ? logo.trim() : null,
    version: typeof version === 'number' && Number.isFinite(version) ? version : 0,
  }
}

export function readCachedBranding(): Branding | null {
  try {
    const raw = localStorage.getItem(BRANDING_STORAGE_KEY)
    if (!raw) return null
    return normalizeBranding(JSON.parse(raw))
  } catch {
    return null
  }
}

export function cacheBranding(value: Branding) {
  try {
    localStorage.setItem(BRANDING_STORAGE_KEY, JSON.stringify(value))
  } catch {
    /* storage can be unavailable in private mode */
  }
}

/** Locale-aware company name with an FPMS fallback. */
export function brandingName(): string {
  const locale = currentLocale()
  const primary = locale === 'ar' ? branding.company_name_ar : branding.company_name
  const secondary = locale === 'ar' ? branding.company_name : branding.company_name_ar
  return (primary || secondary || DEFAULT_BRANDING.company_name).trim()
}

/** Media paths are API-relative; absolute and inline URLs are passed through untouched. */
export function resolveMediaUrl(path: string | null | undefined): string | null {
  if (!path) return null
  return /^(?:https?:|blob:|data:)/i.test(path) ? path : `${apiOrigin}${path}`
}
