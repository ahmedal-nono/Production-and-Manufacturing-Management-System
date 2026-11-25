import { computed } from 'vue'

import { apiOrigin } from '@/api'
import {
  BRANDING_STORAGE_KEY,
  branding,
  brandingName,
  buildBrandingCss,
  cacheBranding,
  normalizeBranding,
  readCachedBranding,
  resolveMediaUrl,
  type Branding,
  type BrandingDraft,
} from '@/branding'

const STYLE_ID = 'fpms-branding-vars'

function styleElement(): HTMLStyleElement | null {
  if (typeof document === 'undefined') return null
  let element = document.getElementById(STYLE_ID) as HTMLStyleElement | null
  if (!element) {
    element = document.createElement('style')
    element.id = STYLE_ID
    document.head.appendChild(element)
  }
  return element
}

function applyCss(draft: BrandingDraft) {
  const element = styleElement()
  if (!element) return
  element.textContent = buildBrandingCss(draft)
  // The app stylesheet ships default palette values; keep our overrides last in
  // `<head>` so they win the cascade whatever order the bundler emits them in.
  document.head.appendChild(element)

  const meta = document.querySelector('meta[name="theme-color"]')
  if (meta) meta.setAttribute('content', draft.light_secondary)
}

function commit(next: Branding) {
  Object.assign(branding, next)
  applyCss(branding)
  cacheBranding(branding)
}

/**
 * Applies the cached identity synchronously, before Vue mounts, so a returning
 * visitor never sees the default palette flash.
 */
export function initBranding() {
  const cached = readCachedBranding()
  if (cached) Object.assign(branding, cached)
  applyCss(branding)
}

/** Loads the public identity; failures keep the cached/default values. */
export async function loadBranding(): Promise<boolean> {
  try {
    const response = await fetch(`${apiOrigin}/api/branding/`, {
      headers: { Accept: 'application/json' },
      cache: 'no-store',
    })
    if (!response.ok) return false
    const data = await response.json()
    commit(normalizeBranding(data))
    return true
  } catch {
    return false
  }
}

/** Applies a saved identity everywhere (admin panel save/reset). */
export function commitBranding(raw: unknown) {
  commit(normalizeBranding(raw))
}

/** Temporary, unsaved preview used while the admin edits the palette. */
export function previewBranding(draft: BrandingDraft) {
  applyCss(draft)
}

/** Drops the preview and restores the persisted identity. */
export function restoreBranding() {
  applyCss(branding)
}

export function useBranding() {
  const name = computed(() => brandingName())
  const logoUrl = computed(() => resolveMediaUrl(branding.logo))
  const hasCustomLogo = computed(() => Boolean(branding.logo))

  return { branding, name, logoUrl, hasCustomLogo }
}

export { BRANDING_STORAGE_KEY }
