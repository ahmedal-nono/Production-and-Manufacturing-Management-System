/**
 * Shared control styling for native `<select>` / `<textarea>` elements so legacy
 * forms can match the `ui/Input` look without extra components.
 */
export const controlClasses =
  'h-11 w-full rounded-control border border-line-strong bg-surface px-3 text-sm text-fg shadow-xs transition-colors placeholder:text-fg-subtle focus:border-accent focus:ring-2 focus:ring-accent/25 focus:outline-none disabled:cursor-not-allowed disabled:bg-surface-muted disabled:text-fg-subtle'

export const textareaClasses =
  'min-h-24 w-full rounded-control border border-line-strong bg-surface px-3 py-2 text-sm text-fg shadow-xs transition-colors placeholder:text-fg-subtle focus:border-accent focus:ring-2 focus:ring-accent/25 focus:outline-none disabled:cursor-not-allowed disabled:bg-surface-muted disabled:text-fg-subtle'

export const compactControlClasses =
  'h-11 w-full rounded-control border border-line-strong bg-surface px-3 text-sm text-fg shadow-xs transition-colors focus:border-accent focus:ring-2 focus:ring-accent/25 focus:outline-none disabled:cursor-not-allowed disabled:bg-surface-muted'

/**
 * Control styling with room for a leading icon. The `px-3` in `controlClasses`
 * would otherwise reset `padding-left`, so it is replaced rather than appended.
 */
export const searchControlClasses = controlClasses.replace('px-3', 'pe-3 ps-9')
