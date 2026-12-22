"use client";

import { InternetDiscoveryResult } from "@/types/lens";
import { EmptyState } from "@/components/feed/EmptyState";
import { InternetDiscoveryCard } from "@/components/feed/InternetDiscoveryCard";

interface InternetDiscoveryFeedProps {
  items: InternetDiscoveryResult[];
  isLoading: boolean;
  error: string | null;
  hasSearched: boolean;
  onRetry: () => void;
  bookmarkedIds?: Set<string>;
  pendingBookmarkIds?: Set<string>;
  onToggleBookmark?: (item: InternetDiscoveryResult) => void;
  onAddToCollection?: (item: InternetDiscoveryResult) => void;
}

const SKELETON_ASPECTS = [
  "4 / 3",
  "1 / 1",
  "3 / 4",
];

export function InternetDiscoveryFeed({
  items,
  isLoading,
  error,
  hasSearched,
  onRetry,
  bookmarkedIds,
  pendingBookmarkIds,
  onToggleBookmark,
  onAddToCollection,
}: InternetDiscoveryFeedProps) {
  if (isLoading) {
    return (
      <div
        aria-label="Loading internet discoveries"
        aria-busy="true"
        className="lens-masonry"
      >
        {SKELETON_ASPECTS.map((ratio, index) => (
          <div key={index} className="lens-masonry-item">
            <div
              className="w-full animate-pulse rounded-[14px] bg-[#202125]"
              style={{ aspectRatio: ratio }}
            />
            <div className="mt-3 h-3.5 w-3/4 animate-pulse rounded bg-[#202125]" />
            <div className="mt-2 h-3 w-1/2 animate-pulse rounded bg-[#17181B]" />
          </div>
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <section
        aria-label="Internet discovery error"
        className="mx-auto my-12 max-w-md rounded-2xl border border-red-400/20 bg-[#17181B] px-6 py-10 text-center"
      >
        <p className="text-sm text-red-400">{error}</p>
        <button
          type="button"
          onClick={onRetry}
          className="mt-5 min-h-[44px] rounded-full border border-[#303136] bg-[#202125] px-5 py-2.5 text-sm font-medium text-[#F5F5F3] hover:bg-[#292A30]"
        >
          Retry
        </button>
      </section>
    );
  }

  if (hasSearched && items.length === 0) {
    return (
      <EmptyState
        title="No internet discoveries"
        description="Try a broader search or select All providers."
        actionLabel="Search again"
        onAction={onRetry}
      />
    );
  }

  if (!hasSearched) {
    return (
      <EmptyState
        title="Search the public web"
        description="Search Wikimedia Commons, Wikipedia and Wikidata."
        actionLabel="Run sample search"
        onAction={onRetry}
      />
    );
  }

  return (
    <section
      aria-label="Internet discovery feed"
      className="lens-masonry"
    >
      {items.map((item) => (
        <InternetDiscoveryCard
          key={`${item.provider}:${item.providerItemId}`}
          item={item}
          isBookmarked={
            bookmarkedIds?.has(
              `${item.provider}:${item.providerItemId}`
            ) ?? false
          }
          isBookmarkPending={
            pendingBookmarkIds?.has(
              `${item.provider}:${item.providerItemId}`
            ) ?? false
          }
          onToggleBookmark={onToggleBookmark}
          onAddToCollection={onAddToCollection}
        />
      ))}
    </section>
  );
}
