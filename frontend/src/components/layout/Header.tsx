"use client";

import { Bookmark } from "lucide-react";
import { RefObject } from "react";
import { LensLogo } from "@/components/layout/LensLogo";
import { SearchBar } from "@/components/search/SearchBar";
import { NavSection, UploadedPreview } from "@/types/lens";

interface HeaderProps {
  activeSection: NavSection;
  query: string;
  savedCount: number;
  uploadedPreview: UploadedPreview | null;
  searchInputRef: RefObject<HTMLInputElement | null>;
  onQueryChange: (value: string) => void;
  onSubmitSearch: () => void;
  onSelectImageFile: (file: File) => void;
  onClearImage: () => void;
  onSelectSaved: () => void;
}

const SECTION_HEADINGS: Record<NavSection, string> = {
  discover: "Discover something interesting.",
  visual: "Visual similarity workspace.",
  web: "Independent web index.",
  social: "Public social discovery.",
  collections: "Curated collections.",
  saved: "Saved discoveries.",
};

export function Header({
  activeSection,
  query,
  savedCount,
  uploadedPreview,
  searchInputRef,
  onQueryChange,
  onSubmitSearch,
  onSelectImageFile,
  onClearImage,
  onSelectSaved,
}: HeaderProps) {
  return (
    <header className="space-y-4 pt-4 pb-2 sm:pt-7 sm:pb-4">
      {/* Compact mobile & tablet header bar */}
      <div className="flex items-center justify-between lg:hidden">
        <LensLogo />
        <button
          type="button"
          onClick={onSelectSaved}
          aria-label={`View saved items (${savedCount})`}
          className="inline-flex min-h-[44px] items-center gap-1.5 rounded-full border border-[#303136] bg-[#17181B] px-3.5 text-xs font-medium text-[#F5F5F3] transition-colors duration-150 hover:bg-[#292A30]"
        >
          <Bookmark className="h-3.5 w-3.5 text-[#B9A4FF]" aria-hidden="true" />
          <span>{savedCount}</span>
        </button>
      </div>

      {/* Editorial heading */}
      <div className="space-y-1.5">
        <h1 className="text-2xl font-medium tracking-tight text-[#F5F5F3] sm:text-3xl lg:text-[34px]">
          {SECTION_HEADINGS[activeSection]}
        </h1>
      </div>

      {/* Unified SearchBar */}
      <SearchBar
        query={query}
        activeSection={activeSection}
        onQueryChange={onQueryChange}
        onSubmitSearch={onSubmitSearch}
        uploadedPreview={uploadedPreview}
        onSelectImageFile={onSelectImageFile}
        onClearImage={onClearImage}
        inputRef={searchInputRef}
      />
    </header>
  );
}
