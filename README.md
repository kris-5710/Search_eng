# Lens Search Engine

A local-first, Pinterest-style visual discovery and search project combining a responsive image feed, local visual similarity search, public-web discovery, bookmarks, and collections. Built incrementally with open-source components and without paid search or AI APIs.

> **Status:** The responsive web app, histogram-based visual search, public discovery providers, persistent discovery cache and bookmarks, and collections/boards are implemented. SigLIP 2 semantic image/text inference has been validated in a separate experiment, but is **not integrated into application search yet**.

## Features

### Implemented
- Responsive Next.js/React discovery feed with category filters and image cards.
- Local visual search for uploaded JPEG, PNG, and WebP images.
- Demo-image visual indexing using a deterministic 128-dimensional color and edge histogram.
- Cosine-similarity ranking over stored local visual features.
- Public discovery via Wikimedia Commons, Wikipedia, and Wikidata APIs.
- Discovery result ranking and deduplication.
- SQLite-backed discovery cache with query normalization, expiration, and stale-result fallback.
- Persistent internet discovery bookmarks.
- Persistent collections/boards with create, edit, delete, and item membership support for local and internet items.
- FastAPI REST backend, SQLite persistence, health endpoint, and automated backend tests.

### Experimental: SigLIP 2 semantic inference
In a separate Git-ignored Python 3.14 ML environment, quantized SigLIP 2 Base ONNX vision and text models have been tested with CPU ONNX Runtime. Experiments verified:
- 768-dimensional image and text embeddings.
- Tokenizer configuration, 64-token inputs, EOS handling, and right padding.
- Batch image inference and normalized cosine similarity.
- Cross-modal text-to-image ranking across 10 demo images.
- A 12-query ranking evaluation with useful broad matches and weaknesses on fine-grained objects and visually similar scenes.

This is a compatibility and small-dataset experiment—not a production semantic search feature or broad accuracy benchmark. Semantic embeddings are not stored in the app database or used by its API/frontend. The existing histogram search remains the implemented visual-search engine.

## Architecture

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | Next.js App Router, React, TypeScript, Tailwind CSS | Responsive feed, search, collections |
| Backend | Python, FastAPI | REST API and discovery/search services |
| Persistence | SQLite | Local items, feature vectors, cache, bookmarks, collections |
| Image processing | Pillow | Decode, validate, preprocess images |
| Experimental ML | Python 3.14, ONNX Runtime, NumPy, Tokenizers | Standalone SigLIP inference/evaluation only |

## Current visual search

The implemented baseline decodes and validates an image, extracts 128 color and grayscale-edge histogram features, normalizes the vector, then ranks indexed local demo items using cosine similarity. The upload API accepts JPEG/PNG/WebP, limits uploads to 5 MB, and validates decoded content. Feature extraction also guards against excessive image dimensions.

Histogram similarity is lightweight and deterministic, but it is not semantic understanding and cannot reliably identify objects, scenes, or text concepts.

## Public discovery

The discovery API queries supported public endpoints (Wikimedia Commons, Wikipedia, Wikidata); it is not an unrestricted web or social-media crawler. Results include source metadata and, where supplied by Wikimedia Commons, image and license/attribution information. Results are ranked, deduplicated, and cached locally.

Lens does not currently provide universal reverse-image search or broad indexing of Instagram, TikTok, X, Facebook, or login-protected platforms. Future ingestion must respect provider terms, copyright, robots rules, rate limits, and access restrictions.

## API overview

All routes are mounted under `/api/v1`.

| Endpoint | Purpose |
|---|---|
| `GET /api/v1/health` | Backend/database health |
| `GET /api/v1/feed` | Local discovery feed with query/category and pagination |
| `POST /api/v1/search/visual` | Image upload and local histogram similarity search |
| `GET /api/v1/discovery/search?q=...` | Public provider discovery |
| `GET /api/v1/internet-bookmarks` | List saved discovery bookmarks |
| `POST /api/v1/internet-bookmarks` | Save a discovery item |
| `DELETE /api/v1/internet-bookmarks/{id}` | Remove a bookmark |
| `/api/v1/collections` | Create, list, update, and delete collections |
| `/api/v1/collections/{id}/items` | Manage collection membership |

Interactive API docs: `http://127.0.0.1:8000/docs` when the backend is running.

## Getting started

### Prerequisites
- Git
- Node.js 22 or newer and npm
- Python 3.14 or 3.15
- PowerShell on Windows (or equivalent shell on macOS/Linux)

### 1. Clone
```bash
git clone https://github.com/kris-5710/Search_eng.git
cd Search_eng
```

### 2. Backend setup (PowerShell, from repository root)
```powershell
cd backend
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cd ..
```
If Python 3.14 is not installed, substitute another installed compatible version. On macOS/Linux, use `python3 -m venv .venv` and `source .venv/bin/activate`.

### 3. Frontend setup
```powershell
cd frontend
npm install
```
Create `frontend/.env.local` if needed:
```dotenv
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000/api/v1
```
Then return to the repository root with `cd ..`.

### 4. Run backend
In a terminal from the repository root:
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
API: `http://127.0.0.1:8000`; docs: `http://127.0.0.1:8000/docs`.

### 5. Run frontend
Open a second terminal from the repository root:
```powershell
cd frontend
npm run dev
```
Open `http://localhost:3000`.

## Configuration

Backend settings are read from process environment variables. Common settings:

| Variable | Default | Purpose |
|---|---|---|
| `BACKEND_HOST` | `127.0.0.1` | Backend bind host |
| `BACKEND_PORT` | `8000` | Backend port |
| `ALLOWED_ORIGINS` | Local Next.js origins | CORS allowlist |
| `DATABASE_URL` | Local SQLite URL | Database connection |
| `DISCOVERY_CACHE_TTL_SECONDS` | `86400` | Discovery cache lifetime |

See [`.env.example`](.env.example) for the wider configuration template. The backend configuration module does not itself load dotenv files; ensure variables are set in the process environment.

## Tests and checks

Backend (from `backend/`, with its virtual environment active):
```powershell
python -m pytest
```

Frontend:
```powershell
cd frontend
npm run lint
npm run typecheck
npm run build
```
Run backend and frontend checks separately. Avoid pointing tests at important personal data.

## Experimental ML workspace

Compatibility tests and downloaded SigLIP ONNX artifacts are local-only: scripts live under `backend/.venv-ml/` and model files under `backend/models/siglip2/`. These directories are Git-ignored and are not included in repository clones or normal app setup.

Standalone experiments cover model loading, graph inspection, preprocessing, tokenizer validation, image/text embeddings, cross-modal similarity, and prompt-ranking evaluation. Do not assume model files exist after cloning. Model downloads, licensing checks, larger benchmarks, and integration design are separate tasks before enabling semantic search.

## Limitations
- Histogram visual similarity is sensitive to colors, composition, and edges; it does not understand image semantics.
- SigLIP inference is validated separately but not integrated into the app.
- Ranking evaluation uses a small curated demo dataset, not a general benchmark.
- Public discovery is limited to current providers and their public APIs.
- No general-purpose crawler or universal social-media search is implemented.
- No production object detection or region localization exists.
- Authentication and multi-user accounts are not implemented; collections use a default local owner.
- PWA/offline support and a native Android companion are future directions, not completed features.

## Roadmap
1. Compare quantized and higher-precision SigLIP variants for retrieval quality and resource cost.
2. Expand and diversify semantic evaluation data.
3. Design a separate semantic feature/index schema while preserving histogram search as fallback.
4. Integrate semantic image and text search behind tested service boundaries.
5. Improve retrieval quality, caching, and UX through benchmarks.
6. Explore object detection/region search, PWA, and mobile capabilities after semantic search stabilizes.

See [system architecture](docs/architecture.md) and [implementation roadmap](docs/roadmap.md). Those planning docs may include intended future architecture; this README distinguishes current features from planned work.

## Repository structure

```text
Search_eng/
├── frontend/              # Next.js responsive web app
│   ├── public/demo/       # Demo images used by feed and local index
│   └── src/
│       ├── app/           # App Router pages
│       ├── components/    # Feed, search, layout, collections UI
│       └── lib/           # API client and helpers
├── backend/
│   ├── app/
│   │   ├── api/v1/        # FastAPI routes
│   │   ├── core/          # Runtime configuration
│   │   ├── db/            # SQLite connection/schema
│   │   ├── ml/            # Histogram feature extraction
│   │   ├── schemas/       # API schemas
│   │   └── services/      # Feed, search, discovery, cache, collections
│   └── tests/              # Backend automated tests
├── data/                   # Local runtime data (Git-ignored except placeholders)
├── docs/                   # Architecture, roadmap, development guidelines
├── .env.example            # Configuration template
└── README.md
```

## License and contributions

Check the repository license and contribution guidance before redistributing code, model artifacts, or third-party media. SigLIP model files are not committed here; review the model's own license and terms before downloading or redistributing them.
