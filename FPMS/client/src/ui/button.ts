export type ButtonVariant = 'primary' | 'secondary' | 'outline' | 'ghost' | 'danger'
export type ButtonSize = 'sm' | 'md' | 'lg'

const base =
  'inline-flex cursor-pointer select-none items-center justify-center gap-2 whitespace-nowrap rounded-control font-medium transition-colors duration-150 disabled:pointer-events-none disabled:opacity-55'

const sizes: Record<ButtonSize, string> = {
  sm: 'h-9 px-3 text-sm',
  md: 'h-11 px-4 text-sm',
  lg: 'h-12 px-5 text-base',
}

const variants: Record<ButtonVariant, string> = {
  primary: 'bg-accent text-accent-fg shadow-xs hover:bg-accent-hover active:bg-accent-hover',
  secondary:
    'border border-line bg-surface text-fg shadow-xs hover:border-line-strong hover:bg-surface-hover',
  outline: 'border border-line-strong bg-transparent text-fg hover:bg-surface-hover',
  ghost: 'bg-transparent text-fg-muted hover:bg-surface-muted hover:text-fg',
  danger: 'bg-danger-strong text-white shadow-xs hover:brightness-95 active:brightness-90',
}

/** Shared button styling so links can look like buttons without duplicating classes. */
export function buttonClasses(
  variant: ButtonVariant = 'primary',
  size: ButtonSize = 'md',
  block = false,
): string {
  return [base, sizes[size], variants[variant], block ? 'w-full' : ''].filter(Boolean).join(' ')
}
