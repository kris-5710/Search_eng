"use client";

import Image from "next/image";
import { ArrowRight, Search, X } from "lucide-react";
import { RefObject } from "react";
import { ImageUploadButton } from "@/components/search/ImageUploadButton";
import { UploadedPreview } from "@/types/lens";

interface SearchBarProps {
  query: string;
  activeSection?: "discover" | "visual" | "web" | "social" | "collections" | "saved";
  onQueryChange: (value: string) => void;
  onSubmitSearch: () => void;
  uploadedPreview: UploadedPreview | null;
  onSelectImageFile: (file: File) => void;
  onClearImage: () => void;
  inputRef?: RefObject<HTMLInputElement | null>;
}

export function SearchBar({
  query,
  activeSection = "discover",
  onQueryChange,
  onSubmitSearch,
  uploadedPreview,
  onSelectImageFile,
  onClearImage,
  inputRef,
}: SearchBarProps) {
  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onSubmitSearch();
  };

  return (
    <div className="w-full max-w-3xl">
      <form
        onSubmit={handleSubmit}
        role="search"
        aria-label="Search visual discoveries"
        className="flex items-center gap-1.5 rounded-full border border-[#303136] bg-[#202125] px-3 py-1.5 transition-colors duration-150 focus-within:border-[#B9A4FF]/70 sm:px-4"
      >
        <Search
          className="ml-1 h-[18px] w-[18px] shrink-0 text-[#92949B]"
          aria-hidden="true"
        />

        <input
          ref={inputRef}
          type="search"
          value={query}
          onChange={(event) => onQueryChange(event.target.value)}
          placeholder={
            activeSection === "web"
              ? "Search the public internet..."
              : "Search anything or upload an image..."
          }
          aria-label={
            activeSection === "web"
              ? "Search Wikimedia Commons, Wikipedia and Wikidata"
              : "Search anything or upload an image"
          }
          className="min-h-[44px] w-full bg-transparent px-2 text-sm text-[#F5F5F3] placeholder:text-[#92949B] focus:outline-none sm:text-[15px]"
        />

        {query ? (
          <button
            type="button"
            onClick={() => onQueryChange("")}
            aria-label="Clear search query"
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-[#92949B] transition-colors duration-150 hover:bg-[#292A30] hover:text-[#F5F5F3]"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        ) : null}

        <ImageUploadButton onSelectFile={onSelectImageFile} />

        <button
          type="submit"
          aria-label={
            activeSection === "web"
              ? "Run internet discovery search"
              : "Run local demo search"
          }
          className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-[#B9A4FF] text-[#111214] transition-opacity duration-150 hover:opacity-90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B9A4FF]"
        >
          <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </button>
      </form>

      {uploadedPreview ? (
        <div
          role="status"
          aria-live="polite"
          className="mt-3 flex items-center justify-between gap-3 rounded-2xl border border-[#303136] bg-[#17181B] px-3 py-2.5"
        >
          <div className="flex min-w-0 items-center gap-3">
            <div className="relative h-11 w-11 shrink-0 overflow-hidden rounded-lg border border-[#303136] bg-[#202125]">
              <Image
                src={uploadedPreview.previewUrl}
                alt={`Selected preview: ${uploadedPreview.name}`}
                fill
                unoptimized
                className="object-cover"
              />
            </div>
            <div className="min-w-0">
              <p className="truncate text-xs font-medium text-[#F5F5F3]">
                {uploadedPreview.name}
              </p>
              <p className="text-[11px] text-[#92949B]">
                Visual search image
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClearImage}
            aria-label="Remove selected preview image"
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-[#92949B] transition-colors duration-150 hover:bg-[#292A30] hover:text-[#F5F5F3]"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      ) : null}
    </div>
  );
}
