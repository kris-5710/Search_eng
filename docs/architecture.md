# Lens Search Engine — System Architecture

## 1. Architectural Overview

Lens Search Engine is designed as a modular, two-tier local-first web platform optimized to run comfortably on a **4 GB RAM Windows 11** development machine while keeping clean abstraction boundaries for future horizontal scaling.

```text
+-------------------------------------------------------------------+
|               Mobile-First Responsive Web App (Next.js)           |
|  Desktop Sidebar | Mobile Bottom Nav | Masonry Feed | Visual Input |
|  Image Detail | Collections/Bookmarks | Future PWA Service Worker  |
+---------------------------------+---------------------------------+
                                  | HTTP / JSON + Multipart Upload
                                  v
+-------------------------------------------------------------------+
|                  Modular API & Services (FastAPI)                 |
|  /api/v1/feed   /api/v1/search   /api/v1/items   /api/v1/boards   |
+-----------+-----------------------+-------------------+-----------+
            |                       |                   |
            v                       v                   v
+-------------------+   +-------------------+   +-------------------+
|  Persistence Port |   |  Vector Search    |   |  Polite Crawler   |
|  (SQLite + FTS5)  |   |  Adapter (Local)  |   |  & Media Cache    |
|  -> PostgreSQL    |   |  -> pgvector/ANN  |   |  (robots.txt/rate)|
+-------------------+   +---------+---------+   +-------------------+
                                  |
                                  v
                        +-------------------+
                        | Open-Source ML    |
                        | Embedding Engine  |
                        | (CPU / ONNX, Lazy)|
                        +-------------------+
```

## 2. Core Principles & Resource Budget (4 GB RAM)

- **No Docker Desktop Initially**: Running native Node.js and Python processes avoids VM memory overhead (typically 1.5–2+ GB for WSL2/Docker Desktop).
- **Zero Paid External APIs**: All search indexing, crawling, text search, and visual similarity rely on open-source software and local models.
- **Lazy & Bounded Execution**: Background crawling and ML embedding jobs run with strict concurrency caps (`MAX_WORKER_CONCURRENCY=1`), small batch sizes, and on-demand model loading.
- **Thumbnail-First Delivery**: Crawled or uploaded images are downscaled and cached locally (e.g., `<= 480px` wide WebP/JPEG thumbnails) so masonry scrolling stays fast and memory-efficient on mobile devices and the dev machine alike.

## 3. Frontend Architecture (`frontend/`)

A single **mobile-first, responsive Next.js application** serves desktop, tablet, and mobile phones without maintaining a separate native Android codebase.

### Navigation & Layout System
- **Mobile (`< 768px`)**: Persistent bottom navigation bar (`Home/Feed`, `Search/Visual`, `Collections`, `Saved/Profile`), single- or two-column touch-friendly masonry grid, and bottom-sheet drawers for filters and collection assignment.
- **Tablet (`768px – 1023px`)**: Adaptive 3-column masonry layout with compact top search header and collapsible navigation rail or bottom bar.
- **Desktop (`>= 1024px`)**: Persistent left sidebar navigation, expanded search bar with visual upload dropzone, and multi-column (4–5 column) masonry grid.

### Key Frontend Capabilities
- **Masonry Discovery Feed (`components/feed/`)**: Aspect-ratio-aware image cards with skeleton placeholders to prevent layout shift (CLS), infinite scroll via Intersection Observer, and >= 44×44px touch targets.
- **Responsive Search & Visual Input (`components/search/`)**: Unified text + visual search bar. Supports drag-and-drop on desktop and standard `<input type="file" accept="image/*" capture="environment">` so mobile users can pick from their gallery or take a photo directly where browser support permits.
- **Image Detail Experience**: Responsive split view on desktop (media left, metadata/actions/related grid right) and stacked scroll view on mobile, showing source attribution, tags, save-to-collection controls, and visually related items.
- **Collections & Bookmarks (`components/collections/`)**: Fast bookmark toggle on cards and full collection management usable via thumb-reachable mobile sheets.
- **Future PWA Readiness**: Clean separation of client shell, static icon paths (`public/icons/`), `manifest.webmanifest` slot, offline fallback route, and network-resilient API client so installability and offline caching of saved items can be enabled cleanly in a later phase.

## 4. Backend Architecture (`backend/`)

The FastAPI backend is strictly layered so storage, crawling, and ML engines can evolve independently:

- **`app/api/v1/`**: Thin HTTP route handlers and request validation.
- **`app/services/`**: Domain logic for discovery ranking, hybrid keyword + visual search, collections, and related-item recommendations.
- **`app/schemas/`**: Pydantic DTOs defining stable API contracts between Next.js and FastAPI.
- **`app/db/` & `app/models/`**: Repository layer built over SQLAlchemy/standard SQL abstractions.
  - **Initial Store**: SQLite (`data/db/lens.db`) with WAL mode and SQLite FTS5 for zero-daemon full-text search.
  - **Migration Path**: Swap `DATABASE_URL` to PostgreSQL and replace FTS5 queries behind the repository interface with PostgreSQL `tsvector` full-text search without changing API routes.
- **`app/crawler/`**: Polite ingestion pipeline:
  - Enforces `robots.txt` rules, per-domain crawl delays, timeouts, and content-type checks.
  - Extracts Open Graph / schema.org / image dimensions / alt text / canonical source URLs.
  - Supports public-content social search strictly where legally and technically permitted (public feeds/APIs/RSS/sitemaps without bypassing authentication or anti-bot walls).
- **`app/ml/`**: Pluggable visual similarity engine:
  - Defines an `EmbeddingProvider` interface and a `VectorIndex` interface.
  - **Initial Store**: Compact local embeddings (e.g., ONNX CPU runtime with quantized or lightweight vision models, approved before download) queried via in-process cosine similarity (`numpy` / `sqlite-vec` or binary index file).
  - **Migration Path**: Swap `VectorIndex` implementation to `pgvector`, FAISS, or Qdrant when dataset size exceeds single-machine memory.

## 5. Data & Asset Storage (`data/`)

- `data/db/`: Relational database and lightweight vector index files.
- `data/cache/`: Content-hashed optimized thumbnails and temporary crawl responses.
- `data/models/`: Locally cached open-source ML weights (never committed to Git, never downloaded without explicit user approval).
- `data/datasets/`: Small curated seed datasets for repeatable phase testing.
