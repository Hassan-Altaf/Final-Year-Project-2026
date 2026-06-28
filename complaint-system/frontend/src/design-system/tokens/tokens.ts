/**
 * Typed references to the design tokens.
 *
 * The runtime source of truth for colors is `styles/tokens.css` (CSS variables,
 * swapped for dark mode). This module exposes the token *names* and scales as
 * TypeScript so components and docs can reference them type-safely.
 */

/** Semantic color roles available as Tailwind classes (e.g. `bg-primary`). */
export const colorRoles = [
  'background',
  'foreground',
  'card',
  'popover',
  'primary',
  'secondary',
  'muted',
  'accent',
  'success',
  'warning',
  'danger',
  'info',
  'border',
  'input',
  'ring',
] as const
export type ColorRole = (typeof colorRoles)[number]

/** Spacing scale (rem) — mirrors Tailwind's default 4px scale we rely on. */
export const spacing = {
  xs: '0.25rem',
  sm: '0.5rem',
  md: '1rem',
  lg: '1.5rem',
  xl: '2rem',
  '2xl': '3rem',
} as const
export type SpacingToken = keyof typeof spacing

/** Type scale (label → Tailwind text size class). */
export const typeScale = {
  display: 'text-4xl sm:text-5xl font-extrabold tracking-tight',
  h1: 'text-3xl font-bold tracking-tight',
  h2: 'text-2xl font-semibold tracking-tight',
  h3: 'text-xl font-semibold',
  h4: 'text-lg font-semibold',
  body: 'text-base',
  small: 'text-sm',
  caption: 'text-xs text-muted-foreground',
} as const
export type TypeScaleToken = keyof typeof typeScale

/** Border radius tokens (Tailwind rounded-* keys driven by --radius). */
export const radii = ['sm', 'md', 'lg', 'xl', 'full'] as const
export type RadiusToken = (typeof radii)[number]

/** Centralized z-index layers to avoid stacking conflicts. */
export const zIndex = {
  base: 0,
  dropdown: 30,
  sticky: 40,
  overlay: 50,
  modal: 50,
  toast: 100,
} as const
export type ZIndexToken = keyof typeof zIndex
