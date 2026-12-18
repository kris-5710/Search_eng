# Lens Search Engine — Development Guidelines

These guidelines govern every implementation phase of Lens Search Engine.

## 1. Core Engineering Principles

1. **Build Incrementally**: Implement one small, vertical phase at a time. Never generate the entire application in a single pass.
2. **No Paid APIs or Managed AI Services**: Never integrate paid search APIs, paid vision/LLM APIs, or proprietary managed AI platforms. Use open-source tools and local models only.
3. **Lightweight Open-Source Stack**: Prefer minimal dependencies with low RAM and disk overhead (FastAPI, SQLite/FTS5, Next.js, ONNX Runtime CPU or compact Python libraries).
4. **Optimize for 4 GB RAM (Windows 11)**:
   - Avoid Docker Desktop in early phases.
   - Cap worker concurrency (`MAX_WORKER_CONCURRENCY=1`), crawler connections, and ML batch sizes.
   - Stream/downscale images immediately into thumbnails rather than holding large uncompressed images in memory.
   - Load AI models lazily and release unused buffers promptly.
5. **Keep Frontend & Backend Modular**:
   - Frontend communicates with backend solely through versioned REST schemas (`/api/v1/...`).
   - Database and vector search live behind clean adapter/repository interfaces so SQLite -> PostgreSQL and local similarity -> scalable vector search remain drop-in migrations.
6. **Test Every Phase Before Continuing**: Every completed phase requires passing automated tests (backend) and layout/interaction verification (frontend) before starting the next phase.
7. **Preserve Working Code**: Never overwrite, refactor, or rewrite working code unnecessarily. Make targeted, minimal edits.
8. **Approval Gates for Heavy Dependencies & Models**: Always ask for explicit user approval before installing heavy packages or downloading large AI model weights.
9. **Respectful & Legal Crawling Only**: Always obey `robots.txt`, rate limits, and terms/technical boundaries. Never bypass authentication, paywalls, or anti-bot protections.

## 2. Permanent Mobile-First Responsive & PWA Requirements

Lens Search Engine must support **desktop, tablet, and mobile phones** from the beginning as **one responsive web application** (do not create a separate Android app). Every frontend PR/phase must enforce:

1. **Mobile-First CSS & Layout**: Design base styles for narrow mobile viewports (`360px–430px`) first, then scale up cleanly to tablet (`>= 768px`) and desktop (`>= 1024px`).
2. **Adaptive Navigation**:
   - Mobile: thumb-reachable bottom navigation bar and bottom-sheet drawers.
   - Desktop: persistent sidebar navigation.
3. **Responsive Masonry Feed**: Fluid column count across breakpoints, fixed/known aspect ratios to avoid layout shift, and infinite scroll with clean loading skeletons.
4. **Touch-Friendly Controls**: Interactive buttons, card actions, and navigation items must have adequate touch targets (`>= 44×44px`) and must not rely solely on hover states (use explicit tap actions on touch devices).
5. **Responsive Search & Visual Upload**: Search input works comfortably on small screens and supports mobile gallery selection and camera capture (`<input type="file" accept="image/*" capture="environment">`) where browser support permits.
6. **Responsive Detail & Collection Flows**: Image detail pages, bookmarks, and collection boards must remain legible, unclipped, and easy to operate one-handed on mobile.
7. **Optimized Media & Loading States**: Serve appropriately sized thumbnails, lazy-load offscreen images, and show clear skeleton/empty/error states.
8. **PWA Readiness**: Keep routing, static assets, icons, and client data fetching cleanly structured so a web app manifest and service worker for installation and offline support can be layered in without rewrites.
9. **Mandatory Multi-Viewport Testing**: Verify every UI phase at **mobile (`375×812`)**, **tablet (`768×1024`)**, and **desktop (`1280×800` / `1440×900`)** widths with zero horizontal overflow.

## 3. Secrets & Repository Hygiene

- Never commit `.env` files, API keys, local SQLite databases, crawl caches, datasets, or model weights.
- Keep `.env.example` updated whenever new configuration keys are introduced, using safe placeholder values only.
