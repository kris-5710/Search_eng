export type DiscoveryCategory =
  | "All"
  | "Architecture"
  | "Interiors"
  | "Landscapes"
  | "Technology"
  | "Fashion"
  | "Design"
  | "Nature"
  | "Art";

export type NavSection =
  | "discover"
  | "visual"
  | "web"
  | "social"
  | "collections"
  | "saved";

export interface DiscoveryItem {
  id: string;
  title: string;
  category: Exclude<DiscoveryCategory, "All">;
  source: string;
  sourceUrl: string;
  imageSrc: string;
  width: number;
  height: number;
  alt: string;
  tags: string[];
  palette: string[];
}

export interface UploadedPreview {
  name: string;
  previewUrl: string;
  sizeBytes: number;
}
