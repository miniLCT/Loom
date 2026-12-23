"use client";

export function LoomLogo({ size = 26 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className="shrink-0"
    >
      <rect
        x="1.5"
        y="1.5"
        width="29"
        height="29"
        rx="8"
        fill="url(#loom_bg)"
        stroke="url(#loom_stroke)"
        strokeWidth="1.2"
      />
      {/* Warp & weft woven threads */}
      <path
        d="M9 11.5H23M9 20.5H23"
        stroke="url(#loom_thread_h)"
        strokeWidth="2.1"
        strokeLinecap="round"
      />
      <path
        d="M12.5 8.5V23.5M19.5 8.5V23.5"
        stroke="url(#loom_thread_v)"
        strokeWidth="2.1"
        strokeLinecap="round"
      />
      {/* Central woven diamond intersection */}
      <circle cx="16" cy="16" r="2.2" fill="#E0E7FF" />
      <defs>
        <linearGradient id="loom_bg" x1="2" y1="2" x2="30" y2="30" gradientUnits="userSpaceOnUse">
          <stop stopColor="#1E1B4B" />
          <stop offset="1" stopColor="#0F172A" />
        </linearGradient>
        <linearGradient id="loom_stroke" x1="2" y1="2" x2="30" y2="30" gradientUnits="userSpaceOnUse">
          <stop stopColor="#818CF8" stopOpacity="0.7" />
          <stop offset="1" stopColor="#38BDF8" stopOpacity="0.35" />
        </linearGradient>
        <linearGradient id="loom_thread_h" x1="9" y1="16" x2="23" y2="16" gradientUnits="userSpaceOnUse">
          <stop stopColor="#818CF8" />
          <stop offset="1" stopColor="#38BDF8" />
        </linearGradient>
        <linearGradient id="loom_thread_v" x1="16" y1="8.5" x2="16" y2="23.5" gradientUnits="userSpaceOnUse">
          <stop stopColor="#C084FC" />
          <stop offset="1" stopColor="#818CF8" />
        </linearGradient>
      </defs>
    </svg>
  );
}
