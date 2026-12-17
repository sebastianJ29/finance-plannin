export function Logo({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <defs>
        <linearGradient id="fs-logo" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#22C7F0" />
          <stop offset="1" stopColor="#2563FF" />
        </linearGradient>
      </defs>
      <rect width="48" height="48" rx="13" fill="url(#fs-logo)" />
      <path d="M12 16h18c4 0 6 2.4 6 5.4S34 27 30 27H19v6h-7z" fill="#fff" opacity="0.97" />
      <path d="M19 27h9.5c2 0 3.2 1.1 3.2 2.7s-1.2 2.7-3.2 2.7H19z" fill="#fff" opacity="0.5" />
    </svg>
  );
}
