"use client";

import Image from "next/image";
import { Bookmark, ExternalLink, FolderPlus } from "lucide-react";
import { InternetDiscoveryResult } from "@/types/lens";

interface InternetDiscoveryCardProps {
  item: InternetDiscoveryResult;
  isBookmarked?: boolean;
  isBookmarkPending?: boolean;
  onToggleBookmark?: (item: InternetDiscoveryResult) => void;
  onAddToCollection?: (item: InternetDiscoveryResult) => void;
}

const PROVIDER_LABELS: Record<
  InternetDiscoveryResult["provider"],
  string
> = {
  wikimedia_commons: "Wikimedia Commons",
  wikipedia: "Wikipedia",
  wikidata: "Wikidata",
};

function plainText(value: string | null | undefined): string {
  if (!value) {
    return "";
  }
  return value
    .replace(/<[^>]*>/g, " ")
    .replace(/&nbsp;/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/\s+/g, " ")
    .trim();
}

export function InternetDiscoveryCard({
  item,
  isBookmarked = false,
  isBookmarkPending = false,
  onToggleBookmark,
  onAddToCollection,
}: InternetDiscoveryCardProps) {
  const imageUrl =
    item.thumbnailUrl ?? item.imageUrl ?? null;
  const attribution = plainText(item.attribution);
  const description = plainText(item.description);

  return (
    <article className="lens-masonry-item">
      <div className="overflow-hidden rounded-[14px] border border-[#303136] bg-[#17181B] transition-colors duration-200 hover:border-[#4A4C52]">
        {imageUrl ? (
          <a
            href={item.sourceUrl}
            target="_blank"
            rel="noopener noreferrer"
            aria-label={`Open ${item.title} on ${PROVIDER_LABELS[item.provider]}`}
            className="block"
          >
            <div className="relative aspect-[4/3] w-full overflow-hidden bg-[#202125]">
              <Image
                src={imageUrl}
                alt={item.title}
                fill
                unoptimized
                sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
                className="object-cover transition-transform duration-200 group-hover:scale-[1.03]"
              />
            </div>
          </a>
        ) : (
          <div className="h-2 bg-gradient-to-r from-[#B9A4FF]/80 to-[#6763A6]/50" />
        )}

        <div className="space-y-3 p-4">
          <div className="flex items-center justify-between gap-2">
            <span className="rounded-full border border-[#303136] bg-[#202125] px-2.5 py-1 text-[10px] font-medium tracking-wide text-[#B9A4FF] uppercase">
              {PROVIDER_LABELS[item.provider]}
            </span>
            {onToggleBookmark ? (
              <button
                type="button"
                onClick={() => onToggleBookmark(item)}
                disabled={isBookmarkPending}
                aria-pressed={isBookmarked}
                aria-label={
                  isBookmarked
                    ? `Remove ${item.title} from saved discoveries`
                    : `Save ${item.title}`
                }
                className={`flex min-h-[44px] min-w-[44px] items-center justify-center rounded-full border transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${
                  isBookmarked
                    ? "border-[#B9A4FF] bg-[#B9A4FF] text-[#111214]"
                    : "border-[#303136] bg-[#202125] text-[#F5F5F3] hover:border-[#B9A4FF]/60"
                }`}
              >
                <Bookmark
                  className="h-4 w-4"
                  fill={isBookmarked ? "currentColor" : "none"}
                  aria-hidden="true"
                />
              </button>
            ) : (
              <ExternalLink
                className="h-3.5 w-3.5 shrink-0 text-[#92949B]"
                aria-hidden="true"
              />
            )}
          </div>

          <a
            href={item.sourceUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="block text-[15px] font-medium leading-snug text-[#F5F5F3] transition-colors hover:text-[#B9A4FF] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B9A4FF]"
          >
            {item.title}
          </a>

          {description ? (
            <p className="line-clamp-4 text-xs leading-relaxed text-[#92949B]">
              {description}
            </p>
          ) : null}

          {attribution || item.license ? (
            <div className="space-y-1 border-t border-[#303136] pt-3 text-[11px] leading-relaxed text-[#92949B]">
              {attribution ? (
                <p>Attribution: {attribution}</p>
              ) : null}
              {item.license ? (
                item.licenseUrl ? (
                  <a
                    href={item.licenseUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="block text-[#B9A4FF] hover:underline"
                  >
                    License: {item.license}
                  </a>
                ) : (
                  <p>License: {item.license}</p>
                )
              ) : null}
            </div>
          ) : null}

          <a
            href={item.sourceUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex min-h-[44px] items-center gap-2 text-xs font-medium text-[#B9A4FF] hover:underline"
          >
            <span>View original</span>
            <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
          </a>
          {onAddToCollection ? (
            <button
              type="button"
              onClick={() => onAddToCollection(item)}
              className="flex min-h-[44px] w-full items-center justify-center gap-2 rounded-full border border-[#303136] text-xs font-medium text-[#92949B] hover:text-[#F5F5F3]"
              aria-label={`Add ${item.title} to a collection`}
            >
              <FolderPlus className="h-4 w-4" aria-hidden="true" />
              Add to collection
            </button>
          ) : null}
        </div>
      </div>
    </article>
  );
}
