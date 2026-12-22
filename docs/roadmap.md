# Lens Search Engine — Incremental Implementation Roadmap

Each phase produces a working, testable slice of the system. No phase begins until the previous phase passes its verification checks, including **mobile, tablet, and desktop** viewport testing for all UI work.

---

## Phase 0: Project Foundation (Current)
- **Scope**: Repository layout, architecture documentation, roadmap, development guidelines, `.gitignore`, and `.env.example`.
- **No dependencies installed, no models downloaded, no features built yet.**
- **Exit Criteria**: Clean directory scaffold verified; zero existing workspace files overwritten.

---

## Phase 1: Minimal App Shell & Health Verification
- **Backend**:
  - Minimal FastAPI app with configuration loader, `/api/v1/health` endpoint, and SQLite connection check.
  - Basic pytest health test.
- **Frontend**:
  - Minimal Next.js App Router setup with design tokens and responsive layout shell.
  - Desktop sidebar navigation + mobile bottom navigation bar + placeholder feed/search/collections routes.
- **Verification**:
  - Backend unit test passes; `/api/v1/health` returns `200 OK`.
  - Responsive shell verified at mobile (`375px`), tablet (`768px`), and desktop (`1280px+`) widths with zero horizontal overflow.

---

## Phase 2: Responsive Masonry Feed & Image Detail View
- **Backend**:
  - SQLite schema for `items` (URL, title, source domain, width, height, thumbnail path, metadata) and seed ingestion script for a small local test dataset.
  - Cursor/page-based `/api/v1/feed` and `/api/v1/items/{id}` endpoints + local thumbnail optimizer.
- **Frontend**:
  - Pinterest-style responsive masonry grid with aspect-ratio-safe cards, skeleton loading states, and infinite scroll.
  - Touch-friendly card actions and responsive Image Detail page.
- **Verification**:
  - API pagination and detail tests pass.
  - Masonry columns, card tap targets, loading skeletons, and detail layout verified on mobile, tablet, and desktop viewports.

---

## Phase 3: Text Search & Local Web Index
- **Backend**:
  - SQLite FTS5 virtual table and indexing service for titles, descriptions, domains, and tags.
  - `/api/v1/search?q=...` endpoint with clean repository abstraction (PostgreSQL `tsvector`-migratable).
- **Frontend**:
  - Responsive search bar and results grid, filter chips in a mobile-friendly horizontal scroller/bottom sheet, and empty/error states.
- **Verification**:
  - Search relevance and edge-case tests pass; mobile/tablet/desktop search UX verified.

---

## Phase 4: Collections, Bookmarks & Related Content (Metadata-Based)
- **Backend**:
  - SQLite tables for `collections` and `collection_items` plus CRUD endpoints.
  - Initial tag/domain-based related-content query for item detail pages.
- **Frontend**:
  - One-tap bookmarking on masonry cards, mobile bottom-sheet collection picker, and responsive Collections management pages.
- **Verification**:
  - Collection CRUD integration tests pass; touch interactions and board views verified across viewports.

---

## Phase 5: Polite Web Crawler & Public-Content Ingestion
- **Backend**:
  - Async polite crawler respecting `robots.txt`, crawl-delay, per-host rate limits, and `MAX_WORKER_CONCURRENCY`.
  - Metadata + image extractor with strict MIME/size validation and thumbnail caching.
  - Public-content social/feed adapter strictly limited to legally and technically permitted public endpoints (RSS/Atom, public oEmbed, open feeds).
- **Frontend**:
  - Source attribution badges and crawl status/admin summary view (lightweight).
- **Verification**:
  - Crawler unit tests with mocked HTML/`robots.txt` fixtures verify politeness, deduplication, and low memory usage.

---

## Phase 6: Open-Source Visual Similarity Search
- **Approval Gate**: Request explicit user approval before installing ML runtime dependencies (e.g., `onnxruntime` / `pillow` / `numpy`) or downloading a lightweight open-source model.
- **Milestone 4.1 Foundation**: The local index must use a deterministic, dependency-light histogram/edge extractor first. Store checksummed vectors in SQLite behind a replaceable `VisualFeatureExtractor` interface; defer pretrained model downloads until the baseline is measured.
- **Portability**: Six SVG demo assets have pre-rasterized PNG counterparts for backend indexing. The original SVG files remain for frontend rendering; the backend indexes only JPEG and PNG files and has no Cairo/native graphics runtime dependency.
- **Milestone 4.2 Visual Search API**: Accept in-memory JPEG, PNG and supported WebP uploads, validate MIME and decoded format, compare normalized histogram/edge vectors with SQLite records using cosine similarity, and return ranked discovery items.
- **Backend**:
  - Embedding generator with lazy model loading and memory cap safeguards.
  - Vector similarity adapter (in-process exact search first; clean interface for future `pgvector`/HNSW migration).
  - `/api/v1/search/visual` multipart image upload endpoint and vector-backed related items on `/api/v1/items/{id}`.
- **Frontend**:
  - Visual search upload UI supporting desktop drag-and-drop plus mobile gallery and camera capture (`accept="image/*" capture`).
- **Verification**:
  - Embedding determinism and top-K similarity tests pass within 4 GB RAM budget; mobile upload/camera trigger and results grid verified.

---

## Phase 7: PWA Installation & Offline Support
- **Frontend**:
  - `manifest.webmanifest`, multi-size app icons, install prompt readiness, service worker caching for app shell + recently viewed/bookmarked thumbnails, and an `/offline` fallback page.
- **Verification**:
  - Lighthouse / PWA manifest and offline fallback verification on desktop and mobile emulation.

---

## Phase 8: Scalability Migration (When Needed)
- Migrate persistence adapter from SQLite to PostgreSQL via `DATABASE_URL`.
- Migrate vector index adapter from local exact search to `pgvector` or an external vector store.
- Optional containerization (`Dockerfile` / Compose) once running on higher-RAM hardware.
