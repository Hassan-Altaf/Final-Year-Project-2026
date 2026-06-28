# Frontend — Complaint Management System

React 18 + Vite + TypeScript. A single monorepo app with a token-driven design
system, role-based routing, and the shared infrastructure (typed API client,
React Query, Zustand, error/loading/empty patterns) every later UI phase builds on.

## Stack
- **Vite + React + TypeScript** (path alias `@` → `src/`)
- **Tailwind CSS** with CSS-variable design tokens (dark-mode ready) + `cva`
- **React Router** (role-based routes) + **Framer Motion** (page/overlay transitions)
- **React Query** (server state) + **Zustand** (theme / UI / stub-auth)
- **axios** typed client → API gateway, with JWT-stub + correlation-id interceptors
- **lucide-react** icons

## Structure
```
src/
  app/            router, layouts (dashboard/public shells), providers
  design-system/  tokens, ThemeProvider, primitives (Button, Input, Dialog, DataTable, Toast, …)
  modules/        citizen (public) · authority · admin  landing screens
  shared/         api, hooks, store, utils, types, components, assets
```

## Prerequisites
- Node.js 18+ (detected: v24) and npm.

## Setup & run
```bash
cd frontend
npm install
cp .env.example .env        # PowerShell: Copy-Item .env.example .env
npm run dev                 # → http://localhost:5173
```
Other scripts: `npm run build` (type-check + production bundle), `npm run preview`,
`npm run typecheck`.

## How it connects to the backend
- `VITE_API_BASE_URL` (default `http://localhost:8000`) points at the **API gateway**.
- The gateway's CORS config already allows `http://localhost:5173`.
- The citizen landing page shows a **live "Backend connectivity" card** that calls
  the gateway via the typed client — green when the backend is running
  (`scripts\start.ps1` from the repo root), with a friendly error + retry when it isn't.

## Auth in Phase 1
Authentication is **stubbed**. Use the **role switcher** (top-right of the dashboards)
or the **stub sign-in** at `/login` to move between the citizen, authority and admin
experiences. Real JWT auth against `auth-service` lands in Phase 2.

## Routes
| Path          | Access            | Layout          |
|---------------|-------------------|-----------------|
| `/` → `/citizen` | public         | Public          |
| `/login`      | public            | —               |
| `/authority`  | role: authority   | Dashboard shell |
| `/admin`      | role: admin       | Dashboard shell |
| `*`           | —                 | 404             |
