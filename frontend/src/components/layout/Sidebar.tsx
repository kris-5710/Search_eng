"use client";

import {
  Bookmark,
  Compass,
  FolderHeart,
  Globe,
  ScanSearch,
  Settings,
  Users,
} from "lucide-react";
import { LensLogo } from "@/components/layout/LensLogo";
import { RECENT_SEARCHES } from "@/lib/demo-data";
import { NavSection } from "@/types/lens";

interface SidebarProps {
  activeSection: NavSection;
  savedCount: number;
  onSelectSection: (section: NavSection) => void;
  onSelectRecentSearch: (term: string) => void;
  onOpenSettings: () => void;
}

const NAV_ITEMS: Array<{
  id: NavSection;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}> = [
  { id: "discover", label: "Discover", icon: Compass },
  { id: "visual", label: "Visual Search", icon: ScanSearch },
  { id: "web", label: "Web Search", icon: Globe },
  { id: "social", label: "Social Search", icon: Users },
  { id: "collections", label: "Collections", icon: FolderHeart },
  { id: "saved", label: "Saved", icon: Bookmark },
];

export function Sidebar({
  activeSection,
  savedCount,
  onSelectSection,
  onSelectRecentSearch,
  onOpenSettings,
}: SidebarProps) {
  return (
    <aside
      aria-label="Primary sidebar navigation"
      className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:flex lg:w-[240px] lg:flex-col lg:justify-between lg:border-r lg:border-[#303136] lg:bg-[#17181B] lg:px-4 lg:py-5"
    >
      <div className="space-y-7 overflow-y-auto pr-1">
        {/* Wordmark */}
        <div className="px-2">
          <LensLogo />
        </div>

        {/* Navigation links */}
        <nav aria-label="Main sections" className="space-y-1">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const isActive = activeSection === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => onSelectSection(id)}
                aria-current={isActive ? "page" : undefined}
                className={`flex min-h-[42px] w-full items-center justify-between rounded-xl px-3 py-2 text-left text-[14px] font-medium transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B9A4FF] ${
                  isActive
                    ? "bg-[#202125] text-[#F5F5F3]"
                    : "text-[#92949B] hover:bg-[#292A30] hover:text-[#F5F5F3]"
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon
                    className={`h-[18px] w-[18px] ${
                      isActive ? "text-[#B9A4FF]" : "text-current"
                    }`}
                  />
                  <span>{label}</span>
                </span>
                {id === "saved" && savedCount > 0 ? (
                  <span className="rounded-full bg-[#292A30] px-2 py-0.5 text-[11px] font-medium text-[#B9A4FF]">
                    {savedCount}
                  </span>
                ) : null}
              </button>
            );
          })}
        </nav>

        {/* Recent searches */}
        <div className="space-y-2 border-t border-[#303136] pt-5">
          <p className="px-3 text-[11px] font-medium tracking-wider text-[#92949B] uppercase">
            Recent searches
          </p>
          <ul className="space-y-0.5">
            {RECENT_SEARCHES.map((term) => (
              <li key={term}>
                <button
                  type="button"
                  onClick={() => onSelectRecentSearch(term)}
                  className="w-full truncate rounded-lg px-3 py-1.5 text-left text-[13px] text-[#92949B] transition-colors duration-150 hover:bg-[#292A30] hover:text-[#F5F5F3]"
                >
                  {term}
                </button>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Bottom Profile & Settings */}
      <div className="border-t border-[#303136] pt-4">
        <div className="flex items-center justify-between gap-2 rounded-xl px-2 py-1.5">
          <div className="flex min-w-0 items-center gap-2.5">
            <div
              aria-hidden="true"
              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-[#303136] bg-[#202125] text-xs font-medium text-[#B9A4FF]"
            >
              LS
            </div>
            <div className="min-w-0">
              <p className="truncate text-[13px] font-medium text-[#F5F5F3]">
                Local Studio
              </p>
              <p className="truncate text-[11px] text-[#92949B]">
                Phase 1.1 Demo
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onOpenSettings}
            aria-label="Open workspace settings"
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-[#92949B] transition-colors duration-150 hover:bg-[#292A30] hover:text-[#F5F5F3] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B9A4FF]"
          >
            <Settings className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      </div>
    </aside>
  );
}
