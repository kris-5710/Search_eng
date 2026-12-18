interface LensLogoProps {
  compact?: boolean;
}

export function LensLogo({ compact = false }: LensLogoProps) {
  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <svg
        width="26"
        height="26"
        viewBox="0 0 28 28"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        <rect
          x="2"
          y="2"
          width="24"
          height="24"
          rx="8"
          fill="#202125"
          stroke="#303136"
          strokeWidth="1.5"
        />
        <circle cx="14" cy="14" r="5.5" stroke="#B9A4FF" strokeWidth="1.75" />
        <circle cx="14" cy="14" r="1.8" fill="#F5F5F3" />
      </svg>
      {!compact ? (
        <span className="text-[17px] font-semibold tracking-tight text-[#F5F5F3]">
          Lens
        </span>
      ) : null}
    </div>
  );
}
