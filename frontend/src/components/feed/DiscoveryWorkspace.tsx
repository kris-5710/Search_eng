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
import {
  fetchDiscoveryFeed,
  fetchInternetBookmarks,
  searchInternetDiscovery,
  searchVisualIndex,
  saveInternetBookmark,
  removeInternetBookmark,
  InternetDiscoveryProviderFilter,
} from "@/lib/api";
import { useSavedItems } from "@/lib/saved-store";
import { InternetDiscoveryFeed } from "@/components/feed/InternetDiscoveryFeed";
import { CollectionsWorkspace } from "@/components/feed/CollectionsWorkspace";
import {
  CollectionPicker,
  CollectionPickerTarget,
} from "@/components/feed/CollectionPicker";
import {
  DiscoveryCategory,
  DiscoveryItem,
  InternetBookmark,
  InternetDiscoveryResult,
  NavSection,
  UploadedPreview,
} from "@/types/lens";

const SECTION_NOTES: Partial<Record<NavSection, string>> = {
  visual:
    "Visual similarity search uses the local 128-value histogram and edge index.",
  web: "Public internet discoveries from Wikimedia Commons, Wikipedia and Wikidata.",
  social:
    "Showing local demo items. Public-content social indexing arrives in Phase 5 where legally and technically permitted.",
  collections:
    "Persistent boards for organizing local and internet discoveries.",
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
  const [visualSearchLoading, setVisualSearchLoading] = useState(false);
  const [visualSearchError, setVisualSearchError] = useState<string | null>(null);
  const [internetItems, setInternetItems] = useState<
    InternetDiscoveryResult[]
  >([]);
  const [internetLoading, setInternetLoading] = useState(false);
  const [internetError, setInternetError] = useState<string | null>(null);
  const [hasInternetSearched, setHasInternetSearched] = useState(false);
  const [internetProvider, setInternetProvider] =
    useState<InternetDiscoveryProviderFilter>("all");
  const [internetBookmarks, setInternetBookmarks] = useState<
    InternetBookmark[]
  >([]);
  const [internetBookmarkLoading, setInternetBookmarkLoading] =
    useState(false);
  const [internetBookmarkError, setInternetBookmarkError] =
    useState<string | null>(null);
  const [internetBookmarkRetryCount, setInternetBookmarkRetryCount] =
    useState(0);
  const [pendingBookmarkIds, setPendingBookmarkIds] = useState<
    Set<string>
  >(new Set());
  const [collectionPickerTarget, setCollectionPickerTarget] =
    useState<CollectionPickerTarget | null>(null);
  const [collectionPickerFeedback, setCollectionPickerFeedback] =
    useState<string | null>(null);

  const searchInputRef = useRef<HTMLInputElement>(null);
  const previewUrlRef = useRef<string | null>(null);
  const feedGenerationRef = useRef(0);
  const feedAbortRef = useRef<AbortController | null>(null);
  const loadMoreAbortRef = useRef<AbortController | null>(null);
  const visualSearchAbortRef = useRef<AbortController | null>(null);
  const internetAbortRef = useRef<AbortController | null>(null);
  const internetGenerationRef = useRef(0);
  const bookmarksAbortRef = useRef<AbortController | null>(null);
  const bookmarksGenerationRef = useRef(0);
  const isLoadingMoreRef = useRef(false);
  const debouncedQueryRef = useRef("");
  const searchInputChangedRef = useRef(false);
  const { savedIds, toggleSave } = useSavedItems();

  const internetBookmarkIds = useMemo(
    () =>
      new Set(
        internetBookmarks.map(
          (bookmark) =>
            `${bookmark.provider}:${bookmark.providerItemId}`
        )
      ),
    [internetBookmarks]
  );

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
    if (
      uploadedPreview ||
      activeSection === "web" ||
      activeSection === "saved"
    ) {
      return;
    }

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
  }, [
    debouncedQuery,
    activeCategory,
    offset,
    feedRetryCount,
    uploadedPreview,
    activeSection,
  ]);

  useEffect(() => {
    return () => {
      if (previewUrlRef.current) {
        URL.revokeObjectURL(previewUrlRef.current);
      }
    };
  }, []);

  useEffect(() => {
    if (activeSection !== "saved") {
      return;
    }

    const controller = new AbortController();
    bookmarksAbortRef.current?.abort();
    bookmarksAbortRef.current = controller;
    const generation = bookmarksGenerationRef.current + 1;
    bookmarksGenerationRef.current = generation;

    fetchInternetBookmarks({
      limit: 500,
      signal: controller.signal,
    }).then((data) => {
      if (
        bookmarksGenerationRef.current !== generation ||
        controller.signal.aborted
      ) {
        return;
      }
      setInternetBookmarks(data.items);
      setInternetBookmarkError(null);
    }).catch((error) => {
      if (error instanceof Error && error.name === "AbortError") {
        return;
      }
      if (
        bookmarksGenerationRef.current === generation &&
        !controller.signal.aborted
      ) {
        setInternetBookmarkError(
          error instanceof Error
            ? error.message
            : "Unable to load internet bookmarks."
        );
      }
    }).finally(() => {
      if (
        bookmarksGenerationRef.current === generation &&
        !controller.signal.aborted
      ) {
        setInternetBookmarkLoading(false);
        bookmarksAbortRef.current = null;
      }
    });

    return () => {
      controller.abort();
    };
  }, [activeSection, internetBookmarkRetryCount]);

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

    if (uploadedPreview && activeCategory !== "All") {
      return items.filter(
        (item) => item.category === activeCategory
      );
    }

    return items;
  }, [
    items,
    query,
    activeCategory,
    activeSection,
    savedIds,
    uploadedPreview,
  ]);

  const relatedItems = useMemo(
    () => (selectedItem ? getRelatedItems(selectedItem, items, 8) : []),
    [selectedItem, items]
  );

  const handleSelectSection = (section: NavSection) => {
    if (section === "saved") {
      setInternetBookmarkLoading(true);
      setInternetBookmarkError(null);
    }
    if (section !== "web") {
      internetAbortRef.current?.abort();
      internetAbortRef.current = null;
      internetGenerationRef.current += 1;
      setInternetLoading(false);
    }
    if (section !== "visual") {
      visualSearchAbortRef.current?.abort();
      visualSearchAbortRef.current = null;
      setVisualSearchLoading(false);
    }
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

  const runInternetSearch = (
    searchQuery: string,
    provider: InternetDiscoveryProviderFilter = internetProvider
  ) => {
    const normalizedQuery = searchQuery.trim();
    if (!normalizedQuery) {
      setInternetError("Enter a search term.");
      setHasInternetSearched(true);
      return;
    }

    internetAbortRef.current?.abort();
    const controller = new AbortController();
    internetAbortRef.current = controller;
    const generation = internetGenerationRef.current + 1;
    internetGenerationRef.current = generation;

    setInternetLoading(true);
    setInternetError(null);
    setHasInternetSearched(true);
    setSelectedItemId(null);

    searchInternetDiscovery({
      query: normalizedQuery,
      limit: 20,
      providers:
        provider === "all"
          ? ["commons", "wikipedia", "wikidata"]
          : [provider],
      signal: controller.signal,
    }).then((data) => {
      if (
        internetGenerationRef.current !== generation ||
        controller.signal.aborted
      ) {
        return;
      }

      const seen = new Set<string>();
      const uniqueItems = data.items.filter((item) => {
        const key = `${item.provider}:${item.providerItemId}`;
        if (seen.has(key)) {
          return false;
        }
        seen.add(key);
        return true;
      });
      setInternetItems(uniqueItems);
      setInternetError(null);
    }).catch((error) => {
      if (error instanceof Error && error.name === "AbortError") {
        return;
      }
      if (
        internetGenerationRef.current === generation &&
        !controller.signal.aborted
      ) {
        setInternetItems([]);
        setInternetError(
          error instanceof Error
            ? error.message
            : "Unable to search the internet."
        );
      }
    }).finally(() => {
      if (
        internetGenerationRef.current === generation &&
        !controller.signal.aborted
      ) {
        setInternetLoading(false);
        internetAbortRef.current = null;
      }
    });
  };

  const handleToggleInternetBookmark = (
    item: InternetDiscoveryResult
  ) => {
    const key = `${item.provider}:${item.providerItemId}`;
    if (pendingBookmarkIds.has(key)) {
      return;
    }

    const wasBookmarked = internetBookmarkIds.has(key);
    const previousBookmarks = internetBookmarks;

    setPendingBookmarkIds((current) => {
      const next = new Set(current);
      next.add(key);
      return next;
    });

    if (wasBookmarked) {
      setInternetBookmarks((current) =>
        current.filter(
          (bookmark) =>
            `${bookmark.provider}:${bookmark.providerItemId}` !== key
        )
      );
    } else {
      setInternetBookmarks((current) => [
        {
          ...item,
          bookmarkedAt: new Date().toISOString(),
        },
        ...current,
      ]);
    }

    const request = wasBookmarked
      ? removeInternetBookmark(item.provider, item.providerItemId)
      : saveInternetBookmark(item);

    request.then((savedBookmark) => {
      if (!wasBookmarked && savedBookmark) {
        setInternetBookmarks((current) => {
          const withoutCurrent = current.filter(
            (bookmark) =>
              `${bookmark.provider}:${bookmark.providerItemId}` !== key
          );
          return [savedBookmark, ...withoutCurrent];
        });
      }
    }).catch((error) => {
      setInternetBookmarks(previousBookmarks);
      setInternetBookmarkError(
        error instanceof Error
          ? error.message
          : "Unable to update internet bookmark."
      );
    }).finally(() => {
      setPendingBookmarkIds((current) => {
        const next = new Set(current);
        next.delete(key);
        return next;
      });
    });
  };

  const handleSelectImageFile = (file: File) => {
    visualSearchAbortRef.current?.abort();
    const controller = new AbortController();
    visualSearchAbortRef.current = controller;

    invalidateFeedRequests();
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
    setVisualSearchLoading(true);
    setVisualSearchError(null);
    setSelectedItemId(null);

    searchVisualIndex({
      file,
      limit: PAGE_SIZE,
      signal: controller.signal,
    }).then((data) => {
      if (
        visualSearchAbortRef.current !== controller ||
        controller.signal.aborted
      ) {
        return;
      }
      setItems(data.items);
      setTotal(data.total);
      setOffset(0);
      setVisualSearchError(null);
    }).catch((error) => {
      if (error instanceof Error && error.name === "AbortError") {
        return;
      }
      if (
        visualSearchAbortRef.current === controller &&
        !controller.signal.aborted
      ) {
        setVisualSearchError(
          error instanceof Error
            ? error.message
            : "Unable to run visual search."
        );
      }
    }).finally(() => {
      if (
        visualSearchAbortRef.current === controller &&
        !controller.signal.aborted
      ) {
        setVisualSearchLoading(false);
        visualSearchAbortRef.current = null;
      }
    });
  };

  const handleClearImage = () => {
    visualSearchAbortRef.current?.abort();
    visualSearchAbortRef.current = null;
    if (previewUrlRef.current) {
      URL.revokeObjectURL(previewUrlRef.current);
      previewUrlRef.current = null;
    }
    setUploadedPreview(null);
    setVisualSearchLoading(false);
    setVisualSearchError(null);
    invalidateFeedRequests();
    setOffset(0);
    setFeedRetryCount((count) => count + 1);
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
      onSelectWeb={() => handleSelectSection("web")}
      onSelectCollections={() => handleSelectSection("collections")}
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
            onAddToCollection={(item) =>
              setCollectionPickerTarget({
                kind: "local",
                item,
              })
            }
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
              if (activeSection === "web") {
                setQuery(value);
                setSelectedItemId(null);
                return;
              }
              invalidateFeedRequests();
              searchInputChangedRef.current = true;
              setOffset(0);
              setQuery(value);
            }}
            onSubmitSearch={() => {
              setSelectedItemId(null);
              if (activeSection === "web") {
                runInternetSearch(query);
              }
            }}
            onSelectImageFile={handleSelectImageFile}
            onClearImage={handleClearImage}
            onSelectSaved={() => handleSelectSection("saved")}
          />

          {activeSection !== "web" && activeSection !== "collections" ? (
            <CategoryFilters
              activeCategory={activeCategory}
              onSelectCategory={(category) => {
                invalidateFeedRequests();
                setOffset(0);
                setActiveCategory(category);
              }}
            />
          ) : (
            <div
              aria-label="Internet discovery providers"
              className="flex flex-wrap gap-2"
            >
              {(
                [
                  ["all", "All"],
                  ["commons", "Commons"],
                  ["wikipedia", "Wikipedia"],
                  ["wikidata", "Wikidata"],
                ] as const
              ).map(([provider, label]) => (
                <button
                  key={provider}
                  type="button"
                  aria-pressed={internetProvider === provider}
                  onClick={() => {
                    setInternetProvider(provider);
                    if (query.trim()) {
                      runInternetSearch(query, provider);
                    }
                  }}
                  className={`min-h-[44px] rounded-full px-4 py-2 text-xs font-medium transition-colors ${
                    internetProvider === provider
                      ? "bg-[#B9A4FF] text-[#111214]"
                      : "border border-[#303136] bg-[#17181B] text-[#92949B] hover:text-[#F5F5F3]"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          )}

          {sectionNote ? (
            <p className="text-xs leading-relaxed text-[#92949B]">
              {sectionNote}
            </p>
          ) : null}

          {activeSection === "collections" ? (
            <CollectionsWorkspace
              onBackToDiscover={() =>
                handleSelectSection("discover")
              }
            />
          ) : activeSection === "web" ? (
            <InternetDiscoveryFeed
              items={internetItems}
              isLoading={internetLoading}
              error={internetError}
              hasSearched={hasInternetSearched}
              bookmarkedIds={internetBookmarkIds}
              pendingBookmarkIds={pendingBookmarkIds}
              onToggleBookmark={handleToggleInternetBookmark}
              onAddToCollection={(item) =>
                setCollectionPickerTarget({
                  kind: "internet",
                  item,
                })
              }
              onRetry={() =>
                runInternetSearch(query || "architecture")
              }
            />
          ) : visualSearchLoading || isLoading ? (
            <div className="py-16 text-center text-sm text-[#92949B]">
              {visualSearchLoading
                ? "Searching visually..."
                : "Loading discoveries..."}
            </div>
          ) : visualSearchError || feedError ? (
            <div className="py-16 text-center">
              <p className="text-sm text-red-400">
                {visualSearchError ?? feedError}
              </p>
              <p className="mt-2 text-xs text-[#92949B]">
                Please check that the backend server is running.
              </p>
              <button
                type="button"
                onClick={() => {
                  if (visualSearchError) {
                    handleClearImage();
                    return;
                  }
                  invalidateFeedRequests();
                  setOffset(0);
                  setFeedRetryCount((count)=>count+1);
                }}
                className="mt-4 rounded-full bg-[#F5F5F3] px-5 py-2 text-sm font-medium text-[#111214] transition-opacity hover:opacity-80"
              >
                {visualSearchError ? "Clear image" : "Retry"}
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
                onAddToCollection={(item) =>
                  setCollectionPickerTarget({
                    kind: "local",
                    item,
                  })
                }
              />
              {activeSection === "saved" ? (
                <div className="space-y-4 border-t border-[#303136] pt-6">
                  <h2 className="text-lg font-medium text-[#F5F5F3]">
                    Internet discoveries
                  </h2>
                  <InternetDiscoveryFeed
                    items={internetBookmarks}
                    isLoading={internetBookmarkLoading}
                    error={internetBookmarkError}
                    hasSearched={true}
                    bookmarkedIds={internetBookmarkIds}
                    pendingBookmarkIds={pendingBookmarkIds}
                    onToggleBookmark={handleToggleInternetBookmark}
                    onRetry={() =>
                      {
                        setInternetBookmarkLoading(true);
                        setInternetBookmarkError(null);
                        setInternetBookmarkRetryCount((count) => count + 1);
                      }
                    }
                    onAddToCollection={(item) =>
                      setCollectionPickerTarget({
                        kind: "internet",
                        item,
                      })
                    }
                  />
                </div>
              ) : null}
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
      {collectionPickerFeedback ? (
        <div
          role="status"
          aria-live="polite"
          className="fixed bottom-24 left-1/2 z-[70] -translate-x-1/2 rounded-full bg-[#F5F5F3] px-5 py-3 text-sm font-medium text-[#111214] shadow-lg sm:bottom-6"
        >
          {collectionPickerFeedback}
        </div>
      ) : null}
      {collectionPickerTarget ? (
        <CollectionPicker
          target={collectionPickerTarget}
          onClose={() => setCollectionPickerTarget(null)}
          onAdded={(message) => {
            setCollectionPickerFeedback(message);
            window.setTimeout(
              () => setCollectionPickerFeedback(null),
              3000
            );
          }}
        />
      ) : null}
    </AppShell>
  );
}
