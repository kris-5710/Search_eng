
import type { DiscoveryItem } from "@/types/lens";

interface DiscoveryFeedResponse {
  items: DiscoveryItem[];
  total: number;
}

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  "http://127.0.0.1:8000/api/v1";

export async function fetchDiscoveryFeed(
  signal?: AbortSignal
): Promise<DiscoveryFeedResponse> {
  const response = await fetch(`${API_BASE_URL}/feed`, {
    cache: "no-store",
    signal,
  });

  if (!response.ok) {
    throw new Error(
      `Failed to load discovery feed: ${response.status}`
    );
  }

  return response.json();
}
