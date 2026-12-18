import { DiscoveryCategory, DiscoveryItem } from "@/types/lens";

export const DISCOVERY_CATEGORIES: DiscoveryCategory[] = [
  "All",
  "Architecture",
  "Interiors",
  "Landscapes",
  "Technology",
  "Fashion",
  "Design",
  "Nature",
  "Art",
];

export const RECENT_SEARCHES: string[] = [
  "Brutalist concrete",
  "Nordic travertine loft",
  "Modular synthesizer",
  "Wool trench coat",
  "Basalt coastline",
];

export const DEMO_ITEMS: DiscoveryItem[] = [
  {
    id: "arch-brutalist-pavilion",
    title: "Monolith Concrete Pavilion in Late Sun",
    category: "Architecture",
    source: "archjournal.example",
    sourceUrl: "https://archjournal.example/monolith-pavilion",
    imageSrc: "/demo/arch-brutalist-pavilion.jpg",
    width: 864,
    height: 1152,
    alt: "Minimalist brutalist concrete pavilion illuminated by warm golden-hour shadows",
    tags: ["brutalist", "concrete", "shadow", "minimal", "pavilion"],
    palette: ["#2E2D2B", "#C89B6E", "#6F6D68"],
  },
  {
    id: "interior-nordic-loft",
    title: "Travertine & Linen Quiet Living Room",
    category: "Interiors",
    source: "atelierliving.example",
    sourceUrl: "https://atelierliving.example/travertine-loft",
    imageSrc: "/demo/interior-nordic-loft.jpg",
    width: 864,
    height: 1152,
    alt: "Dark-toned Scandinavian loft interior with linen sofa, travertine table, and floor lamp",
    tags: ["scandinavian", "travertine", "linen", "lamp", "loft"],
    palette: ["#242322", "#B5A897", "#7A6F62"],
  },
  {
    id: "landscape-misty-dolomites",
    title: "Alpine Ridge Emerging Above Morning Fog",
    category: "Landscapes",
    source: "fieldnotes.example",
    sourceUrl: "https://fieldnotes.example/alpine-ridge-fog",
    imageSrc: "/demo/landscape-misty-dolomites.jpg",
    width: 1152,
    height: 864,
    alt: "Jagged alpine mountain peaks rising above low morning mist in muted slate tones",
    tags: ["mountains", "alpine", "mist", "slate", "ridge"],
    palette: ["#1F262E", "#5C6B78", "#A3AEB7"],
  },
  {
    id: "tech-mechanical-synth",
    title: "Anodized Tactile Field Synthesizer",
    category: "Technology",
    source: "industrialform.example",
    sourceUrl: "https://industrialform.example/tactile-synth",
    imageSrc: "/demo/tech-mechanical-synth.jpg",
    width: 1024,
    height: 1024,
    alt: "Matte black and brushed aluminum tactile synthesizer with knurled dials and amber LEDs",
    tags: ["synthesizer", "hardware", "aluminum", "tactile", "audio"],
    palette: ["#18191D", "#4D5057", "#D98A3C"],
  },
  {
    id: "fashion-editorial-coat",
    title: "Structured Charcoal Wool Overcoat Study",
    category: "Fashion",
    source: "formaedit.example",
    sourceUrl: "https://formaedit.example/charcoal-overcoat",
    imageSrc: "/demo/fashion-editorial-coat.svg",
    width: 800,
    height: 1120,
    alt: "Minimalist editorial silhouette of a tailored charcoal wool trench coat in an arched courtyard",
    tags: ["outerwear", "wool", "tailoring", "charcoal", "lookbook"],
    palette: ["#1E2024", "#46494F", "#9E9D98"],
  },
  {
    id: "design-ceramic-vessels",
    title: "Raw Stoneware Vessels on Dark Basalt",
    category: "Design",
    source: "objectarchive.example",
    sourceUrl: "https://objectarchive.example/stoneware-vessels",
    imageSrc: "/demo/design-ceramic-vessels.jpg",
    width: 864,
    height: 1152,
    alt: "Sculptural matte stoneware ceramic vessels arranged on dark basalt stone",
    tags: ["ceramics", "stoneware", "craft", "matte", "minimal"],
    palette: ["#202022", "#8B8178", "#C8C1B8"],
  },
  {
    id: "nature-botanical-fern",
    title: "Rain-Kissed Tropical Fern Canopy",
    category: "Nature",
    source: "botanica.example",
    sourceUrl: "https://botanica.example/tropical-fern-canopy",
    imageSrc: "/demo/nature-botanical-fern.svg",
    width: 800,
    height: 1040,
    alt: "Moody fine-art botanical study of dark emerald tropical fern fronds with dew droplets",
    tags: ["botanical", "fern", "emerald", "macro", "foliage"],
    palette: ["#111C16", "#2B4A38", "#658A71"],
  },
  {
    id: "art-abstract-monolith",
    title: "Plaster Relief & Travertine Plinth Study",
    category: "Art",
    source: "kunsthalle.example",
    sourceUrl: "https://kunsthalle.example/plaster-relief",
    imageSrc: "/demo/art-abstract-monolith.jpg",
    width: 756,
    height: 1344,
    alt: "Contemporary gallery photograph of textured monochrome plaster canvas and travertine plinth",
    tags: ["sculpture", "plaster", "gallery", "monochrome", "texture"],
    palette: ["#242321", "#9C8E7A", "#DCD5C9"],
  },
  {
    id: "arch-tokyo-alley-night",
    title: "Lantern Glow After Rain, Yanaka Alley",
    category: "Architecture",
    source: "nocturnepress.example",
    sourceUrl: "https://nocturnepress.example/yanaka-alley",
    imageSrc: "/demo/arch-tokyo-alley-night.svg",
    width: 800,
    height: 1160,
    alt: "Quiet rain-slicked Tokyo side alley at dusk with warm paper lanterns reflecting on asphalt",
    tags: ["tokyo", "dusk", "rain", "street", "lantern"],
    palette: ["#16181F", "#3B4252", "#D99252"],
  },
  {
    id: "interior-studio-library",
    title: "Walnut Reading Room & Brass Task Light",
    category: "Interiors",
    source: "dwellnotes.example",
    sourceUrl: "https://dwellnotes.example/walnut-library",
    imageSrc: "/demo/interior-studio-library.svg",
    width: 1200,
    height: 860,
    alt: "Mid-century walnut wood library and reading nook with brass desk lamp and leather chair",
    tags: ["walnut", "library", "midcentury", "brass", "reading"],
    palette: ["#241B15", "#6B4C35", "#C79E63"],
  },
  {
    id: "design-bauhaus-chair",
    title: "Tubular Steel Lounge in Raw Gallery",
    category: "Design",
    source: "modernistindex.example",
    sourceUrl: "https://modernistindex.example/tubular-lounge",
    imageSrc: "/demo/design-bauhaus-chair.svg",
    width: 800,
    height: 1000,
    alt: "Minimalist tubular chrome steel and black leather Bauhaus chair in sunlit concrete room",
    tags: ["bauhaus", "chair", "chrome", "leather", "furniture"],
    palette: ["#222327", "#7D7F85", "#C4C2BC"],
  },
  {
    id: "nature-basalt-coast",
    title: "Volcanic Sea Stacks in Atlantic Swell",
    category: "Nature",
    source: "northarchive.example",
    sourceUrl: "https://northarchive.example/basalt-coast",
    imageSrc: "/demo/nature-basalt-coast.svg",
    width: 760,
    height: 1240,
    alt: "Dark volcanic basalt sea stacks rising out of misty North Atlantic waves under overcast sky",
    tags: ["ocean", "basalt", "coast", "waves", "atlantic"],
    palette: ["#1A1F24", "#48545E", "#9AA5AD"],
  },
];

export function filterDiscoveryItems(
  items: DiscoveryItem[],
  options: {
    query: string;
    category: DiscoveryCategory;
    onlySaved?: boolean;
    savedIds?: Set<string>;
  }
): DiscoveryItem[] {
  const normalizedQuery = options.query.trim().toLowerCase();

  return items.filter((item) => {
    if (options.onlySaved && options.savedIds && !options.savedIds.has(item.id)) {
      return false;
    }

    if (options.category !== "All" && item.category !== options.category) {
      return false;
    }

    if (!normalizedQuery) {
      return true;
    }

    const haystack = [
      item.title,
      item.category,
      item.source,
      item.alt,
      ...item.tags,
    ]
      .join(" ")
      .toLowerCase();

    return haystack.includes(normalizedQuery);
  });
}

export function getRelatedItems(
  target: DiscoveryItem,
  items: DiscoveryItem[],
  limit = 8
): DiscoveryItem[] {
  const targetTags = new Set(target.tags);

  return items
    .filter((candidate) => candidate.id !== target.id)
    .map((candidate) => {
      let score = candidate.category === target.category ? 3 : 0;
      for (const tag of candidate.tags) {
        if (targetTags.has(tag)) score += 1;
      }
      return { candidate, score };
    })
    .sort((a, b) => b.score - a.score)
    .slice(0, limit)
    .map((entry) => entry.candidate);
}
