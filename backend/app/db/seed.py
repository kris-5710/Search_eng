import json
from contextlib import closing
from app.db.database import get_db_connection


DEMO_ITEMS = [
    {
        "id": "arch-brutalist-pavilion",
        "title": "Monolith Concrete Pavilion in Late Sun",
        "category": "Architecture",
        "source": "archjournal.example",
        "source_url": "https://archjournal.example/monolith-pavilion",
        "image_src": "/demo/arch-brutalist-pavilion.jpg",
        "width": 864,
        "height": 1152,
        "alt": "Minimalist brutalist concrete pavilion illuminated by warm golden-hour shadows",
        "tags": ["brutalist", "concrete", "shadow", "minimal", "pavilion"],
        "palette": ["#2E2D2B", "#C89B6E", "#6F6D68"],
    },
    {
        "id": "interior-nordic-loft",
        "title": "Travertine & Linen Quiet Living Room",
        "category": "Interiors",
        "source": "atelierliving.example",
        "source_url": "https://atelierliving.example/travertine-loft",
        "image_src": "/demo/interior-nordic-loft.jpg",
        "width": 864,
        "height": 1152,
        "alt": "Dark-toned Scandinavian loft interior with linen sofa, travertine table, and floor lamp",
        "tags": ["scandinavian", "travertine", "linen", "lamp", "loft"],
        "palette": ["#242322", "#B5A897", "#7A6F62"],
    },
    {
        "id": "landscape-misty-dolomites",
        "title": "Alpine Ridge Emerging Above Morning Fog",
        "category": "Landscapes",
        "source": "fieldnotes.example",
        "source_url": "https://fieldnotes.example/alpine-ridge-fog",
        "image_src": "/demo/landscape-misty-dolomites.jpg",
        "width": 1152,
        "height": 864,
        "alt": "Jagged alpine mountain peaks rising above low morning mist in muted slate tones",
        "tags": ["mountains", "alpine", "mist", "slate", "ridge"],
        "palette": ["#1F262E", "#5C6B78", "#A3AEB7"],
    },
    {
        "id": "tech-mechanical-synth",
        "title": "Anodized Tactile Field Synthesizer",
        "category": "Technology",
        "source": "industrialform.example",
        "source_url": "https://industrialform.example/tactile-synth",
        "image_src": "/demo/tech-mechanical-synth.jpg",
        "width": 1024,
        "height": 1024,
        "alt": "Matte black and brushed aluminum tactile synthesizer with knurled dials and amber LEDs",
        "tags": ["synthesizer", "hardware", "aluminum", "tactile", "audio"],
        "palette": ["#18191D", "#4D5057", "#D98A3C"],
    },
    {
        "id": "fashion-editorial-coat",
        "title": "Structured Charcoal Wool Overcoat Study",
        "category": "Fashion",
        "source": "formaedit.example",
        "source_url": "https://formaedit.example/charcoal-overcoat",
        "image_src": "/demo/fashion-editorial-coat.svg",
        "width": 800,
        "height": 1120,
        "alt": "Minimalist editorial silhouette of a tailored charcoal wool trench coat in an arched courtyard",
        "tags": ["outerwear", "wool", "tailoring", "charcoal", "lookbook"],
        "palette": ["#1E2024", "#46494F", "#9E9D98"],
    },
    {
        "id": "design-ceramic-vessels",
        "title": "Raw Stoneware Vessels on Dark Basalt",
        "category": "Design",
        "source": "objectarchive.example",
        "source_url": "https://objectarchive.example/stoneware-vessels",
        "image_src": "/demo/design-ceramic-vessels.jpg",
        "width": 864,
        "height": 1152,
        "alt": "Sculptural matte stoneware ceramic vessels arranged on dark basalt stone",
        "tags": ["ceramics", "stoneware", "craft", "matte", "minimal"],
        "palette": ["#202022", "#8B8178", "#C8C1B8"],
    },
    {
        "id": "nature-botanical-fern",
        "title": "Rain-Kissed Tropical Fern Canopy",
        "category": "Nature",
        "source": "botanica.example",
        "source_url": "https://botanica.example/tropical-fern-canopy",
        "image_src": "/demo/nature-botanical-fern.svg",
        "width": 800,
        "height": 1040,
        "alt": "Moody fine-art botanical study of dark emerald tropical fern fronds with dew droplets",
        "tags": ["botanical", "fern", "emerald", "macro", "foliage"],
        "palette": ["#111C16", "#2B4A38", "#658A71"],
    },
    {
        "id": "art-abstract-monolith",
        "title": "Plaster Relief & Travertine Plinth Study",
        "category": "Art",
        "source": "kunsthalle.example",
        "source_url": "https://kunsthalle.example/plaster-relief",
        "image_src": "/demo/art-abstract-monolith.jpg",
        "width": 756,
        "height": 1344,
        "alt": "Contemporary gallery photograph of textured monochrome plaster canvas and travertine plinth",
        "tags": ["sculpture", "plaster", "gallery", "monochrome", "texture"],
        "palette": ["#242321", "#9C8E7A", "#DCD5C9"],
    },
    {
        "id": "arch-tokyo-alley-night",
        "title": "Lantern Glow After Rain, Yanaka Alley",
        "category": "Architecture",
        "source": "nocturnepress.example",
        "source_url": "https://nocturnepress.example/yanaka-alley",
        "image_src": "/demo/arch-tokyo-alley-night.svg",
        "width": 800,
        "height": 1160,
        "alt": "Quiet rain-slicked Tokyo side alley at dusk with warm paper lanterns reflecting on asphalt",
        "tags": ["tokyo", "dusk", "rain", "street", "lantern"],
        "palette": ["#16181F", "#3B4252", "#D99252"],
    },
    {
        "id": "interior-studio-library",
        "title": "Walnut Reading Room & Brass Task Light",
        "category": "Interiors",
        "source": "dwellnotes.example",
        "source_url": "https://dwellnotes.example/walnut-library",
        "image_src": "/demo/interior-studio-library.svg",
        "width": 1200,
        "height": 860,
        "alt": "Mid-century walnut wood library and reading nook with brass desk lamp and leather chair",
        "tags": ["walnut", "library", "midcentury", "brass", "reading"],
        "palette": ["#241B15", "#6B4C35", "#C79E63"],
    },
    {
        "id": "design-bauhaus-chair",
        "title": "Tubular Steel Lounge in Raw Gallery",
        "category": "Design",
        "source": "modernistindex.example",
        "source_url": "https://modernistindex.example/tubular-lounge",
        "image_src": "/demo/design-bauhaus-chair.svg",
        "width": 800,
        "height": 1000,
        "alt": "Minimalist tubular chrome steel and black leather Bauhaus chair in sunlit concrete room",
        "tags": ["bauhaus", "chair", "chrome", "leather", "furniture"],
        "palette": ["#222327", "#7D7F85", "#C4C2BC"],
    },
    {
        "id": "nature-basalt-coast",
        "title": "Volcanic Sea Stacks in Atlantic Swell",
        "category": "Nature",
        "source": "northarchive.example",
        "source_url": "https://northarchive.example/basalt-coast",
        "image_src": "/demo/nature-basalt-coast.svg",
        "width": 760,
        "height": 1240,
        "alt": "Dark volcanic basalt sea stacks rising out of misty North Atlantic waves under overcast sky",
        "tags": ["ocean", "basalt", "coast", "waves", "atlantic"],
        "palette": ["#1A1F24", "#48545E", "#9AA5AD"],
    },
]


def seed_database() -> None:
    with closing(get_db_connection()) as connection:
        connection.executemany(
            """
            INSERT OR IGNORE INTO items (
                id, title, category, source, source_url,
                image_src, width, height, alt, tags, palette
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    item["id"],
                    item["title"],
                    item["category"],
                    item["source"],
                    item["source_url"],
                    item["image_src"],
                    item["width"],
                    item["height"],
                    item["alt"],
                    json.dumps(item["tags"]),
                    json.dumps(item["palette"]),
                )
                for item in DEMO_ITEMS
            ],
        )

        connection.commit()


if __name__ == "__main__":
    seed_database()
    print(f"Seeded {len(DEMO_ITEMS)} demo items.")