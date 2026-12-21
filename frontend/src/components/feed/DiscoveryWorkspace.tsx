"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { CategoryFilters } from "@/components/feed/CategoryFilters";
import { ImageDetailView } from "@/components/feed/ImageDetailView";
import { MasonryFeed } from "@/components/feed/MasonryFeed";
import { AppShell } from "@/components/layout/AppShell";
import { Header } from "@/components/layout/Header";
import {
  filterDiscoveryItems,
  getRelatedItems,
} from "@/lib/demo-data";
import { fetchDiscoveryFeed } from "@/lib/api";
import { useSavedItems } from "@/lib/saved-store";
import {
  DiscoveryCategory,
  DiscoveryItem,
  NavSection,
  UploadedPreview,
} from "@/types/lens";

const SECTION_NOTES: Partial<Record<NavSection, string>> = {
  visual:
    "Frontend preview mode: select an image in the search bar to preview it locally. Open-source visual similarity search arrives in Phase 6.",
  web: "Showing local demo items. Independent web crawling and SQLite FTS5 indexing arrive in Phases 3 and 5.",
  social:
    "Showing local demo items. Public-content social indexing arrives in Phase 5 where legally and technically permitted.",
  collections:
    "Multi-board collections arrive in Phase 4. Use Save on any card to bookmark items into your Saved feed.",
};

const PAGE_SIZE = 50;

export function DiscoveryWorkspace() {
  const [items, setItems] = useState<DiscoveryItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const [loadMoreError, setLoadMoreError] = useState<string | null>(null);
  const [feedError, setFeedError] = useState<string | null>(null);
  const [feedRetryCount, setFeedRetryCount] = useState(0);
  const [activeSection, setActiveSection] = useState<NavSection>("discover");
  const [activeCategory, setActiveCategory] = useState<DiscoveryCategory>("All");
  const [query, setQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [offset, setOffset] = useState(0);
  const [selectedItemId, setSelectedItemId] = useState<string | null>(null);
  const [isProfileOpen, setIsProfileOpen] = useState(false);
  const [uploadedPreview, setUploadedPreview] =
    useState<UploadedPreview | null>(null);

  const searchInputRef = useRef<HTMLInputElement>(null);
  const previewUrlRef = useRef<string | null>(null);
  const feedGenerationRef = useRef(0);
  const feedAbortRef = useRef<AbortController | null>(null);
  const loadMoreAbortRef = useRef<AbortController | null>(null);
  const isLoadingMoreRef = useRef(false);
  const debouncedQueryRef = useRef("");
  const searchInputChangedRef = useRef(false);
  const { savedIds, toggleSave } = useSavedItems();

  const invalidateFeedRequests = () => {
    feedGenerationRef.current += 1;
    feedAbortRef.current?.abort();
    feedAbortRef.current = null;
    loadMoreAbortRef.current?.abort();
    loadMoreAbortRef.current = null;
    isLoadingMoreRef.current = false;
    setIsLoadingMore(false);
    setLoadMoreError(null);
    setIsLoading(false);
  };

  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      if (!searchInputChangedRef.current) {
        return;
      }

      searchInputChangedRef.current = false;
      const nextQuery = query.trim();

      if (nextQuery !== debouncedQueryRef.current) {
        debouncedQueryRef.current = nextQuery;
        setDebouncedQuery(query);
      }
    }, 300);

    return () => {
      window.clearTimeout(timeoutId);
    };
  }, [query]);

  useEffect(() => {
    const controller = new AbortController();
    feedAbortRef.current = controller;
    const generation = feedGenerationRef.current;

    async function loadFeed() {
      if (
        feedGenerationRef.current === generation &&
        !controller.signal.aborted
      ) {
        setIsLoading(true);
        setFeedError(null);
      }

      try {
        const data = await fetchDiscoveryFeed({
          query: debouncedQuery,
          category: activeCategory,
          limit: PAGE_SIZE,
          offset,
          signal: controller.signal,
        });

        if (
          feedGenerationRef.current !== generation ||
          controller.signal.aborted
        ) {
          return;
        }

        setItems(data.items);
        setTotal(data.total);
        setFeedError(null);
      } catch (error) {
        if (error instanceof Error && error.name === "AbortError") {
          return;
        }

        if (
          feedGenerationRef.current === generation &&
          !controller.signal.aborted
        ) {
          setFeedError(
            error instanceof Error
              ? error.message
              : "Unable to load discoveries."
          );
        }
      } finally {
        if (
          feedGenerationRef.current === generation &&
          !controller.signal.aborted
        ) {
          setIsLoading(false);
        }
      }
    }

    loadFeed();

    return () => {
      controller.abort();
      if (feedAbortRef.current === controller) {
        feedAbortRef.current = null;
      }
    };
  }, [debouncedQuery, activeCategory, offset, feedRetryCount]);

  useEffect(() => {
    return () => {
      if (previewUrlRef.current) {
        URL.revokeObjectURL(previewUrlRef.current);
      }
    };
  }, []);

  const selectedItem = useMemo(
    () => items.find((item) => item.id === selectedItemId) ?? null,
    [items, selectedItemId]
  );

  const filteredItems = useMemo(() => {
    if (activeSection === "saved") {
      return filterDiscoveryItems(items, {
        query,
        category: activeCategory,
        onlySaved: true,
        savedIds,
      });
    }

    return items;
  }, [items, query, activeCategory, activeSection, savedIds]);

  const relatedItems = useMemo(
    () => (selectedItem ? getRelatedItems(selectedItem, items, 8) : []),
    [selectedItem, items]
  );

  const handleSelectSection = (section: NavSection) => {
    setActiveSection(section);
    setSelectedItemId(null);
  };

  const handleSelectRecentSearch = (term: string) => {
    invalidateFeedRequests();
    searchInputChangedRef.current = true;
    setActiveSection("discover");
    setSelectedItemId(null);
    setOffset(0);
    setQuery(term);
  };

  const handleFocusSearch = () => {
    setSelectedItemId(null);
    window.scrollTo({ top: 0, behavior: "smooth" });
    setTimeout(() => searchInputRef.current?.focus(), 120);
  };

  const handleSelectImageFile = (file: File) => {
    if (previewUrlRef.current) {
      URL.revokeObjectURL(previewUrlRef.current);
    }
    const nextUrl = URL.createObjectURL(file);
    previewUrlRef.current = nextUrl;
    setUploadedPreview({
      name: file.name,
      previewUrl: nextUrl,
      sizeBytes: file.size,
    });
  };

  const handleClearImage = () => {
    if (previewUrlRef.current) {
      URL.revokeObjectURL(previewUrlRef.current);
      previewUrlRef.current = null;
    }
    setUploadedPreview(null);
  };

  const handleOpenDetail = (item: DiscoveryItem) => {
    setSelectedItemId(item.id);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleResetFilters = () => {
    invalidateFeedRequests();
    searchInputChangedRef.current = true;
    setOffset(0);
    setQuery("");
    setActiveCategory("All");
    if (activeSection === "saved") {
      setActiveSection("discover");
    }
  };

  const handleLoadMore = async () => {
    if (isLoadingMoreRef.current) {
      return;
    }

    const generation = feedGenerationRef.current;
    const controller = new AbortController();
    loadMoreAbortRef.current = controller;
    isLoadingMoreRef.current = true;
    setIsLoadingMore(true);
    setLoadMoreError(null);

    try {
      const data = await fetchDiscoveryFeed({
        query: debouncedQuery,
        category: activeCategory,
        limit: PAGE_SIZE,
        offset: items.length,
        signal: controller.signal,
      });

      if (
        feedGenerationRef.current !== generation ||
        controller.signal.aborted
      ) {
        return;
      }

      setItems((currentItems) => {
        const existingIds = new Set(
          currentItems.map((item) => item.id)
        );
        const newItems = data.items.filter((item) => {
          if (existingIds.has(item.id)) {
            return false;
          }
          existingIds.add(item.id);
          return true;
        });
        return [...currentItems, ...newItems];
      });
      setTotal(data.total);
    } catch (error) {
      if (
        error instanceof Error &&
        error.name === "AbortError"
      ) {
        return;
      }

      if (
        feedGenerationRef.current === generation &&
        !controller.signal.aborted
      ) {
        setLoadMoreError(
          error instanceof Error
            ? error.message
            : "Unable to load more discoveries."
        );
      }
    } finally {
      if (
        feedGenerationRef.current === generation &&
        !controller.signal.aborted
      ) {
        isLoadingMoreRef.current = false;
        loadMoreAbortRef.current = null;
        setIsLoadingMore(false);
      }
    }
  };

  const sectionNote = SECTION_NOTES[activeSection];

  return (
    <AppShell
      activeSection={activeSection}
      savedCount={savedIds.size}
      isProfileOpen={isProfileOpen}
      onSelectSection={handleSelectSection}
      onSelectRecentSearch={handleSelectRecentSearch}
      onFocusSearch={handleFocusSearch}
      onToggleProfile={setIsProfileOpen}
    >
      {selectedItem ? (
        <div className="pt-5 sm:pt-7">
          <ImageDetailView
            item={selectedItem}
            relatedItems={relatedItems}
            isSaved={savedIds.has(selectedItem.id)}
            savedIds={savedIds}
            onClose={() => setSelectedItemId(null)}
            onToggleSave={toggleSave}
            onOpenDetail={handleOpenDetail}
          />
        </div>
      ) : (
        <div className="space-y-5">
          <Header
            activeSection={activeSection}
            query={query}
            savedCount={savedIds.size}
            uploadedPreview={uploadedPreview}
            searchInputRef={searchInputRef}
            onQueryChange={(value) => {
              invalidateFeedRequests();
              searchInputChangedRef.current = true;
              setOffset(0);
              setQuery(value);
            }}
            onSubmitSearch={() => setSelectedItemId(null)}
            onSelectImageFile={handleSelectImageFile}
            onClearImage={handleClearImage}
            onSelectSaved={() => handleSelectSection("saved")}
          />

          <CategoryFilters
            activeCategory={activeCategory}
            onSelectCategory={(category) => {
              invalidateFeedRequests();
              setOffset(0);
              setActiveCategory(category);
            }}
          />

          {sectionNote ? (
            <p className="text-xs leading-relaxed text-[#92949B]">
              {sectionNote}
            </p>
          ) : null}

          {isLoading ? (
            <div className="py-16 text-center text-sm text-[#92949B]">
              Loading discoveries...
            </div>
          ) : feedError ? (
            <div className="py-16 text-center">
              <p className="text-sm text-red-400">{feedError}</p>
              <p className="mt-2 text-xs text-[#92949B]">
                Please check that the backend server is running.
              </p>
              <button
                type="button"
                onClick={() => {
                  invalidateFeedRequests();
                  setOffset(0);
                  setFeedRetryCount((count)=>count+1);
                }}
                className="mt-4 rounded-full bg-[#F5F5F3] px-5 py-2 text-sm font-medium text-[#111214] transition-opacity hover:opacity-80"
              >
                Retry
              </button>
            </div>
          ) : (
            <>
              <MasonryFeed
                items={filteredItems}
                savedIds={savedIds}
                emptyTitle={
                  activeSection === "saved"
                    ? "No saved discoveries yet"
                    : "No matching discoveries"
                }
                emptyDescription={
                  activeSection === "saved"
                    ? "Tap Save on any card in Discover to bookmark visual inspiration locally in this browser."
                    : "No discoveries matched your filters.Reset filters to view all available items."
                }
                onToggleSave={toggleSave}
                onOpenDetail={handleOpenDetail}
                onResetFilters={handleResetFilters}
              />
              {activeSection === "discover" && items.length < total ? (
                <div className="flex flex-col items-center gap-2 pb-6 pt-2">
                  {loadMoreError ? (
                    <p className="text-sm text-red-400">
                      {loadMoreError}
                    </p>
                  ) : null}
                  <button
                    type="button"
                    onClick={handleLoadMore}
                    disabled={isLoadingMore}
                    className="min-h-[44px] rounded-full border border-[#303136] bg-[#17181B] px-5 py-2.5 text-sm font-medium text-[#F5F5F3] transition-colors hover:bg-[#292A30] disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {isLoadingMore ? "Loading more..." : "Load more"}
                  </button>
                </div>
              ) : null}
            </>
          )}
        </div>
      )}
    </AppShell>
  );
}
