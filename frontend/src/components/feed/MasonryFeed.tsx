"use client";

import { EmptyState } from "@/components/feed/EmptyState";
import { ImageCard } from "@/components/feed/ImageCard";
import { DiscoveryItem } from "@/types/lens";

interface MasonryFeedProps {
  items: DiscoveryItem[];
  savedIds: Set<string>;
  isLoading?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
  onToggleSave: (id: string) => void;
  onOpenDetail: (item: DiscoveryItem) => void;
  onResetFilters?: () => void;
  onAddToCollection?: (item: DiscoveryItem) => void;
}

const SKELETON_ASPECTS = [
  "3 / 4",
  "4 / 3",
  "9 / 14",
  "1 / 1",
  "3 / 4",
  "4 / 5",
  "3 / 4",
  "4 / 3",
];

export function MasonryFeed({
  items,
  savedIds,
  isLoading = false,
  emptyTitle = "No matching discoveries",
  emptyDescription = "Try a different keyword or switch back to All categories to browse the local demo feed.",
  onToggleSave,
  onOpenDetail,
  onResetFilters,
  onAddToCollection,
}: MasonryFeedProps) {
  if (isLoading) {
    return (
      <div
        aria-label="Loading discoveries"
        aria-busy="true"
        className="lens-masonry"
      >
        {SKELETON_ASPECTS.map((ratio, index) => (
          <div key={index} className="lens-masonry-item">
            <div
              className="w-full animate-pulse rounded-[14px] bg-[#202125]"
              style={{ aspectRatio: ratio }}
            />
            <div className="mt-2 h-3.5 w-3/4 animate-pulse rounded bg-[#202125]" />
            <div className="mt-1.5 h-2.5 w-1/2 animate-pulse rounded bg-[#17181B]" />
          </div>
        ))}
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <EmptyState
        title={emptyTitle}
        description={emptyDescription}
        onAction={onResetFilters}
      />
    );
  }

  return (
    <section aria-label="Visual discovery feed" className="lens-masonry">
      {items.map((item) => (
        <ImageCard
          key={item.id}
          item={item}
          isSaved={savedIds.has(item.id)}
          onToggleSave={onToggleSave}
          onOpenDetail={onOpenDetail}
          onAddToCollection={onAddToCollection}
        />
      ))}
    </section>
  );
}
