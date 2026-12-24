# Frontend

React 19 + Vite + TypeScript, UI built with [Astryx](https://github.com/facebook/astryx) (Meta's design system, beta) on the neutral theme.

## Run

With the rest of the stack (from the repo root): `docker compose up`, then open http://localhost:3000.

On the host instead (backend still in Docker): `npm install && npm run dev`.

## How it talks to the backend

The browser calls `/api/*`. The Vite dev server proxies that to the backend and strips the `/api` prefix, so `/api/health` reaches `GET /health`. The proxy target is `API_PROXY_TARGET` (set to `http://api:8000` in compose), defaulting to `http://localhost:8000`.

## Astryx

- Styles are imported once in `src/index.css` (order matters); the theme provider wraps the app in `src/main.tsx`.
- No StyleX compiler plugin is set up. Astryx ships pre-built CSS, so components and `className` styling work without one; templates that need StyleX (`xstyle`, `npx astryx template ...` pages) will need the plugin added first.
- `AGENTS.md` is the Astryx guide written by `npx @astryxdesign/cli init`, for AI coding agents.
- Look up a component: `npx astryx component <Name>`. Check the setup: `npx astryx doctor --built .`

## Scripts

`npm run dev` · `npm run build` (type-check + production build) · `npm run lint` (oxlint)
