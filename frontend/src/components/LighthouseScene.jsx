import React, { useEffect, useState } from "react";

const BOLT_VARIANTS = [
  {
    id: "right-horizon",
    className: "right-[6%] top-[4%] w-[160px] sm:w-[210px] lg:w-[250px]",
    glowStyle: { backgroundPosition: "84% 18%" },
    mainPath: "M120 0 L104 48 L128 56 L96 122 L116 130 L82 205",
    branches: [
      "M104 48 L74 82 L64 108",
      "M128 56 L154 92 L166 116",
      "M96 122 L66 154",
    ],
  },
  {
    id: "mid-sky",
    className: "left-[36%] top-[2%] w-[150px] sm:w-[190px] lg:w-[230px]",
    glowStyle: { backgroundPosition: "44% 14%" },
    mainPath: "M95 0 L114 42 L88 54 L118 112 L94 126 L124 198",
    branches: [
      "M114 42 L144 74 L156 98",
      "M88 54 L62 94",
      "M118 112 L148 144",
    ],
  },
  {
    id: "far-right",
    className: "right-[18%] top-[6%] w-[140px] sm:w-[180px] lg:w-[220px]",
    glowStyle: { backgroundPosition: "74% 20%" },
    mainPath: "M108 0 L92 44 L110 52 L84 114 L102 124 L72 190",
    branches: [
      "M92 44 L60 72",
      "M110 52 L138 88 L148 112",
    ],
  },
];

/**
 * Layered stormy coastal night environment with multi-depth diagonal rain,
 * moving parallax ocean waves + foam + splashes, subtle fog, rotating golden
 * lighthouse beam, and randomized branching lightning with double-flash support.
 */
export default function LighthouseScene({ beaconRestored = false }) {
  const [lightning, setLightning] = useState({
    active: false,
    variantIndex: 0,
    intensity: 1,
  });

  useEffect(() => {
    if (typeof window === "undefined") return undefined;
    const motionQuery = window.matchMedia?.("(prefers-reduced-motion: reduce)");
    if (motionQuery?.matches) return undefined;

    let cancelled = false;
    let timers = [];

    const clearAll = () => {
      timers.forEach((id) => window.clearTimeout(id));
      timers = [];
    };

    const scheduleNextStrike = () => {
      // Varied interval between 8 and 18 seconds
      const delayMs = 8000 + Math.random() * 10000;
      const tMain = window.setTimeout(() => {
        if (cancelled) return;
        const variantIndex = Math.floor(Math.random() * BOLT_VARIANTS.length);
        const isDoubleFlash = Math.random() < 0.42;

        // Primary flash
        setLightning({ active: true, variantIndex, intensity: 1 });
        timers.push(
          window.setTimeout(() => {
            if (cancelled) return;
            setLightning((prev) => ({ ...prev, active: false }));

            if (isDoubleFlash) {
              timers.push(
                window.setTimeout(() => {
                  if (cancelled) return;
                  setLightning({ active: true, variantIndex, intensity: 0.78 });
                  timers.push(
                    window.setTimeout(() => {
                      if (cancelled) return;
                      setLightning((prev) => ({ ...prev, active: false }));
                      scheduleNextStrike();
                    }, 150)
                  );
                }, 110)
              );
            } else {
              scheduleNextStrike();
            }
          }, 190)
        );
      }, delayMs);
      timers.push(tMain);
    };

    // Trigger an initial subtle distant strike ~3.2s after load so the storm feels alive
    const tInitial = window.setTimeout(() => {
      if (cancelled) return;
      setLightning({ active: true, variantIndex: 0, intensity: 0.9 });
      timers.push(
        window.setTimeout(() => {
          if (cancelled) return;
          setLightning((prev) => ({ ...prev, active: false }));
          scheduleNextStrike();
        }, 180)
      );
    }, 3200);
    timers.push(tInitial);

    return () => {
      cancelled = true;
      clearAll();
    };
  }, []);

  const activeBolt = BOLT_VARIANTS[lightning.variantIndex] || BOLT_VARIANTS[0];
  const flashOpacity = lightning.active ? lightning.intensity : 0;

  return (
    <div
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden select-none"
      aria-hidden="true"
    >
      {/* 1. Deep Stormy Night Sky */}
      <div className="storm-sky absolute inset-0" />

      {/* 2. Environmental Lightning Flash & Cloud Illumination */}
      <div
        className="storm-lightning-env absolute inset-0 transition-opacity duration-100"
        style={{ opacity: flashOpacity * 0.45 }}
      />

      {/* 3. Layered Drifting Storm Clouds */}
      <div className="storm-clouds-far absolute inset-x-0 top-0 h-[50%] opacity-80" />
      <div
        className="storm-clouds-near absolute inset-x-0 top-[5%] h-[44%] transition-opacity duration-100"
        style={{ opacity: lightning.active ? 0.92 : 0.68 }}
      />

      {/* 4. Visible Branching Lightning Bolt in Distant Sky */}
      <svg
        viewBox="0 0 200 220"
        className={`absolute z-[1] transition-opacity duration-75 ${activeBolt.className}`}
        style={{
          opacity: flashOpacity,
          filter: "drop-shadow(0 0 10px rgba(186, 230, 253, 0.95))",
        }}
        fill="none"
      >
        <path
          d={activeBolt.mainPath}
          stroke="#f0f9ff"
          strokeWidth="2.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        {activeBolt.branches.map((branch, idx) => (
          <path
            key={idx}
            d={branch}
            stroke="#bae6fd"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
            opacity="0.85"
          />
        ))}
      </svg>

      {/* 5. Multi-Depth Diagonal Heavy Rain (3 coordinated speed layers) */}
      <div
        className="storm-rain-far absolute -inset-16 z-[2]"
        style={{ opacity: lightning.active ? 0.55 : 0.34 }}
      />
      <div
        className="storm-rain-mid absolute -inset-16 z-[3]"
        style={{ opacity: lightning.active ? 0.72 : 0.48 }}
      />
      <div
        className="storm-rain-near absolute -inset-16 z-[5]"
        style={{ opacity: lightning.active ? 0.75 : 0.52 }}
      />

      {/* 6. Prominent Lighthouse on Left Headland + Rotating Golden Beam */}
      <div className="lighthouse-anchor absolute bottom-[104px] left-[-10px] z-[4] sm:bottom-[120px] sm:left-2 lg:bottom-[136px] lg:left-6">
        {/* Rotating Golden Light Beam originating from the lantern room */}
        <div
          className={`lighthouse-beam-pivot ${
            beaconRestored ? "lighthouse-beam-restored" : ""
          }`}
        >
          <div className="lighthouse-beam-cone" />
          <div className="lighthouse-beam-core" />
        </div>

        {/* Lighthouse Tower & Cliff Silhouette */}
        <svg
          viewBox="0 0 220 340"
          className="h-[235px] w-[152px] drop-shadow-[0_12px_28px_rgba(0,0,0,0.88)] sm:h-[295px] sm:w-[192px] lg:h-[345px] lg:w-[222px]"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          <defs>
            <linearGradient id="cliffGrad" x1="0" y1="220" x2="0" y2="340" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#142235" />
              <stop offset="100%" stopColor="#050b14" />
            </linearGradient>
            <linearGradient id="towerGrad" x1="68" y1="78" x2="128" y2="255" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#2c4059" />
              <stop offset="55%" stopColor="#192739" />
              <stop offset="100%" stopColor="#0d1724" />
            </linearGradient>
            <radialGradient id="lanternGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#fef3c7" stopOpacity="1" />
              <stop offset="45%" stopColor="#fbbf24" stopOpacity="0.92" />
              <stop offset="100%" stopColor="#f59e0b" stopOpacity="0" />
            </radialGradient>
          </defs>

          {/* Rugged Granite Cliff / Headland */}
          <path
            d="M0 262 L24 246 L52 248 L72 238 L128 242 L156 264 L194 286 L215 340 L0 340 Z"
            fill="url(#cliffGrad)"
          />
          <path
            d="M0 278 L40 266 L76 272 L116 260 L150 282 L185 304 L198 340 L0 340 Z"
            fill="#091320"
            opacity="0.75"
          />

          {/* Keeper's Cottage Silhouette beside tower */}
          <path d="M20 248 L20 218 L42 204 L66 218 L66 248 Z" fill="#111f30" />
          <rect x="34" y="226" width="10" height="11" rx="1" fill="#fbbf24" fillOpacity="0.5" />

          {/* Lighthouse Base & Stone Tower */}
          <path d="M72 246 L82 96 L114 96 L124 246 Z" fill="url(#towerGrad)" />
          <path d="M77 174 L119 174 L120 194 L76 194 Z" fill="#0f1b2a" opacity="0.78" />
          <path d="M80 124 L116 124 L117 142 L79 142 Z" fill="#0f1b2a" opacity="0.78" />

          {/* Lightning Rim Reflection on Lighthouse */}
          <path
            d="M72 246 L82 96 L87 96 L78 246 Z"
            fill="#bae6fd"
            opacity={lightning.active ? "0.38" : "0"}
          />
          {/* Tower Rim Highlight from Beacon */}
          <path
            d="M111 96 L114 96 L124 246 L119 246 Z"
            fill="#f59e0b"
            opacity={beaconRestored ? "0.34" : "0.18"}
          />

          {/* Gallery Deck & Railing */}
          <rect x="74" y="90" width="48" height="7" rx="2" fill="#1e2d40" />
          <rect x="78" y="83" width="40" height="2" fill="#334863" />

          {/* Lantern Room Glass & Roof */}
          <rect x="84" y="60" width="28" height="24" rx="2" fill="#132235" stroke="#475e7b" strokeWidth="1.5" />
          <circle
            cx="98"
            cy="72"
            r={beaconRestored ? "17" : "13"}
            fill="url(#lanternGlow)"
            className="animate-beacon"
          />
          <circle cx="98" cy="72" r="4.5" fill="#fef3c7" />
          <path d="M80 60 L98 42 L116 60 Z" fill="#162334" />
          <line x1="98" y1="34" x2="98" y2="43" stroke="#64748b" strokeWidth="2" />
        </svg>
      </div>

      {/* 7. Subtle Horizon Coastal Fog */}
      <div className="storm-mist absolute inset-x-0 bottom-[105px] z-[4] h-28 sm:bottom-[120px] lg:bottom-[138px]" />

      {/* 8. Continuously Moving Layered Ocean Waves, White Foam & Splashes */}
      <div className="absolute inset-x-0 bottom-0 z-[5] h-[155px] overflow-hidden sm:h-[175px] lg:h-[195px]">
        {/* Lightning Reflection Sheen across Ocean */}
        <div
          className="absolute inset-0 bg-gradient-to-b from-sky-200/20 via-sky-300/10 to-transparent transition-opacity duration-100"
          style={{ opacity: flashOpacity * 0.7 }}
        />

        {/* Far Swell Layer */}
        <svg
          className="ocean-wave-far absolute bottom-[64px] left-0 h-[76px] w-[200%] sm:bottom-[72px]"
          viewBox="0 0 1440 90"
          preserveAspectRatio="none"
        >
          <path
            d="M0,40 C120,18 240,62 360,40 C480,18 600,62 720,40 C840,18 960,62 1080,40 C1200,18 1320,62 1440,40 L1440,90 L0,90 Z"
            fill="#0e2942"
            fillOpacity="0.9"
          />
          <path
            d="M0,40 C120,18 240,62 360,40 C480,18 600,62 720,40 C840,18 960,62 1080,40 C1200,18 1320,62 1440,40"
            fill="none"
            stroke="#bae6fd"
            strokeOpacity="0.22"
            strokeWidth="2"
          />
        </svg>

        {/* Mid Storm Wave Layer + White Crest Foam */}
        <svg
          className="ocean-wave-mid absolute bottom-[30px] left-0 h-[78px] w-[200%] sm:bottom-[36px]"
          viewBox="0 0 1440 90"
          preserveAspectRatio="none"
        >
          <path
            d="M0,42 C130,16 250,66 360,42 C480,16 600,66 720,42 C840,16 960,66 1080,42 C1200,16 1320,66 1440,42 L1440,90 L0,90 Z"
            fill="#0a1f34"
            fillOpacity="0.95"
          />
          <path
            d="M0,42 C130,16 250,66 360,42 C480,16 600,66 720,42 C840,16 960,66 1080,42 C1200,16 1320,66 1440,42"
            fill="none"
            stroke="#e0f2fe"
            strokeOpacity="0.34"
            strokeWidth="2.5"
          />
        </svg>

        {/* Foreground Crashing Wave + Bright Shoreline Foam */}
        <svg
          className="ocean-wave-near absolute bottom-0 left-0 h-[68px] w-[200%]"
          viewBox="0 0 1440 90"
          preserveAspectRatio="none"
        >
          <path
            d="M0,36 C120,60 240,12 360,36 C480,60 600,12 720,36 C840,60 960,12 1080,36 C1200,60 1320,12 1440,36 L1440,90 L0,90 Z"
            fill="#061220"
          />
          <path
            d="M0,36 C120,60 240,12 360,36 C480,60 600,12 720,36 C840,60 960,12 1080,36 C1200,60 1320,12 1440,36"
            fill="none"
            stroke="#f0f9ff"
            strokeOpacity="0.46"
            strokeWidth="3"
          />
        </svg>

        {/* Occasional Coastal Rock & Shoreline Splashes */}
        <div className="ocean-splash-left absolute bottom-[68px] left-[118px] h-12 w-20 sm:bottom-[80px] sm:left-[156px]">
          <svg viewBox="0 0 80 48" className="h-full w-full" fill="none">
            <path d="M18 44 Q28 18 42 26 Q50 8 60 30 Q68 20 74 44" stroke="#e0f2fe" strokeOpacity="0.65" strokeWidth="2.2" strokeLinecap="round" />
            <circle cx="28" cy="20" r="2" fill="#f0f9ff" fillOpacity="0.7" />
            <circle cx="48" cy="11" r="2.2" fill="#f0f9ff" fillOpacity="0.75" />
            <circle cx="63" cy="22" r="1.8" fill="#bae6fd" fillOpacity="0.65" />
          </svg>
        </div>

        <div className="ocean-splash-right absolute bottom-[44px] right-[6%] h-10 w-20 sm:bottom-[54px]">
          <svg viewBox="0 0 80 48" className="h-full w-full" fill="none">
            <path d="M14 44 Q26 20 38 28 Q50 12 64 42" stroke="#e0f2fe" strokeOpacity="0.55" strokeWidth="2" strokeLinecap="round" />
            <circle cx="32" cy="18" r="1.8" fill="#f0f9ff" fillOpacity="0.65" />
            <circle cx="53" cy="15" r="2" fill="#bae6fd" fillOpacity="0.6" />
          </svg>
        </div>
      </div>
    </div>
  );
}
