"use client";

import Image from "next/image";
import { ArrowLeft, Bookmark, ExternalLink } from "lucide-react";
import { MasonryFeed } from "@/components/feed/MasonryFeed";
import { DiscoveryItem } from "@/types/lens";

interface ImageDetailViewProps {
  item: DiscoveryItem;
  relatedItems: DiscoveryItem[];
  isSaved: boolean;
  savedIds: Set<string>;
  onClose: () => void;
  onToggleSave: (id: string) => void;
  onOpenDetail: (item: DiscoveryItem) => void;
  onAddToCollection?: (item: DiscoveryItem) => void;
}

export function ImageDetailView({
  item,
  relatedItems,
  isSaved,
  savedIds,
  onClose,
  onToggleSave,
  onOpenDetail,
  onAddToCollection,
}: ImageDetailViewProps) {
  return (
    <section
      aria-label={`Details for ${item.title}`}
      className="mx-auto w-full max-w-6xl space-y-10 pb-8"
    >
      {/* Top return bar */}
      <div className="flex items-center justify-between gap-4">
        <button
          type="button"
          onClick={onClose}
          className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-[#303136] bg-[#17181B] px-4 py-2 text-sm font-medium text-[#F5F5F3] transition-colors duration-150 hover:bg-[#292A30] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B9A4FF]"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>Back to Discover</span>
        </button>

        <span className="text-xs text-[#92949B]">{item.category}</span>
      </div>

      {/* Responsive split: single-column full-screen friendly on mobile, spacious two-column on desktop */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:gap-10">
        <div className="lg:col-span-7">
          <div className="overflow-hidden rounded-[18px] border border-[#303136] bg-[#202125]">
            <div
              className="relative w-full"
              style={{ aspectRatio: `${item.width} / ${item.height}` }}
            >
              <Image
                src={item.imageSrc}
                alt={item.alt}
                width={item.width}
                height={item.height}
                className="h-full w-full object-cover"
              />
            </div>
          </div>
        </div>

        <div className="flex flex-col justify-between gap-6 lg:col-span-5">
          <div className="space-y-6">
            <div>
              <p className="text-xs tracking-wide text-[#92949B] uppercase">
                {item.category}
              </p>
              <h1 className="mt-2 text-2xl leading-snug font-medium tracking-tight text-[#F5F5F3] sm:text-3xl">
                {item.title}
              </h1>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={() => onToggleSave(item.id)}
                aria-pressed={isSaved}
                className={`inline-flex min-h-[44px] items-center gap-2 rounded-full px-5 py-2.5 text-sm font-medium transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B9A4FF] ${
                  isSaved
                    ? "bg-[#B9A4FF] text-[#111214]"
                    : "border border-[#303136] bg-[#202125] text-[#F5F5F3] hover:bg-[#292A30]"
                }`}
              >
                <Bookmark
                  className="h-4 w-4"
                  fill={isSaved ? "currentColor" : "none"}
                  aria-hidden="true"
                />
                <span>{isSaved ? "Saved" : "Save"}</span>
              </button>

              <span className="inline-flex min-h-[44px] items-center gap-1.5 rounded-full border border-[#303136] bg-[#17181B] px-4 py-2 text-xs text-[#92949B]">
                <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Source: {item.source}</span>
              </span>
            </div>

            <div className="border-t border-[#303136] pt-5">
              <p className="text-xs font-medium text-[#92949B]">Color palette</p>
              <div className="mt-2.5 flex items-center gap-2.5">
                {item.palette.map((hex) => (
                  <span
                    key={hex}
                    title={hex}
                    className="h-6 w-6 rounded-full border border-[#303136]"
                    style={{ backgroundColor: hex }}
                  />
                ))}
              </div>
            </div>

            <div className="border-t border-[#303136] pt-5">
              <p className="text-xs font-medium text-[#92949B]">Tags</p>
              <div className="mt-2.5 flex flex-wrap gap-2">
                {item.tags.map((tag) => (
                  <span
                    key={tag}
                    className="rounded-full border border-[#303136] bg-[#17181B] px-3 py-1 text-xs text-[#92949B]"
                  >
                    #{tag}
                  </span>
                ))}
              </div>
            </div>
          </div>

          <p className="text-xs leading-relaxed text-[#92949B]">
            Demo item stored locally for Phase 1.1 UI validation. Related items below are matched using local category and tag metadata.
          </p>
        </div>
      </div>

      {/* Related-image masonry feed */}
      <div className="space-y-4 border-t border-[#303136] pt-8">
        <h2 className="text-lg font-medium text-[#F5F5F3]">
          Related discoveries
        </h2>
        <MasonryFeed
          items={relatedItems}
          savedIds={savedIds}
          onToggleSave={onToggleSave}
          onOpenDetail={onOpenDetail}
          onAddToCollection={onAddToCollection}
        />
      </div>
    </section>
  );
}
