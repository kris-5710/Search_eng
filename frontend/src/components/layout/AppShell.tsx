"use client";

import { X } from "lucide-react";
import { ReactNode , useEffect} from "react";
import { MobileBottomNav } from "@/components/layout/MobileBottomNav";
import { Sidebar } from "@/components/layout/Sidebar";
import { NavSection } from "@/types/lens";

interface AppShellProps {
  activeSection: NavSection;
  savedCount: number;
  isProfileOpen: boolean;
  onSelectSection: (section: NavSection) => void;
  onSelectRecentSearch: (term: string) => void;
  onFocusSearch: () => void;
  onSelectWeb?: () => void;
  onSelectCollections?: () => void;
  onToggleProfile: (open: boolean) => void;
  children: ReactNode;
}

export function AppShell({
  activeSection,
  savedCount,
  isProfileOpen,
  onSelectSection,
  onSelectRecentSearch,
  onFocusSearch,
  onSelectWeb = () => {},
  onSelectCollections = () => {},
  onToggleProfile,
  children,
}: AppShellProps) {
   useEffect(() => {
    if (!isProfileOpen) return;

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onToggleProfile(false);
      }
    };

    window.addEventListener("keydown", handleKeyDown);

    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isProfileOpen, onToggleProfile]);
  return (
    <div className="min-h-screen bg-[#111214] text-[#F5F5F3]">
      <Sidebar
        activeSection={activeSection}
        savedCount={savedCount}
        onSelectSection={onSelectSection}
        onSelectRecentSearch={onSelectRecentSearch}
        onOpenSettings={() => onToggleProfile(true)}
      />

      <main className="min-h-screen pb-24 lg:pb-12 lg:pl-[240px]">
        <div className="mx-auto w-full max-w-[1600px] px-4 sm:px-6 lg:px-8">
          {children}
        </div>
      </main>

      <MobileBottomNav
        activeSection={activeSection}
        isProfileOpen={isProfileOpen}
        savedCount={savedCount}
        onSelectDiscover={() => {
          onToggleProfile(false);
          onSelectSection("discover");
        }}
        onSelectWeb={() => {
          onToggleProfile(false);
          onSelectWeb();
        }}
        onSelectCollections={() => {
          onToggleProfile(false);
          onSelectCollections();
        }}
        onFocusSearch={() => {
          onToggleProfile(false);
          onFocusSearch();
        }}
        onSelectSaved={() => {
          onToggleProfile(false);
          onSelectSection("saved");
        }}
        onOpenProfile={() => onToggleProfile(!isProfileOpen)}
      />

      {/* Lightweight Profile / Workspace status sheet */}
      {isProfileOpen ? (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Workspace and Phase 1.1 info"
          className="fixed inset-0 z-50 flex items-end justify-center bg-[#111214]/75 p-0 backdrop-blur-xs sm:items-center sm:p-4"
          onClick={() => onToggleProfile(false)}
        >
          <div
            className="w-full max-w-md rounded-t-2xl border border-[#303136] bg-[#17181B] p-6 sm:rounded-2xl"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-full border border-[#303136] bg-[#202125] text-sm font-medium text-[#B9A4FF]">
                  LS
                </div>
                <div>
                  <h2 className="text-base font-medium text-[#F5F5F3]">
                    Local Studio
                  </h2>
                  <p className="text-xs text-[#92949B]">
                    Lens Search Engine · Phase 1.1 Frontend
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => onToggleProfile(false)}
                aria-label="Close workspace panel"
                className="flex h-11 w-11 items-center justify-center rounded-full text-[#92949B] transition-colors duration-150 hover:bg-[#292A30] hover:text-[#F5F5F3]"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>

            <div className="mt-5 space-y-3 border-t border-[#303136] pt-4 text-xs leading-relaxed text-[#92949B]">
              <p>
                This frontend runs locally with curated demo assets and browser-only bookmarking.
              </p>
              <p>
                Saved items ({savedCount}) are stored in your browser&apos;s local storage. Web crawling, SQLite FTS5 indexing, and open-source visual search will connect in upcoming phases.
              </p>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
