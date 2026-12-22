"use client";

import { Bookmark, Compass, FolderHeart, Globe, Search, User } from "lucide-react";
import { NavSection } from "@/types/lens";

interface MobileBottomNavProps {
  activeSection: NavSection;
  isProfileOpen: boolean;
  savedCount: number;
  onSelectDiscover: () => void;
  onSelectWeb: () => void;
  onSelectCollections: () => void;
  onFocusSearch: () => void;
  onSelectSaved: () => void;
  onOpenProfile: () => void;
}

export function MobileBottomNav({
  activeSection,
  isProfileOpen,
  savedCount,
  onSelectDiscover,
  onSelectWeb,
  onSelectCollections,
  onFocusSearch,
  onSelectSaved,
  onOpenProfile,
}: MobileBottomNavProps) {
  const isDiscover = activeSection === "discover" && !isProfileOpen;
  const isWeb = activeSection === "web" && !isProfileOpen;
  const isCollections =
    activeSection === "collections" && !isProfileOpen;
  const isSaved = activeSection === "saved" && !isProfileOpen;

  return (
    <nav
      aria-label="Mobile bottom navigation"
      className="fixed inset-x-0 bottom-0 z-40 border-t border-[#303136] bg-[#17181B]/95 backdrop-blur-md lg:hidden"
    >
      <div className="mx-auto grid max-w-lg grid-cols-6 px-1 py-1.5">
        <button
          type="button"
          onClick={onSelectDiscover}
          aria-current={isDiscover ? "page" : undefined}
          className={`flex min-h-[48px] flex-col items-center justify-center gap-1 rounded-xl text-[11px] font-medium transition-colors duration-150 ${
            isDiscover ? "text-[#B9A4FF]" : "text-[#92949B] hover:text-[#F5F5F3]"
          }`}
        >
          <Compass className="h-5 w-5" aria-hidden="true" />
          <span>Discover</span>
        </button>

        <button
          type="button"
          onClick={onFocusSearch}
          className="flex min-h-[48px] flex-col items-center justify-center gap-1 rounded-xl text-[11px] font-medium text-[#92949B] transition-colors duration-150 hover:text-[#F5F5F3]"
        >
          <Search className="h-5 w-5" aria-hidden="true" />
          <span>Search</span>
        </button>

        <button
          type="button"
          onClick={onSelectWeb}
          aria-current={isWeb ? "page" : undefined}
          className={`flex min-h-[48px] flex-col items-center justify-center gap-1 rounded-xl text-[11px] font-medium transition-colors duration-150 ${
            isWeb
              ? "text-[#B9A4FF]"
              : "text-[#92949B] hover:text-[#F5F5F3]"
          }`}
        >
          <Globe className="h-5 w-5" aria-hidden="true" />
          <span>Web</span>
        </button>

        <button
          type="button"
          onClick={onSelectCollections}
          aria-current={isCollections ? "page" : undefined}
          className={`flex min-h-[48px] flex-col items-center justify-center gap-1 rounded-xl text-[11px] font-medium transition-colors duration-150 ${
            isCollections
              ? "text-[#B9A4FF]"
              : "text-[#92949B] hover:text-[#F5F5F3]"
          }`}
        >
          <FolderHeart className="h-5 w-5" aria-hidden="true" />
          <span>Boards</span>
        </button>

        <button
          type="button"
          onClick={onSelectSaved}
          aria-current={isSaved ? "page" : undefined}
          className={`relative flex min-h-[48px] flex-col items-center justify-center gap-1 rounded-xl text-[11px] font-medium transition-colors duration-150 ${
            isSaved ? "text-[#B9A4FF]" : "text-[#92949B] hover:text-[#F5F5F3]"
          }`}
        >
          <span className="relative">
            <Bookmark
              className="h-5 w-5"
              fill={isSaved ? "currentColor" : "none"}
              aria-hidden="true"
            />
            {savedCount > 0 ? (
              <span className="absolute -top-1.5 -right-2.5 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-[#B9A4FF] px-1 text-[10px] font-semibold text-[#111214]">
                {savedCount}
              </span>
            ) : null}
          </span>
          <span>Saved</span>
        </button>

        <button
          type="button"
          onClick={onOpenProfile}
          aria-current={isProfileOpen ? "page" : undefined}
          className={`flex min-h-[48px] flex-col items-center justify-center gap-1 rounded-xl text-[11px] font-medium transition-colors duration-150 ${
            isProfileOpen
              ? "text-[#B9A4FF]"
              : "text-[#92949B] hover:text-[#F5F5F3]"
          }`}
        >
          <User className="h-5 w-5" aria-hidden="true" />
          <span>Profile</span>
        </button>
      </div>
    </nav>
  );
}
