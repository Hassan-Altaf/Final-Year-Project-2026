# Citizen Portal — UI/UX Design Brief

> For the designer. The Citizen Portal is the public, no-login part of the system.
> Everything below is **already built in code** — design must match this functionality
> 1:1 so it can be implemented directly. ("Optional" items are enhancements.)

---

## 0. Screens (3 + dynamic states)
```
GLOBAL: Header (top) + Footer (bottom) — on every screen
  1. HOME (landing)          → /citizen
  2. FILE A COMPLAINT (chat) → /citizen/chat   ⭐ core — see CHAT_SCREEN_DESIGN_BRIEF.md
  3. TRACK COMPLAINT         → /citizen/track
```
**Flow:** Home → [Start a complaint] → Chat (org → conversation → location → photo →
confirm → success + PDF) → [Track] → status timeline → rate resolution.

---

## 1. Global — Header & Footer

### Header (dark navy, sticky, blur)
- **Crest logo** (gold shield + blue globe) + "Citizen Portal" + subtitle "Smart Complaints. Better Services."
- Nav links (desktop): **Home · How it works · Organizations · Track Complaint · Help** (active link = blue underline; "How it works"/"Organizations"/"Help" scroll to home sections).
- Right: **theme toggle** (light/dark/system) + **"Authority Sign in"** button (→ staff login). *(No language dropdown.)*
- Mobile: logo + theme + Sign in; nav links hidden/collapsed.

### Footer
- Centered: full project name + "Final Year Project". Muted.
- *(Optional: helpline numbers — LESCO 118, WASA 1334, SNGPL 1199, LWMC 1139.)*

### Skip-to-content link (accessibility) — visible on keyboard focus.

---

## 2. Home / Landing (`/citizen`)

| # | Section | Content |
|---|---|---|
| 1 | **Hero** (dark navy + glow blobs) | Badge "AI-powered complaint assistant"; headline "Report. Track. **Get it Resolved.**" (last line gradient); sub-text; CTAs **Start a complaint** + **Track a complaint**; **phone mockup** showing a sample chat (greeting → voice waveform 0:06 → user msg → bot reply → "Location captured ✓" → "Photo uploaded ✓" → Submit); **floating utility icons** (⚡💧🔥🗑️) around the phone; **glass stats panel** (2 Languages · 4 Utilities · 24/7 · AI Powered). |
| 2 | **How it works** | 4 cards w/ numbered badge (top-center) + light icon circle + dashed connectors: ① Pick organization ② Describe problem ③ Add location & photo ④ Get ID & track. |
| 3 | **Features** | 6 colored-circle icon cards: Conversational, Bilingual, Voice input, Exact location, Photo evidence, Track anytime. |
| 4 | **Supported organizations** | 4 tinted cards: LESCO (yellow / Lahore Electric Supply Company / Electricity), WASA (blue / Water and Sanitation Agency / Water & Sewerage), SNGPL (red / Sui Northern Gas Pipelines Limited / Natural Gas), LWMC (green / Lahore Waste Management Company / Solid Waste) — logo + name + full name + colored domain badge. |
| 5 | **CTA band** (blue→purple→pink gradient) | "Your complaint, handled professionally" + "File a complaint now" button + glowing bell + trust points (Priority SLAs · Official PDF Receipt · Live Tracking). |

Notes: scroll-reveal animations; dark + light; responsive 4→2→1 columns.

---

## 3. File a Complaint (chatbot) — `/citizen/chat`
See **CHAT_SCREEN_DESIGN_BRIEF.md** (the core screen, designed in detail there).
Two macro-states: **(a) Organization picker** (4 selectable org cards) → **(b) Conversation**.

---

## 4. Track Complaint (`/citizen/track`)
- Heading + subtitle; **search bar** (Complaint ID, uppercase) + **Track** button.
- **States:**
  - Loading → centered spinner.
  - Error → "Couldn't find that complaint — check the ID."
  - Result → card: Complaint ID + priority & status badges; **vertical status timeline** (dots + status + note + datetime, latest highlighted); **Download official PDF** button (when available).
- **Feedback** (when status Resolved/Closed & not yet rated): "Rate the resolution" card →
  **1–5 stars** (interactive) + optional comment (≤300) + **Submit feedback** → green **thank-you** card. (Already-rated → thank-you directly.)

---

## 5. Design tokens (match the coded app — design in these)
| Token | Use |
|---|---|
| **primary** (blue) | buttons, links, accents |
| **success** (green) | resolved/positive |
| **warning** (amber) | pending, stars |
| **danger** (red) | critical, errors |
| **info** (cyan) | info, water |
| **muted / border / card** | surfaces, secondary text |
- Radii: cards `rounded-xl` (~12px), big sections `rounded-3xl`, buttons `rounded-md`.
- Shadows: `card` (subtle), `elevated` (hover).
- Type: system sans; Display 4xl–5xl bold, H1 3xl, H2 2xl, body base, caption xs uppercase.
- Spacing: 4px grid; section gap ~80px.
- **Dark mode is required** (real toggle) — design both.

---

## 6. Reusable components (build a component library)
Buttons (primary/secondary/outline/ghost/danger/success + sm/md/lg/icon + loading),
Badge (6 colors), Card, Input, Textarea, Select, Dialog/Modal, Drawer, Toast
(success/error/warning/info), Spinner, Skeleton, Star rating, Status timeline,
Chat bubble (user/bot), Map picker, Photo upload, Progress stepper.

## 7. Responsive (design 3 breakpoints)
- **Mobile ~375px**: 1 column; header icon-only; chat full-width; touch-friendly map; big tap targets.
- **Tablet ~768px**: 2 columns.
- **Desktop ~1280px**: 3–4 columns; content max-width ~1152px centered.

## 8. Accessibility (WCAG 2.1 AA)
- Visible focus rings on all interactive elements; contrast ≥ 4.5:1.
- Labeled icon-only buttons; keyboard-operable star rating, map, chat, chips.
- `aria-live` for chat messages, status changes, toasts; proper form labels + error association.

---

## 9. Frames to deliver
1. Home (light + dark), 2. Org picker, 3. Chat (all states — see chat brief),
4. Track (with feedback), 5. Component library, 6. Mobile + desktop for each.
