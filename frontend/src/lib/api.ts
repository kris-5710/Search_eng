
import type { DiscoveryItem } from "@/types/lens";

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
