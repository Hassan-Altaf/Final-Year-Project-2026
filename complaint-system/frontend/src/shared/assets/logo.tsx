import type { ComponentType } from 'react'

import { cn } from '@/shared/utils/cn'

export interface OrgBrand {
  logo: ComponentType<{ className?: string }>
  favicon: string
  label: string
}

/** Dashboard brand mark — the official shield logo (served from /dashboard-logo.png). */
export function Logo({ className }: { className?: string }) {
  return (
    <img
      src="/dashboard-logo.png"
      alt="Dashboard"
      className={cn('h-8 w-8 shrink-0 object-contain', className)}
    />
  )
}

/** Electricity transmission tower / pylon (LESCO) — not available in lucide. */
export function TowerIcon({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7"
      strokeLinecap="round" strokeLinejoin="round" className={cn('h-6 w-6', className)} aria-hidden
    >
      <path d="M6 22 L12 2 L18 22" />
      <path d="M6 22 H18" />
      <path d="M10.2 7 H13.8" />
      <path d="M8.7 12 H15.3" />
      <path d="M7.4 17 H16.6" />
      <path d="M9 12 L12 17 L15 12" />
    </svg>
  )
}

/** LESCO organization logo (served from /lesco-logo.png). */
export function LescoLogo({ className }: { className?: string }) {
  return (
    <img
      src="/lesco-logo.png"
      alt="LESCO"
      className={cn('h-10 w-10 shrink-0 object-contain', className)}
    />
  )
}

/** WASA organization logo (served from /wasa-logo.png). */
export function WasaLogo({ className }: { className?: string }) {
  return (
    <img
      src="/wasa-logo.png"
      alt="WASA"
      className={cn('h-10 w-10 shrink-0 object-contain', className)}
    />
  )
}

/** SNGPL organization logo (served from /sngpl-logo.png). */
export function SngplLogo({ className }: { className?: string }) {
  return (
    <img
      src="/sngpl-logo.png"
      alt="SNGPL"
      className={cn('h-10 w-10 shrink-0 object-contain', className)}
    />
  )
}

/** LWMC organization logo (served from /lwmc-logo.png). */
export function LwmcLogo({ className }: { className?: string }) {
  return (
    <img
      src="/lwmc-logo.png"
      alt="LWMC"
      className={cn('h-10 w-10 shrink-0 object-contain', className)}
    />
  )
}

const ORG_BRANDS: Record<string, OrgBrand> = {
  LESCO: { logo: LescoLogo, favicon: '/lesco-logo.png', label: 'LESCO' },
  WASA: { logo: WasaLogo, favicon: '/wasa-logo.png', label: 'WASA' },
  SNGPL: { logo: SngplLogo, favicon: '/sngpl-logo.png', label: 'SNGPL' },
  LWMC: { logo: LwmcLogo, favicon: '/lwmc-logo.png', label: 'LWMC' },
}

/** Resolve org-specific logo/favicon for authority dashboards (LESCO, WASA, …). */
export function getOrgBrand(org?: string | null): OrgBrand | null {
  if (!org) return null
  return ORG_BRANDS[org.toUpperCase()] ?? null
}

/** Citizen Portal brand mark — the official shield logo (served from /logo.png). */
export function CrestLogo({ className }: { className?: string }) {
  return (
    <img
      src="/logo.png"
      alt="Citizen Portal"
      className={cn('h-9 w-9 shrink-0 object-contain', className)}
    />
  )
}

/** Logo + wordmark lockup. Uses org logo when the signed-in officer belongs to LESCO/WASA. */
export function LogoWordmark({
  className,
  subtitle,
  organization,
}: {
  className?: string
  subtitle?: string
  organization?: string | null
}) {
  const brand = getOrgBrand(organization)
  const Mark = brand?.logo ?? Logo
  const title = brand?.label ?? 'Complaint System'

  return (
    <div className={cn('flex items-center gap-2.5', className)}>
      <Mark className={brand ? 'h-9 w-9' : undefined} />
      <div className="leading-tight">
        <div className="text-sm font-bold tracking-tight">{title}</div>
        {subtitle && <div className="text-xs text-muted-foreground">{subtitle}</div>}
      </div>
    </div>
  )
}
