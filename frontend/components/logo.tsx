export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden="true">
      <path
        d="M16 2C25 6 28 13 26.5 19.5 25 26 20 29.5 16 30 12 29.5 7 26 5.5 19.5 4 13 7 6 16 2Z"
        fill="currentColor"
      />
      <path d="M16 6v24" stroke="#f8f4ea" strokeWidth="1.4" />
      <circle cx="16" cy="18" r="5.6" fill="none" stroke="#f8f4ea" strokeWidth="1.6" />
      <circle cx="16" cy="18" r="2" fill="#f3b63a" />
    </svg>
  );
}

export function Logo() {
  return (
    <span className="flex items-center gap-2.5">
      <LogoMark className="size-8 text-forest" />
      <span className="font-display text-[1.45rem] leading-none text-forest">BlightLens</span>
    </span>
  );
}
