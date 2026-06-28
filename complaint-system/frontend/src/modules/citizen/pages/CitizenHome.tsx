import { motion } from 'framer-motion'
import {
  Activity, Bell, Bot, Check, Clock, Cpu, FileText,
  Image as ImageIcon, MapPin, Mic,
  Search, Send, ShieldCheck, Sparkles, Users, Zap,
} from 'lucide-react'
import { useEffect } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import type { ComponentType, ReactNode } from 'react'

import { Button } from '@/design-system/primitives'
import { LescoLogo, LwmcLogo, SngplLogo, WasaLogo } from '@/shared/assets/logo'
import { cn } from '@/shared/utils/cn'

// --- content ---------------------------------------------------------------- #
const UTILS = [
  { icon: Zap, label: 'Electricity', color: 'bg-amber-500 text-white' },
  { icon: WaterDropIcon, label: 'Water', color: 'bg-blue-600 text-white' },
  { icon: GasFlameIcon, label: 'Gas', color: 'bg-red-500 text-white' },
  { icon: WasteBinIcon, label: 'Waste', color: 'bg-emerald-600 text-white' },
]

const STATS = [
  { icon: StatsGlobeIcon, value: '2', label: 'Languages', desc: 'English & Roman Urdu', tint: 'bg-blue-50 dark:bg-blue-500/10', ic: 'text-blue-950 dark:text-blue-200' },
  { icon: Users, value: '4', label: 'Utilities', desc: 'Electricity, Water, Gas, Waste Management', tint: 'bg-emerald-50 dark:bg-emerald-500/10', ic: 'text-emerald-600 dark:text-emerald-400' },
  { icon: Clock, value: '24/7', label: 'Available', desc: 'File complaints anytime, anywhere', tint: 'bg-sky-50 dark:bg-sky-500/10', ic: 'text-sky-600 dark:text-sky-400' },
  { icon: Cpu, value: 'AI', label: 'Powered', desc: 'Smart guidance, priority & faster resolution', tint: 'bg-violet-50 dark:bg-violet-500/10', ic: 'text-violet-600 dark:text-violet-400' },
]

const STEPS = [
  { icon: OrganizationIcon, title: 'Pick organization', body: 'Choose the utility you want to complain to.' },
  { icon: ChatBubbleIcon, title: 'Describe problem', body: 'Tell us your issue in text or voice. AI guides you step by step.' },
  { icon: LocationPinIcon, title: 'Add location & photo', body: 'Share exact location and add a photo for better understanding.' },
  { icon: DocumentCheckIcon, title: 'Get ID & track', body: 'Receive your Complaint ID and track status in real time.' },
]

const ORGS = [
  { name: 'LESCO', full: 'Lahore Electric Supply Company', domain: 'Electricity', icon: LescoLogo, logo: true,
    tint: 'bg-amber-50 dark:bg-amber-500/10', ic: '', badge: 'bg-amber-100 text-amber-700 dark:bg-amber-500/15 dark:text-amber-400' },
  { name: 'WASA', full: 'Water and Sanitation Agency', domain: 'Water & Sewerage', icon: WasaLogo, logo: true,
    tint: 'bg-blue-50 dark:bg-blue-500/10', ic: '', badge: 'bg-blue-100 text-blue-700 dark:bg-blue-500/15 dark:text-blue-400' },
  { name: 'SNGPL', full: 'Sui Northern Gas Pipelines Limited', domain: 'Natural Gas', icon: SngplLogo, logo: true,
    tint: 'bg-red-50 dark:bg-red-500/10', ic: '', badge: 'bg-red-100 text-red-700 dark:bg-red-500/15 dark:text-red-400' },
  { name: 'LWMC', full: 'Lahore Waste Management Company', domain: 'Solid Waste', icon: LwmcLogo, logo: true,
    tint: 'bg-emerald-50 dark:bg-emerald-500/10', ic: '', badge: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-400' },
]

const fadeUp = { hidden: { opacity: 0, y: 24 }, show: { opacity: 1, y: 0, transition: { duration: 0.5, ease: 'easeOut' } } }

function StatsGlobeIcon({ className }: { className?: string; strokeWidth?: number }) {
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true" className={className} fill="none">
      <circle cx="24" cy="24" r="17" stroke="currentColor" strokeWidth="4" />
      <path stroke="currentColor" strokeLinecap="round" strokeWidth="4" d="M7.5 24h33" />
      <path stroke="currentColor" strokeLinecap="round" strokeWidth="4" d="M24 7c5 5.7 7.3 11.4 7.3 17S29 35.3 24 41" />
      <path stroke="currentColor" strokeLinecap="round" strokeWidth="4" d="M24 7c-5 5.7-7.3 11.4-7.3 17S19 35.3 24 41" />
    </svg>
  )
}

function OrganizationIcon({ className }: { className?: string; strokeWidth?: number }) {
  return (
    <svg viewBox="6 7 52 54" aria-hidden="true" className={className} fill="none">
      <path fill="currentColor" d="M9 29h46v5H9z" />
      <path fill="currentColor" d="M13 49h38v5H13z" />
      <path fill="currentColor" d="M8 55h48v4H8z" />
      <path fill="currentColor" d="M14 25 32 10l18 15v3H14v-3Zm18-8.8L22.5 24h19L32 16.2Z" />
      <path fill="currentColor" d="M16 36h6v13h-6zM29 36h6v13h-6zM42 36h6v13h-6z" />
    </svg>
  )
}

function ChatBubbleIcon({ className }: { className?: string; strokeWidth?: number }) {
  return (
    <svg viewBox="8 8 46 46" aria-hidden="true" className={className} fill="none">
      <path
        fill="currentColor"
        stroke="#0F172A"
        strokeWidth="1.5"
        d="M31 12c-12 0-21 7-21 16.8 0 4.8 2.2 9.1 5.8 12.2L13 52l11.2-6.2c2.1.5 4.4.8 6.8.8 12 0 21-7 21-16.9C52 19 43 12 31 12Z"
      />
      <circle cx="23" cy="29.5" r="3.4" fill="white" />
      <circle cx="32" cy="29.5" r="3.4" fill="white" />
      <circle cx="41" cy="29.5" r="3.4" fill="white" />
    </svg>
  )
}

function LocationPinIcon({ className }: { className?: string; strokeWidth?: number }) {
  return (
    <svg viewBox="10 5 44 54" aria-hidden="true" className={className} fill="none">
      <path
        fill="currentColor"
        stroke="#0F172A"
        strokeWidth="1.5"
        d="M32 6c-11 0-19 8.1-19 18.8 0 13.1 16.2 30 18.2 32a1.1 1.1 0 0 0 1.6 0c2-2 18.2-18.9 18.2-32C51 14.1 43 6 32 6Z"
      />
      <circle cx="32" cy="24.5" r="8.8" fill="white" />
    </svg>
  )
}

function DocumentCheckIcon({ className }: { className?: string; strokeWidth?: number }) {
  return (
    <svg viewBox="10 6 48 50" aria-hidden="true" className={className} fill="none">
      <path fill="#DCE8F6" d="M13 43c0-3.3 2.7-6 6-6h25c3.3 0 6 2.7 6 6v5H13v-5Z" />
      <path fill="currentColor" d="M17 8h28v43H17z" />
      <path fill="#1E3A8A" d="M45 20h8v31h-8z" opacity=".75" />
      <path stroke="white" strokeLinecap="round" strokeWidth="3.5" d="M24 19h14M24 28h14M24 37h11" />
      <circle cx="46" cy="43" r="13" fill="#10B981" stroke="white" strokeWidth="4" />
      <path stroke="white" strokeLinecap="round" strokeLinejoin="round" strokeWidth="4" d="m40.5 43 3.8 3.8 7.7-8.2" />
    </svg>
  )
}

function WaterDropIcon({ className }: { className?: string; strokeWidth?: number }) {
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true" className={className} fill="none">
      <path
        fill="currentColor"
        d="M24 5.5c6.7 8.2 13.5 16.3 13.5 25.1C37.5 38 31.6 44 24 44s-13.5-6-13.5-13.4C10.5 21.8 17.3 13.7 24 5.5Z"
      />
      <path
        fill="#2563EB"
        d="M27.4 28.8c2.3 2.7 4.6 5.2 4.6 8.2 0 2.6-2.1 4.8-4.8 4.8s-4.8-2.1-4.8-4.8c0-3 2.5-5.5 5-8.2Z"
      />
      <path
        stroke="#2563EB"
        strokeLinecap="round"
        strokeWidth="2"
        d="M17.7 31.7c.4 3.4 2.4 5.6 5.4 6.4"
      />
    </svg>
  )
}

function GasFlameIcon({ className }: { className?: string; strokeWidth?: number }) {
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true" className={className} fill="none">
      <path
        fill="currentColor"
        d="M24.9 4.4c2 7.7-.1 10.7-3.2 14.5-.9 1.1-1.8 2.2-2.6 3.5-.4-2.8-.1-5.7.7-8.2C13.2 19.4 9.5 26 9.5 32.2 9.5 39 15.2 44 22.9 44c8.5 0 15.6-5.7 15.6-14.2 0-8.7-7.4-15.2-13.6-25.4Z"
      />
      <path
        fill="#EF4444"
        d="M24.3 27.1c3.6 4.1 6.2 7 6.2 10.4 0 4-3.1 6.5-7 6.5-3.6 0-6.6-2.4-6.6-6.2 0-4.1 3.6-7 7.4-10.7Z"
      />
    </svg>
  )
}

function WasteBinIcon({ className }: { className?: string; strokeWidth?: number }) {
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true" className={className} fill="none">
      <path
        fill="currentColor"
        d="M17.1 8.5A4.5 4.5 0 0 1 21.5 5h5A4.5 4.5 0 0 1 31 8.5l.3 1.5h7.2a2.5 2.5 0 0 1 0 5H9.5a2.5 2.5 0 0 1 0-5h7.2l.4-1.5Zm4.4 1.5h5L26.2 9a.8.8 0 0 0-.7-.5h-3a.8.8 0 0 0-.7.5l-.3 1Zm-7.8 8h20.6l-1.6 20.1A5.4 5.4 0 0 1 27.3 43h-6.6a5.4 5.4 0 0 1-5.4-4.9L13.7 18Zm7.3 5.5a2 2 0 0 0-2 2v10a2 2 0 1 0 4 0v-10a2 2 0 0 0-2-2Zm6 0a2 2 0 0 0-2 2v10a2 2 0 1 0 4 0v-10a2 2 0 0 0-2-2Z"
      />
    </svg>
  )
}

const AVATARS = [
  { name: 'Ahmed Khan', src: 'https://i.pravatar.cc/80?img=12' },
  { name: 'Sara Riaz', src: 'https://i.pravatar.cc/80?img=45' },
  { name: 'Mohsin Haider', src: 'https://i.pravatar.cc/80?img=33' },
  { name: 'Fatima Ali', src: 'https://i.pravatar.cc/80?img=47' },
]

const HERO_POINTS = [
  { icon: Bot, text: 'AI guides you step by step — no long forms' },
  { icon: ShieldCheck, text: 'Official complaint ID with live status updates' },
  { icon: MapPin, text: 'Share exact location and photo evidence' },
]

function Reveal({ children, className, delay = 0 }: { children: ReactNode; className?: string; delay?: number }) {
  return (
    <motion.div variants={fadeUp} initial="hidden" whileInView="show" viewport={{ once: true, amount: 0.2 }} transition={{ delay }} className={className}>
      {children}
    </motion.div>
  )
}

export function CitizenHome() {
  const navigate = useNavigate()
  const { hash } = useLocation()

  useEffect(() => {
    if (!hash) return
    const id = window.setTimeout(() => document.querySelector(hash)?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 60)
    return () => window.clearTimeout(id)
  }, [hash])

  return (
    <div className="space-y-20 pb-10">
      {/* ============================ HERO (light) ============================ */}
      <section className="relative overflow-hidden pb-0 pt-0">
        <div aria-hidden className="pointer-events-none absolute -right-10 -top-20 h-72 w-72 rounded-full bg-blue-100/60 blur-3xl dark:bg-blue-500/10" />
        <div className="relative grid items-stretch gap-10 py-0 lg:grid-cols-2">
          {/* copy */}
          <motion.div initial="hidden" animate="show" variants={fadeUp} className="flex h-full flex-col">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-muted/60 px-3 py-1 text-sm font-medium text-foreground">
              <Sparkles className="h-3.5 w-3.5 text-primary" /> AI-Powered Complaint Assistant
            </span>
            <h1 className="mt-4 text-4xl font-extrabold leading-[1.08] tracking-tight text-foreground sm:mt-5 sm:text-5xl md:text-6xl lg:text-7xl">
              Report. Track.
              <br />
              <span className="bg-gradient-to-r from-[#2563EB] via-[#3B82F6] to-[#60A5FA] bg-clip-text text-transparent">
                Get it Resolved.
              </span>
            </h1>
            <p className="mt-4 max-w-lg text-base text-muted-foreground sm:mt-6 sm:text-lg lg:text-xl">
              A smart, AI-powered platform to register complaints with multiple public utilities. It’s simple,
              fast and accessible in English and Roman Urdu — text or voice.
            </p>

            <ul className="mt-6 flex flex-col gap-2.5">
              {HERO_POINTS.map((point) => (
                <li key={point.text} className="flex items-start gap-3 text-sm text-foreground sm:text-base">
                  <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
                    <point.icon className="h-4 w-4" />
                  </span>
                  <span className="leading-snug text-muted-foreground">{point.text}</span>
                </li>
              ))}
            </ul>

            <div className="lg:mt-auto lg:pt-6">
            <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:flex-wrap lg:mt-0">
              <Button
                size="lg"
                className="w-full rounded-xl px-7 font-semibold shadow-md shadow-primary/25 sm:w-auto"
                leftIcon={<Send className="h-5 w-5" />}
                onClick={() => navigate('/citizen/chat')}
              >
                Start a Complaint
              </Button>
              <Button
                size="lg"
                variant="outline"
                className="w-full rounded-xl border-2 px-7 font-semibold sm:w-auto"
                leftIcon={<Search className="h-5 w-5" />}
                onClick={() => navigate('/citizen/track')}
              >
                Track a Complaint
              </Button>
            </div>

            <div className="mt-5 flex items-center gap-3">
              <div className="flex -space-x-2.5">
                {AVATARS.map((a) => (
                  <img
                    key={a.name}
                    src={a.src}
                    alt={a.name}
                    loading="lazy"
                    className="h-9 w-9 rounded-full border-2 border-background object-cover shadow-sm"
                  />
                ))}
                <span className="flex h-9 w-9 items-center justify-center rounded-full border-2 border-background bg-muted text-[11px] font-semibold text-foreground shadow-sm">
                  10k+
                </span>
              </div>
              <div className="text-sm">
                <div className="flex items-center gap-1 font-semibold text-foreground">
                  <span className="text-amber-500">★★★★★</span>
                </div>
                <p className="text-muted-foreground">Trusted by 10,000+ citizens across Lahore</p>
              </div>
            </div>
            </div>
          </motion.div>

          {/* utility icon column + phone */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.6, ease: 'easeOut' }}
            className="flex items-start justify-center gap-5 lg:justify-end"
          >
            <div className="hidden flex-col gap-6 sm:flex lg:self-center">
              {UTILS.map((u, i) => (
                <motion.div key={u.label} animate={{ y: [0, -6, 0] }} transition={{ duration: 3.5, repeat: Infinity, ease: 'easeInOut', delay: i * 0.3 }}
                  className="flex flex-col items-center gap-2">
                  <span className={cn('flex h-[72px] w-[72px] items-center justify-center rounded-full shadow-lg shadow-black/10', u.color)}>
                    <u.icon className="h-8 w-8" strokeWidth={2.5} />
                  </span>
                  <span className="text-sm font-semibold text-slate-700 dark:text-slate-200">{u.label}</span>
                </motion.div>
              ))}
            </div>
            <PhoneMockup />
          </motion.div>
        </div>

        {/* stats card */}
        <div className="mt-8 rounded-2xl border border-border bg-card p-5 shadow-card sm:p-6 lg:mt-10">
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {STATS.map((s) => (
              <div key={s.label} className="flex items-start gap-3">
                <span className={cn('flex h-16 w-16 shrink-0 items-center justify-center rounded-full', s.tint, s.ic)}>
                  <s.icon className="h-10 w-10" />
                </span>
                <div>
                  <div className="text-xl font-bold leading-tight text-foreground">{s.value}</div>
                  <div className="text-sm font-semibold text-foreground">{s.label}</div>
                  <div className="text-xs text-muted-foreground">{s.desc}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ============================ HOW IT WORKS ============================ */}
      <section id="how-it-works" className="-mt-16 scroll-mt-24">
        <Reveal className="mb-6 text-left">
          <span className="inline-flex items-center gap-2.5 rounded-full border border-border bg-muted/60 px-5 py-2.5 text-3xl font-bold tracking-tight text-foreground">
            <Sparkles className="h-7 w-7 text-primary" /> From Report to Resolution
          </span>
        </Reveal>
        <div className="relative grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          <svg
            aria-hidden
            viewBox="0 0 750 60"
            preserveAspectRatio="none"
            className="absolute left-[12.5%] right-[12.5%] top-[52px] hidden h-14 w-3/4 lg:block"
          >
            <path
              d="M0 12 Q125 54 250 12 Q375 54 500 12 Q625 54 750 12"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeDasharray="2 8"
              className="text-blue-300 dark:text-blue-500/30"
            />
          </svg>
          {STEPS.map((step, i) => (
            <Reveal key={step.title} delay={i * 0.08}>
              <div className="relative h-full rounded-2xl border border-border bg-card px-6 pb-6 pt-8 text-center shadow-card transition-shadow hover:shadow-elevated">
                <span className="absolute -top-3 left-5 flex h-7 w-7 items-center justify-center rounded-full bg-[#0F172A] text-xs font-bold text-white shadow ring-4 ring-background">
                  {i + 1}
                </span>
                <span className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-400">
                  <step.icon className="h-10 w-10" />
                </span>
                <h3 className="font-semibold">{step.title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">{step.body}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ============================ ORGANIZATIONS ============================ */}
      <section id="organizations" className="scroll-mt-24">
        <Reveal className="mb-8 text-left">
          <span className="inline-flex items-center gap-2.5 rounded-full border border-border bg-muted/60 px-5 py-2.5 text-3xl font-bold tracking-tight text-foreground">
            <Sparkles className="h-7 w-7 text-primary" /> Supported Organizations
          </span>
        </Reveal>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {ORGS.map((org, i) => (
            <Reveal key={org.name} delay={i * 0.06}>
              <div className={cn('h-full rounded-2xl border border-border p-7 transition-shadow hover:shadow-elevated', org.tint)}>
                <div className="flex items-center gap-3">
                  <span className="flex h-14 w-14 items-center justify-center rounded-full bg-background/80 shadow-sm">
                    <org.icon className={org.logo ? 'h-12 w-12' : cn('h-7 w-7', org.ic)} />
                  </span>
                  <div>
                    <div className="text-lg font-bold">{org.name}</div>
                    <div className="text-xs text-muted-foreground">{org.full}</div>
                  </div>
                </div>
                <span className={cn('mt-6 inline-block rounded-full px-3 py-1 text-xs font-semibold', org.badge)}>{org.domain}</span>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ============================ FINAL CTA ============================ */}
      <Reveal>
        <section id="help" className="relative scroll-mt-24 overflow-hidden rounded-3xl bg-gradient-to-r from-[#2563EB] via-[#3B82F6] to-[#60A5FA] p-6 text-white sm:px-10 sm:py-7">
          <Bell aria-hidden className="pointer-events-none absolute -right-6 bottom-0 h-40 w-40 text-white/10" />
          <div className="relative max-w-2xl">
            <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">Your complaint, handled professionally</h2>
            <p className="mt-2 max-w-md text-sm text-white/85">We ensure timely action, keep you informed and work for a better city.</p>
          </div>
          <div className="relative mt-5 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <button onClick={() => navigate('/citizen/chat')}
              className="inline-flex w-fit items-center gap-2 rounded-xl bg-white px-6 py-3 font-semibold text-[#1E40AF] shadow-lg transition hover:bg-white/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white">
              <Send className="h-5 w-5" /> File a complaint now
            </button>
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm text-white/85">
              <span className="flex items-center gap-1.5"><ShieldCheck className="h-4 w-4" /> Priority SLAs</span>
              <span className="flex items-center gap-1.5"><FileText className="h-4 w-4" /> Official PDF Receipt</span>
              <span className="flex items-center gap-1.5"><Activity className="h-4 w-4" /> Live Tracking</span>
            </div>
          </div>
        </section>
      </Reveal>
    </div>
  )
}

// --- phone mockup (dark frame, light screen) -------------------------------- #
const WAVE = [6, 12, 18, 10, 22, 14, 8, 20, 12, 16, 9, 22, 13, 7, 18, 11, 21, 9, 14, 6]

function PhoneMockup() {
  return (
    <div className="relative w-[270px] shrink-0 sm:w-[320px] lg:w-[340px]">
      {/* side buttons */}
      <span aria-hidden className="absolute -left-[2px] top-[92px] h-7 w-[2px] rounded-l-sm bg-slate-800" />
      <span aria-hidden className="absolute -left-[2px] top-[136px] h-11 w-[2px] rounded-l-sm bg-slate-800" />
      <span aria-hidden className="absolute -left-[2px] top-[188px] h-11 w-[2px] rounded-l-sm bg-slate-800" />
      <span aria-hidden className="absolute -right-[2px] top-[140px] h-14 w-[2px] rounded-r-sm bg-slate-800" />

      {/* frame */}
      <div className="relative rounded-[2.5rem] border-[3px] border-slate-900 bg-slate-900 p-1.5 shadow-2xl shadow-black/40">
        {/* notch */}
        <span aria-hidden className="absolute left-1/2 top-[7px] z-10 h-3.5 w-20 -translate-x-1/2 rounded-full bg-slate-900" />

        {/* screen */}
        <div className="space-y-2.5 rounded-[2.25rem] bg-slate-100 p-3.5 pt-7 text-[11px] leading-snug">
          <Bubble side="bot">Hi! How can I help you today? 👋</Bubble>

          <div className="flex items-center gap-2 rounded-2xl bg-blue-600 px-3 py-2.5 text-white shadow-sm">
            <Mic className="h-4 w-4 shrink-0" />
            <div className="flex flex-1 items-center gap-[2px]">
              {WAVE.map((h, i) => <span key={i} className="w-[2px] rounded-full bg-white/80" style={{ height: `${h}px` }} />)}
            </div>
            <span className="shrink-0 text-[10px] font-medium">0:06</span>
          </div>

          <Bubble side="user">I want to report electrical power failure in my area.</Bubble>

          <div className="flex items-end gap-2">
            <Bot className="h-7 w-7 shrink-0 text-slate-800" aria-hidden />
            <div className="rounded-2xl rounded-bl-sm bg-white px-3 py-2 text-slate-800 shadow-sm">Sure, I’ll guide you step by step. Which area is affected?</div>
          </div>

          <Bubble side="user">Model Town, Block C — since last night.</Bubble>

          <StatusChip icon={MapPin} label="Location captured" />

          <div className="flex items-end gap-2">
            <Bot className="h-7 w-7 shrink-0 text-slate-800" aria-hidden />
            <div className="rounded-2xl rounded-bl-sm bg-white px-3 py-2 text-slate-800 shadow-sm">Got it. Please add a photo of the issue.</div>
          </div>

          <StatusChip icon={ImageIcon} label="Photo uploaded" />

          <div className="flex items-end gap-2">
            <Bot className="h-7 w-7 shrink-0 text-slate-800" aria-hidden />
            <div className="rounded-2xl rounded-bl-sm bg-white px-3 py-2 text-slate-800 shadow-sm">All set! Review and submit your complaint.</div>
          </div>

          <StatusChip icon={Bell} label="SMS & email updates enabled" />

          <div className="rounded-xl bg-blue-600 py-2.5 text-center font-semibold text-white shadow-sm">Submit Complaint</div>
          <span aria-hidden className="mx-auto mt-1 block h-1.5 w-28 rounded-full bg-slate-300" />
        </div>
      </div>
    </div>
  )
}

function Bubble({ side, children }: { side: 'bot' | 'user'; children: ReactNode }) {
  const isUser = side === 'user'
  return (
    <div className={cn('max-w-[88%] rounded-2xl bg-white px-3 py-2 text-slate-800 shadow-sm', isUser ? 'ml-auto rounded-br-sm' : 'rounded-bl-sm')}>
      {children}
    </div>
  )
}

function StatusChip({ icon: Icon, label }: { icon: ComponentType<{ className?: string }>; label: string }) {
  return (
    <div className="flex items-center justify-between rounded-xl bg-white px-3 py-2.5 text-slate-700 shadow-sm">
      <span className="flex items-center gap-2"><Icon className="h-4 w-4 text-slate-500" /> {label}</span>
      <span className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-500 text-white"><Check className="h-3 w-3" /></span>
    </div>
  )
}
