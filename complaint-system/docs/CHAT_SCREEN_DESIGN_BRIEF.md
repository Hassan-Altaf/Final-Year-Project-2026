# Chat / "File a Complaint" Screen — Professional Design Brief

> For the designer. This screen is the **core** of the Citizen Portal: an AI-guided,
> conversational complaint-filing flow (text + voice, location, photo, duplicate check,
> review, submit). The backend is already built — this is a **UI/UX redesign only**, so
> the flow and data below must be preserved exactly.

---

## 0. Goal
Upgrade the current "chat with a bottom bar that morphs per step" into a **premium
"Smart Assistant"** experience:
1. The composer (text + mic + attach) stays **simple and constant** — it never morphs.
2. Structured steps (choices, map, photo, duplicate) appear as **rich inline cards
   inside the conversation** — the user acts in place.
3. A **Live Complaint Summary panel** fills in as the conversation progresses (the
   premium differentiator).

---

## 1. Recommended layout — Direction A (2-panel + inline cards)

### Desktop (≥ 1024px)
```
┌───────────────────────────────────────────────────────────────────┐
│  ← Exit   [LESCO logo] Electricity complaint        Step 3 of 5     │  header + stepper
│           ●──●──●──○──○  Describe·Details·Location·Photo·Review      │
├──────────────────────────────────┬────────────────────────────────┤
│  CONVERSATION (≈ 62%)            │   LIVE SUMMARY (≈ 38%, sticky)   │
│                                  │   org · type · priority badge    │
│  🤖 bot bubble                   │   ✓ Type   ✓ Description          │
│  ┌ inline MAP card ───────────┐  │   ◉ Location (in progress)       │
│  │ mini map · use my location │  │   ○ Photo   ○ Review             │
│  │ address · [Confirm]        │  │   [location thumb] [photo thumb] │
│  └────────────────────────────┘  │   👤 contact · [Submit]          │
│  🙂 user bubble                  │                                  │
├──────────────────────────────────┴────────────────────────────────┤
│  [ + ]   Type your message…                         🎤    ➤         │  persistent composer
└───────────────────────────────────────────────────────────────────┘
```

### Mobile (< 1024px) — single column
- Top: **collapsed summary bar** → "Power failure · High · Step 3/5" (tap → bottom-sheet w/ full summary).
- Middle: conversation + full-width inline cards.
- Bottom: same composer (text + mic + attach).

---

## 2. Components

### 2.1 Chat header
- ← Exit / restart, Org **logo + name**, **progress stepper** (5 steps: Describe ·
  Details · Location · Photo · Review), language pill (EN / Roman Urdu), optional "?" help.

### 2.2 Conversation — bubbles + rich inline cards
- **Bot bubble**: left, with small AI avatar, soft surface.
- **User bubble**: right, brand tint.
- **Typing indicator**: avatar + 3 animated dots.
- **Rich inline cards** (bot "sends" them into the thread; user interacts in place):

| Card | Design |
|---|---|
| **Choice chips** | Tappable rounded pills (complaint types, yes/no). Selected = filled brand color. |
| **Map card** | Rounded card, embedded mini Leaflet map, "Use my location" + "tap to drop a pin", live address w/ skeleton loader, **Confirm location**, optional "type address" link. |
| **Photo card** | Dashed drop-zone + camera icon, preview thumbnail w/ remove, "JPEG/PNG ≤ 5 MB" hint, **Attach** + **Skip**. After upload: AI-verified / unverified badge. |
| **Duplicate card** | Amber-tinted: existing Complaint ID + status badge + "~80 m away" + map dot + **Get updates on it** / **Submit a new one**. |
| **Field card** | Inline labeled input (e.g. phone) with live validation tick/error. |
| **Safety card** | Gas-leak → red card, safety steps + emergency number, attention-grabbing slide-in. |

### 2.3 Composer (bottom — persistent, clean)
- `[ + ]` attach (photo / location quick actions) · text field (auto-grow) · 🎤 mic · ➤ send.
- **Mic recording state:** field becomes a **waveform + timer (0:06) + red stop** button — polished, not jarring.

### 2.4 Live Summary panel (right on desktop / bottom-sheet on mobile)
- Org logo + complaint **type** + **priority badge** (color-coded).
- **Vertical stepper / checklist** — steps tick green as completed.
- Captured fields appear live (description, contact).
- **Location mini-map thumbnail** + **photo thumbnail**.
- **"Submit complaint"** primary button (active at the Review step).

### 2.5 Review → Submitting → Success
- **Review card**: full summary + per-field Edit links + **Confirm & submit**.
- **Submitting**: animated loader ("Filing your complaint…").
- **Success "receipt" screen** (premium):
  - ✅ animated check, big **Complaint ID** (with copy button), **priority**, **SLA
    deadline** ("Expected by …"), **Download PDF**, **Track status**, **File another**.
  - Critical / gas-leak → **red safety banner** pinned at the top.

---

## 3. States to design (every data view)
- **Loading**: org list skeleton; "typing…"; submitting loader.
- **Empty**: fresh conversation ("Describe your problem to get started").
- **Error**: send failed / network — inline retry.
- **Disabled / finished**: after submission the composer is disabled.
- **Degraded**: voice unavailable (no key) → mic hidden, typing still works.

---

## 4. Visual style
- Clean, airy; rounded-2xl cards; soft shadows; subtle brand gradient accents (match the landing page).
- **Micro-animations**: cards slide/fade in, checkmarks pop, stepper fills, typing dots.
- **Dark + light** modes (same design tokens as the rest of the app).
- **Accessible (WCAG 2.1 AA)**: visible focus rings, `aria-live` for new messages, keyboard-operable cards & chips, labeled icon buttons.

---

## 5. Alternative directions
- **B) Single-column + inline cards** (no side panel; summary collapses to a top progress
  bar). Simpler, fully mobile-first, easiest to build.
- **C) Wizard-first** — large stepper, each step a full polished screen (less chat, more
  guided form). Cleanest for non-technical citizens.

**Recommended: A** on desktop (auto-collapses to B on mobile).

---

## 6. Frames to deliver (Figma)
1. Chat — **Describe** step (chips / text)
2. Chat — **Location** inline map card (summary panel filling)
3. Chat — **Photo** card
4. Chat — **Duplicate warning** card
5. **Review** card
6. **Success receipt** — normal **and** Critical/gas-leak variant
7. **Mobile** versions of 1–6
8. **Light + dark** for all

---

## 7. Design tokens (match the coded app)
- primary = blue · success = green · warning = amber · danger = red · info = cyan.
- radii: cards `rounded-2xl` (~16px), buttons `rounded-md/xl`.
- typography: system sans; H1 3xl bold, H2 2xl, body base, captions xs uppercase.
- spacing: 4px grid. Dark mode required.

*(The backend supports all of this today — no API changes are needed for this redesign.)*
