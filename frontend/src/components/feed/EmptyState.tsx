"use client";

import { SearchX } from "lucide-react";

interface EmptyStateProps {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}

export function EmptyState({
  title,
  description,
  actionLabel = "Reset filters",
  onAction,
}: EmptyStateProps) {
  return (
    <section
      aria-label="No results"
      className="mx-auto my-12 flex max-w-md flex-col items-center rounded-2xl border border-[#303136] bg-[#17181B] px-6 py-12 text-center"
    >
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-[#202125] text-[#B9A4FF]">
        <SearchX className="h-5 w-5" aria-hidden="true" />
      </div>
      <h2 className="text-base font-medium text-[#F5F5F3]">{title}</h2>
      <p className="mt-2 text-sm leading-relaxed text-[#92949B]">
        {description}
      </p>
      {onAction ? (
        <button
          type="button"
          onClick={onAction}
          className="mt-5 min-h-[44px] rounded-full border border-[#303136] bg-[#202125] px-5 py-2.5 text-sm font-medium text-[#F5F5F3] transition-colors duration-150 hover:border-[#B9A4FF]/60 hover:bg-[#292A30] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B9A4FF]"
        >
          {actionLabel}
        </button>
      ) : null}
    </section>
  );
}
