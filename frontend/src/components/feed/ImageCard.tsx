"use client";

import Image from "next/image";
import { Bookmark, FolderPlus } from "lucide-react";
import { DiscoveryItem } from "@/types/lens";

interface ImageCardProps {
  item: DiscoveryItem;
  isSaved: boolean;
  onToggleSave: (id: string) => void;
  onOpenDetail: (item: DiscoveryItem) => void;
  onAddToCollection?: (item: DiscoveryItem) => void;
}

export function ImageCard({
  item,
  isSaved,
  onToggleSave,
  onOpenDetail,
  onAddToCollection,
}: ImageCardProps) {
  return (
    <article className="lens-masonry-item group">
      <div className="relative overflow-hidden rounded-[14px] bg-[#202125] ring-1 ring-[#303136]/60 transition-colors duration-200 group-hover:ring-[#303136]">
        <button
          type="button"
          onClick={() => onOpenDetail(item)}
          aria-label={`Open ${item.title}`}
          className="block w-full cursor-pointer text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B9A4FF]"
        >
          <div
            className="relative w-full overflow-hidden bg-[#202125]"
            style={{ aspectRatio: `${item.width} / ${item.height}` }}
          >
            <Image
              src={item.imageSrc}
              alt={item.alt}
              width={item.width}
              height={item.height}
              className="h-full w-full object-cover transition-transform duration-200 ease-out group-hover:scale-[1.03]"
            />
            <div
              aria-hidden="true"
              className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[#111214]/45 via-transparent to-transparent opacity-0 transition-opacity duration-200 group-hover:opacity-100"
            />
          </div>

          {onAddToCollection ? (
            <button
              type="button"
              onClick={() => onAddToCollection(item)}
              className="mt-2 flex min-h-[44px] w-full items-center justify-center gap-2 rounded-full border border-[#303136] bg-[#17181B] text-xs font-medium text-[#92949B] hover:text-[#F5F5F3]"
              aria-label={`Add ${item.title} to a collection`}
            >
              <FolderPlus className="h-4 w-4" aria-hidden="true" />
              Add to collection
            </button>
          ) : null}
        </button>

        {/* Save control: always reachable on touch devices, hover-revealed on desktop unless already saved */}
        <button
          type="button"
          onClick={(event) => {
            event.stopPropagation();
            onToggleSave(item.id);
          }}
          aria-pressed={isSaved}
          aria-label={isSaved ? `Remove ${item.title} from saved` : `Save ${item.title}`}
          className={`absolute top-2.5 right-2.5 flex min-h-[44px] min-w-[44px] items-center justify-center gap-1.5 rounded-full px-3 text-xs font-medium backdrop-blur-md transition-all duration-150 focus-visible:opacity-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B9A4FF] ${
            isSaved
              ? "bg-[#B9A4FF] text-[#111214] opacity-100"
              : "bg-[#111214]/75 text-[#F5F5F3] opacity-100 hover:bg-[#292A30] lg:opacity-0 lg:group-hover:opacity-100"
          }`}
        >
          <Bookmark
            className="h-3.5 w-3.5"
            fill={isSaved ? "currentColor" : "none"}
            aria-hidden="true"
          />
          <span className="hidden sm:inline">{isSaved ? "Saved" : "Save"}</span>
        </button>
      </div>

      {/* Understated editorial metadata */}
      <div className="mt-2 px-0.5">
        <button
          type="button"
          onClick={() => onOpenDetail(item)}
          className="block w-full truncate text-left text-[13px] font-medium text-[#F5F5F3] transition-colors duration-150 hover:text-[#B9A4FF]"
        >
          {item.title}
        </button>
        <p className="mt-0.5 truncate text-[11px] text-[#92949B]">
          {item.source} · {item.category}
        </p>
      </div>
    </article>
  );
}
