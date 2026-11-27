import React from "react";

export function TangerineBrushUnderline({ className = "w-56 h-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 260 18" fill="none" className={className} aria-hidden="true">
      <path
        d="M4 12C54 4 142 3 254 10"
        stroke="#F47748"
        strokeWidth="6"
        strokeLinecap="round"
      />
      <path
        d="M18 15C85 11 170 10 236 14"
        stroke="#FFE39A"
        strokeWidth="2.5"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function CustomerStoryCollageSvg() {
  return (
    <svg viewBox="0 0 460 360" fill="none" className="w-full h-auto" role="img" aria-label="Customer stories, shopping basket, and delivery journey illustration">
      {/* Warm cream editorial backdrop card */}
      <rect x="12" y="16" width="210" height="190" rx="22" fill="#FFCCB4" stroke="#382A32" strokeWidth="2"/>
      <circle cx="84" cy="84" r="28" fill="#FFF9F1" stroke="#382A32" strokeWidth="2"/>
      <circle cx="76" cy="80" r="3" fill="#382A32"/>
      <circle cx="92" cy="80" r="3" fill="#382A32"/>
      <path d="M77 91C80 95 88 95 91 91" stroke="#382A32" strokeWidth="2" strokeLinecap="round"/>
      <path d="M44 166C44 134 62 118 84 118C106 118 124 134 124 166" fill="#F47748" stroke="#382A32" strokeWidth="2"/>
      <rect x="136" y="64" width="66" height="84" rx="12" fill="#FFFFFF" stroke="#382A32" strokeWidth="2"/>
      <path d="M148 84H190M148 98H182M148 112H176" stroke="#67595C" strokeWidth="2.5" strokeLinecap="round"/>
      <circle cx="169" cy="130" r="9" fill="#B8EBD1" stroke="#382A32" strokeWidth="1.5"/>

      {/* Second interconnected module: Lavender basket & product discovery */}
      <rect x="242" y="28" width="206" height="162" rx="22" fill="#DCC8FA" stroke="#382A32" strokeWidth="2"/>
      <rect x="268" y="54" width="54" height="64" rx="12" fill="#FFE39A" stroke="#382A32" strokeWidth="2"/>
      <circle cx="295" cy="80" r="11" fill="#E85C91" stroke="#382A32" strokeWidth="1.8"/>
      <rect x="336" y="54" width="88" height="24" rx="8" fill="#FFFFFF" stroke="#382A32" strokeWidth="1.8"/>
      <rect x="336" y="88" width="88" height="24" rx="8" fill="#FFFFFF" stroke="#382A32" strokeWidth="1.8"/>
      <rect x="268" y="132" width="156" height="34" rx="10" fill="#B8EBD1" stroke="#382A32" strokeWidth="2"/>
      <path d="M284 149H374" stroke="#382A32" strokeWidth="2.5" strokeLinecap="round"/>
      <circle cx="402" cy="149" r="6" fill="#F47748"/>

      {/* Connector thread */}
      <path d="M222 120C234 120 230 98 242 98" stroke="#382A32" strokeWidth="2" strokeDasharray="4 4"/>
      <path d="M180 206C180 232 230 232 230 250" stroke="#E85C91" strokeWidth="2.5" strokeDasharray="5 4"/>

      {/* Lower strip: Parcel & Cohort Story */}
      <rect x="36" y="226" width="388" height="118" rx="22" fill="#BCE2F3" stroke="#382A32" strokeWidth="2"/>
      <rect x="62" y="250" width="84" height="70" rx="14" fill="#FFE39A" stroke="#382A32" strokeWidth="2"/>
      <path d="M62 276H146M104 250V320" stroke="#382A32" strokeWidth="2"/>
      <circle cx="204" cy="285" r="22" fill="#F7BED5" stroke="#382A32" strokeWidth="2"/>
      <path d="M196 285L202 291L214 278" stroke="#382A32" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/>
      <rect x="252" y="254" width="144" height="62" rx="14" fill="#FFFFFF" stroke="#382A32" strokeWidth="2"/>
      <rect x="268" y="290" width="16" height="16" rx="4" fill="#B8EBD1"/>
      <rect x="292" y="280" width="16" height="26" rx="4" fill="#FFE39A"/>
      <rect x="316" y="272" width="16" height="34" rx="4" fill="#F47748"/>
      <rect x="340" y="264" width="16" height="42" rx="4" fill="#E85C91"/>
      <rect x="364" y="276" width="16" height="30" rx="4" fill="#DCC8FA"/>
    </svg>
  );
}

export function JourneyPanoramaSvg() {
  const steps = [
    { label: "Discovery", fill: "#FFE39A", x: 20 },
    { label: "Basket", fill: "#FFCCB4", x: 185 },
    { label: "Checkout", fill: "#F7BED5", x: 350 },
    { label: "Delivery", fill: "#BCE2F3", x: 515 },
    { label: "Repeat Story", fill: "#B8EBD1", x: 680 },
  ];
  return (
    <svg viewBox="0 0 840 120" fill="none" className="w-full h-auto" role="img" aria-label="Five-stage customer commerce journey diagram">
      <line x1="80" y1="54" x2="760" y2="54" stroke="#382A32" strokeWidth="2" strokeDasharray="6 5"/>
      {steps.map((s, idx) => (
        <g key={s.label} transform={`translate(${s.x}, 18)`}>
          <rect x="0" y="0" width="140" height="72" rx="18" fill={s.fill} stroke="#382A32" strokeWidth="2"/>
          <circle cx="24" cy="24" r="10" fill="#FFFFFF" stroke="#382A32" strokeWidth="1.5"/>
          <text x="24" y="28" textAnchor="middle" fontSize="10" fontWeight="700" fill="#382A32">{idx + 1}</text>
          <text x="20" y="54" fontSize="13" fontWeight="700" fill="#382A32">{s.label}</text>
        </g>
      ))}
    </svg>
  );
}
