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

export type InternetDiscoveryProvider =
  | "wikimedia_commons"
  | "wikipedia"
  | "wikidata";

export type InternetDiscoveryKind =
  | "image"
  | "article"
  | "entity"
  | "website";

export interface InternetDiscoveryResult {
  provider: InternetDiscoveryProvider;
  providerItemId: string;
  kind: InternetDiscoveryKind;
  title: string;
  description?: string | null;
  sourceUrl: string;
  imageUrl?: string | null;
  thumbnailUrl?: string | null;
  attribution?: string | null;
  license?: string | null;
  licenseUrl?: string | null;
}

export interface InternetDiscoveryResponse {
  items: InternetDiscoveryResult[];
  total: number;
}

export interface InternetBookmark extends InternetDiscoveryResult {
  bookmarkedAt: string;
}

export interface InternetBookmarkResponse {
  items: InternetBookmark[];
  total: number;
}

export interface Collection {
  id: number;
  name: string;
  description: string | null;
  ownerId: string;
  itemCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface CollectionListResponse {
  items: Collection[];
  total: number;
}

export interface CollectionCreatePayload {
  name: string;
  description?: string | null;
}

export interface CollectionUpdatePayload {
  name?: string;
  description?: string | null;
}

export interface LocalCollectionItemSnapshot {
  provider: null;
  providerItemId: null;
  kind: "local";
  title: string;
  description: string | null;
  sourceUrl: string;
  imageUrl: string | null;
  thumbnailUrl: string | null;
  attribution: string | null;
  license: null;
  licenseUrl: null;
  category: DiscoveryCategory;
  imageSrc: string;
  width: number;
  height: number;
  alt: string;
  tags: string[];
  palette: string[];
}

export type InternetCollectionItemSnapshot =
  InternetDiscoveryResult;

export type CollectionItemSnapshot =
  | LocalCollectionItemSnapshot
  | InternetCollectionItemSnapshot;

export type CollectionItemType = "local" | "internet";

export interface CollectionItem {
  membershipId: number;
  collectionId: number;
  ownerId: string;
  itemType: CollectionItemType;
  itemRef: string;
  position: number;
  snapshot: CollectionItemSnapshot;
  createdAt: string;
}

export interface CollectionItemListResponse {
  items: CollectionItem[];
  total: number;
}

export interface CollectionDetailResponse extends Collection {
  items: CollectionItem[];
}

export interface LocalCollectionItemAddPayload {
  itemType: "local";
  itemRef: `local:${string}`;
  snapshot?: never;
}

export interface InternetCollectionItemAddPayload {
  itemType: "internet";
  itemRef: `internet:${InternetDiscoveryProvider}:${string}`;
  snapshot: InternetCollectionItemSnapshot;
}

export type CollectionItemAddPayload =
  | LocalCollectionItemAddPayload
  | InternetCollectionItemAddPayload;
