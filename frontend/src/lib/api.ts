
import type {
  Collection,
  CollectionCreatePayload,
  CollectionDetailResponse,
  CollectionItem,
  CollectionItemAddPayload,
  CollectionItemListResponse,
  CollectionListResponse,
  CollectionUpdatePayload,
  DiscoveryItem,
  InternetBookmark,
  InternetBookmarkResponse,
  InternetDiscoveryResponse,
} from "@/types/lens";

interface DiscoveryFeedResponse {
  items: DiscoveryItem[];
  total: number;
}

export interface DiscoveryFeedOptions {
  query?: string;
  category?: string;
  limit?: number;
  offset?: number;
  signal?: AbortSignal;
}

export interface VisualSearchResult extends DiscoveryItem {
  similarity: number;
}

export interface VisualSearchResponse {
  items: VisualSearchResult[];
  total: number;
}

export interface VisualSearchOptions {
  file: File;
  limit?: number;
  signal?: AbortSignal;
}

export type InternetDiscoveryProviderFilter =
  | "all"
  | "commons"
  | "wikipedia"
  | "wikidata";

export interface InternetDiscoveryOptions {
  query: string;
  limit?: number;
  providers?: InternetDiscoveryProviderFilter[];
  signal?: AbortSignal;
}

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  "http://127.0.0.1:8000/api/v1";

export async function fetchDiscoveryFeed(
  options: DiscoveryFeedOptions = {}
): Promise<DiscoveryFeedResponse> {
  const params = new URLSearchParams();
  const query = options.query?.trim();

  if (query) {
    params.set("query", query);
  }

  if (options.category && options.category !== "All") {
    params.set("category", options.category);
  }

  if (options.limit !== undefined) {
    params.set("limit", String(options.limit));
  }

  if (options.offset !== undefined) {
    params.set("offset", String(options.offset));
  }

  const queryString = params.toString();
  const url = queryString
    ? `${API_BASE_URL}/feed?${queryString}`
    : `${API_BASE_URL}/feed`;

  const response = await fetch(url, {
    cache: "no-store",
    signal: options.signal,
  });

  if (!response.ok) {
    throw new Error(
      `Failed to load discovery feed: ${response.status}`
    );
  }

  return response.json();
}

export async function searchVisualIndex(
  options: VisualSearchOptions
): Promise<VisualSearchResponse> {
  const formData = new FormData();
  formData.append("file", options.file);

  const limit =
    options.limit !== undefined
      ? `?limit=${encodeURIComponent(String(options.limit))}`
      : "";

  const response = await fetch(
    `${API_BASE_URL}/search/visual${limit}`,
    {
      method: "POST",
      body: formData,
      cache: "no-store",
      signal: options.signal,
    }
  );

  if (!response.ok) {
    let detail = "";
    try {
      const body = await response.json();
      detail =
        typeof body.detail === "string"
          ? `: ${body.detail}`
          : "";
    } catch {
      detail = "";
    }
    throw new Error(
      `Visual search failed (${response.status})${detail}`
    );
  }

  return response.json();
}

export async function searchInternetDiscovery(
  options: InternetDiscoveryOptions
): Promise<InternetDiscoveryResponse> {
  const params = new URLSearchParams();
  params.set("q", options.query.trim());

  if (options.limit !== undefined) {
    params.set("limit", String(options.limit));
  }

  const providers = options.providers?.filter(
    (provider) => provider !== "all"
  );
  if (providers && providers.length > 0) {
    params.set("providers", providers.join(","));
  }

  const response = await fetch(
    `${API_BASE_URL}/discovery/search?${params.toString()}`,
    {
      cache: "no-store",
      signal: options.signal,
    }
  );

  if (!response.ok) {
    let detail = "";
    try {
      const body = await response.json();
      detail =
        typeof body.detail === "string"
          ? `: ${body.detail}`
          : "";
    } catch {
      detail = "";
    }
    throw new Error(
      `Internet discovery failed (${response.status})${detail}`
    );
  }

  return response.json();
}

export async function fetchInternetBookmarks(
  options: {
    limit?: number;
    offset?: number;
    signal?: AbortSignal;
  } = {}
): Promise<InternetBookmarkResponse> {
  const params = new URLSearchParams();
  if (options.limit !== undefined) {
    params.set("limit", String(options.limit));
  }
  if (options.offset !== undefined) {
    params.set("offset", String(options.offset));
  }

  const queryString = params.toString();
  const response = await fetch(
    `${API_BASE_URL}/bookmarks/internet${queryString ? `?${queryString}` : ""}`,
    {
      cache: "no-store",
      signal: options.signal,
    }
  );

  if (!response.ok) {
    throw new Error(
      `Failed to load internet bookmarks: ${response.status}`
    );
  }
  return response.json();
}

export async function saveInternetBookmark(
  item: InternetDiscoveryResponse["items"][number],
  signal?: AbortSignal
): Promise<InternetBookmark> {
  const response = await fetch(
    `${API_BASE_URL}/bookmarks/internet`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(item),
      cache: "no-store",
      signal,
    }
  );

  if (!response.ok) {
    let detail = "";
    try {
      const body = await response.json();
      detail =
        typeof body.detail === "string"
          ? `: ${body.detail}`
          : "";
    } catch {
      detail = "";
    }
    throw new Error(
      `Failed to save internet bookmark (${response.status})${detail}`
    );
  }
  return response.json();
}

export async function removeInternetBookmark(
  provider: InternetDiscoveryResponse["items"][number]["provider"],
  providerItemId: string,
  signal?: AbortSignal
): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/bookmarks/internet/${encodeURIComponent(provider)}/${encodeURIComponent(providerItemId)}`,
    {
      method: "DELETE",
      cache: "no-store",
      signal,
    }
  );

  if (!response.ok) {
    throw new Error(
      `Failed to remove internet bookmark: ${response.status}`
    );
  }
}

export interface CollectionRequestOptions {
  signal?: AbortSignal;
}

export async function fetchCollections(
  options: CollectionRequestOptions = {}
): Promise<CollectionListResponse> {
  const response = await fetch(`${API_BASE_URL}/collections`, {
    cache: "no-store",
    signal: options.signal,
  });

  if (!response.ok) {
    throw new Error(
      `Failed to load collections: ${response.status}`
    );
  }
  return response.json();
}

export async function createCollection(
  payload: CollectionCreatePayload,
  signal?: AbortSignal
): Promise<Collection> {
  const response = await fetch(`${API_BASE_URL}/collections`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
    cache: "no-store",
    signal,
  });

  if (!response.ok) {
    await throwApiError(
      response,
      "Failed to create collection"
    );
  }
  return response.json();
}

export async function updateCollection(
  collectionId: number,
  payload: CollectionUpdatePayload,
  signal?: AbortSignal
): Promise<Collection> {
  const response = await fetch(
    `${API_BASE_URL}/collections/${encodeURIComponent(String(collectionId))}`,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
      cache: "no-store",
      signal,
    }
  );

  if (!response.ok) {
    await throwApiError(
      response,
      "Failed to update collection"
    );
  }
  return response.json();
}

export async function deleteCollection(
  collectionId: number,
  signal?: AbortSignal
): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/collections/${encodeURIComponent(String(collectionId))}`,
    {
      method: "DELETE",
      cache: "no-store",
      signal,
    }
  );

  if (!response.ok) {
    await throwApiError(
      response,
      "Failed to delete collection"
    );
  }
}

export async function fetchCollection(
  collectionId: number,
  signal?: AbortSignal
): Promise<CollectionDetailResponse> {
  const response = await fetch(
    `${API_BASE_URL}/collections/${encodeURIComponent(String(collectionId))}`,
    {
      cache: "no-store",
      signal,
    }
  );

  if (!response.ok) {
    await throwApiError(
      response,
      "Failed to load collection"
    );
  }
  return response.json();
}

export async function fetchCollectionItems(
  collectionId: number,
  options: CollectionRequestOptions = {}
): Promise<CollectionItemListResponse> {
  const response = await fetch(
    `${API_BASE_URL}/collections/${encodeURIComponent(String(collectionId))}/items`,
    {
      cache: "no-store",
      signal: options.signal,
    }
  );

  if (!response.ok) {
    await throwApiError(
      response,
      "Failed to load collection items"
    );
  }
  return response.json();
}

export async function addCollectionItem(
  collectionId: number,
  payload: CollectionItemAddPayload,
  signal?: AbortSignal
): Promise<CollectionItem> {
  const response = await fetch(
    `${API_BASE_URL}/collections/${encodeURIComponent(String(collectionId))}/items`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
      cache: "no-store",
      signal,
    }
  );

  if (!response.ok) {
    await throwApiError(
      response,
      "Failed to add collection item"
    );
  }
  return response.json();
}

export async function removeCollectionItem(
  collectionId: number,
  membershipId: number,
  signal?: AbortSignal
): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/collections/${encodeURIComponent(String(collectionId))}/items/${encodeURIComponent(String(membershipId))}`,
    {
      method: "DELETE",
      cache: "no-store",
      signal,
    }
  );

  if (!response.ok) {
    await throwApiError(
      response,
      "Failed to remove collection item"
    );
  }
}

async function throwApiError(
  response: Response,
  fallbackMessage: string
): Promise<never> {
  let detail = "";
  try {
    const body = await response.json();
    detail =
      typeof body.detail === "string"
        ? `: ${body.detail}`
        : "";
  } catch {
    detail = "";
  }
  throw new Error(
    `${fallbackMessage} (${response.status})${detail}`
  );
}
