# Lens Search Engine

An independent, lightweight, open-source visual and web discovery search platform.

## Project Goals

Lens Search Engine is being built incrementally as a self-hosted, privacy-respecting discovery engine with:

- **Pinterest-Style Visual Discovery Feed**: Responsive masonry image cards with infinite scrolling and touch-friendly interactions.
- **Independent Web Crawler & Search Index**: Polite, standards-compliant crawling (`robots.txt`, rate limiting) paired with a searchable local index.
- **AI-Powered Visual Similarity Search**: Local, open-source visual embeddings and similarity retrieval without paid search APIs, paid AI APIs, or managed AI services.
- **Public-Content Social Search**: Indexing publicly accessible content only where legally and technically permitted.
- **Collections, Bookmarks & Related Content**: User-curated boards, saved items, and visual/semantic related-item discovery.
- **Mobile-First Responsive Web & Future PWA**: A single responsive web application supporting desktop, tablet, and mobile viewports from day one, structured for future Progressive Web App (PWA) installation and offline support.

## Target Development Environment

- **OS**: Windows 11
- **Hardware Constraint**: 4 GB RAM (low-memory footprint is a first-class architectural constraint), 238 GB free disk
- **Node.js / npm**: 26.13.1 / 11.20.0
- **Python**: 3.14.7
- **Git**: 2.55.0
- **Containerization**: No Docker Desktop initially (native lightweight local processes)

## Repository Structure

```text
lens-search-engine/
├── frontend/               # Next.js mobile-first responsive web app (future PWA)
│   ├── public/icons/       # Static assets & future PWA icons
│   └── src/
│       ├── app/            # App Router pages (feed, search, detail, collections, offline)
│       ├── components/     # Modular UI (layout, feed, search, collections)
│       ├── lib/            # API client, responsive & PWA helpers
│       └── styles/         # Design tokens and responsive rules
├── backend/                # Python FastAPI modular API & worker services
│   ├── app/
│   │   ├── api/v1/         # Versioned REST endpoints
│   │   ├── core/           # Configuration, logging, resource limits
│   │   ├── db/             # Database adapter (SQLite now, PostgreSQL-ready)
│   │   ├── models/         # Persistence models
│   │   ├── schemas/        # Pydantic validation & response schemas
│   │   ├── services/       # Business logic (feed, search, collections)
│   │   ├── crawler/        # Polite web crawler & metadata extractor
│   │   └── ml/             # Open-source visual embedding & similarity adapters
│   └── tests/              # Backend test suite
├── data/                   # Local runtime data (ignored by Git except .gitkeep)
│   ├── db/                 # Local SQLite database files
│   ├── cache/              # Optimized thumbnails & crawl cache
│   ├── models/             # Local open-source model weights (approval required)
│   └── datasets/           # Local seed & evaluation datasets
├── docs/                   # Architecture, roadmap, and development guidelines
├── .env.example            # Safe environment template (no real secrets)
├── .gitignore              # Ignore rules for Windows, Node, Python, DBs, models
└── README.md               # Project overview
```

## Documentation

- [System Architecture](docs/architecture.md)
- [Implementation Roadmap](docs/roadmap.md)
- [Development Guidelines](docs/development-guidelines.md)

## Current Status

**Phase 0 — Project Initialization**: Directory structure and foundational documentation are in place. No dependencies, models, or application features have been installed or built yet.
