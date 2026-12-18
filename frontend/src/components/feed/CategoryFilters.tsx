"use client";

import { DISCOVERY_CATEGORIES } from "@/lib/demo-data";
import { DiscoveryCategory } from "@/types/lens";

interface CategoryFiltersProps {
  activeCategory: DiscoveryCategory;
  onSelectCategory: (category: DiscoveryCategory) => void;
}

export function CategoryFilters({
  activeCategory,
  onSelectCategory,
}: CategoryFiltersProps) {
  return (
    <nav
      aria-label="Discovery categories"
      className="no-scrollbar -mx-4 flex items-center gap-2 overflow-x-auto px-4 py-1 sm:mx-0 sm:px-0"
    >
      {DISCOVERY_CATEGORIES.map((category) => {
        const isActive = category === activeCategory;
        return (
          <button
            key={category}
            type="button"
            onClick={() => onSelectCategory(category)}
            aria-pressed={isActive}
            className={`min-h-[40px] shrink-0 rounded-full px-4 py-2 text-[13px] font-medium transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B9A4FF] ${
              isActive
                ? "bg-[#F5F5F3] text-[#111214]"
                : "border border-[#303136] bg-[#17181B] text-[#92949B] hover:bg-[#292A30] hover:text-[#F5F5F3]"
            }`}
          >
            {category}
          </button>
        );
      })}
    </nav>
  );
}
