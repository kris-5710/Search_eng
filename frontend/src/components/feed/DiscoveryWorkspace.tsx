"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { CategoryFilters } from "@/components/feed/CategoryFilters";
import { ImageDetailView } from "@/components/feed/ImageDetailView";
import { MasonryFeed } from "@/components/feed/MasonryFeed";
import { AppShell } from "@/components/layout/AppShell";
import { Header } from "@/components/layout/Header";
import {
  DEMO_ITEMS,
  filterDiscoveryItems,
  getRelatedItems,
} from "@/lib/demo-data";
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

export function DiscoveryWorkspace() {
  const [activeSection, setActiveSection] = useState<NavSection>("discover");
  const [activeCategory, setActiveCategory] = useState<DiscoveryCategory>("All");
  const [query, setQuery] = useState("");
  const [selectedItemId, setSelectedItemId] = useState<string | null>(null);
  const [isProfileOpen, setIsProfileOpen] = useState(false);
  const [uploadedPreview, setUploadedPreview] =
    useState<UploadedPreview | null>(null);

  const searchInputRef = useRef<HTMLInputElement>(null);
  const previewUrlRef = useRef<string | null>(null);
  const { savedIds, toggleSave } = useSavedItems();

  useEffect(() => {
    return () => {
      if (previewUrlRef.current) {
        URL.revokeObjectURL(previewUrlRef.current);
      }
    };
  }, []);

  const selectedItem = useMemo(
    () => DEMO_ITEMS.find((item) => item.id === selectedItemId) ?? null,
    [selectedItemId]
  );

  const filteredItems = useMemo(
    () =>
      filterDiscoveryItems(DEMO_ITEMS, {
        query,
        category: activeCategory,
        onlySaved: activeSection === "saved",
        savedIds,
      }),
    [query, activeCategory, activeSection, savedIds]
  );

  const relatedItems = useMemo(
    () => (selectedItem ? getRelatedItems(selectedItem, DEMO_ITEMS, 8) : []),
    [selectedItem]
  );

  const handleSelectSection = (section: NavSection) => {
    setActiveSection(section);
    setSelectedItemId(null);
  };

  const handleSelectRecentSearch = (term: string) => {
    setActiveSection("discover");
    setSelectedItemId(null);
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
    setQuery("");
    setActiveCategory("All");
    if (activeSection === "saved") {
      setActiveSection("discover");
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
            onQueryChange={setQuery}
            onSubmitSearch={() => setSelectedItemId(null)}
            onSelectImageFile={handleSelectImageFile}
            onClearImage={handleClearImage}
            onSelectSaved={() => handleSelectSection("saved")}
          />

          <CategoryFilters
            activeCategory={activeCategory}
            onSelectCategory={setActiveCategory}
          />

          {sectionNote ? (
            <p className="text-xs leading-relaxed text-[#92949B]">
              {sectionNote}
            </p>
          ) : null}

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
                : "No local demo items matched your filter. Reset filters to view all 12 curated items."
            }
            onToggleSave={toggleSave}
            onOpenDetail={handleOpenDetail}
            onResetFilters={handleResetFilters}
          />
        </div>
      )}
    </AppShell>
  );
}
