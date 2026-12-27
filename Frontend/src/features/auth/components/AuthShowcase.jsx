import { useEffect, useState } from "react";

const SLIDES = [
  {
    image: "/auth-illustration.jpg",
    title: "DuckDB & AI SQL Analyst",
    sub: "Ask natural-language questions on any CSV",
    pct: 96,
    captionPrefix: "Make your data analysis easier and organized with ",
    captionHighlight: "Cereon AI",
  },
  {
    image: "/auth-illustration-2.jpg",
    title: "Automated Business Rules",
    sub: "Catch calculation, quantity & date errors",
    pct: 100,
    captionPrefix: "Validate every uploaded record with ",
    captionHighlight: "Zero Guesswork",
  },
  {
    image: "/auth-illustration-3.jpg",
    title: "Instant Charts & Reports",
    sub: "Dynamic schemas & root-cause insights",
    pct: 98,
    captionPrefix: "Turn raw spreadsheets into clear ",
    captionHighlight: "Executive Insights",
  },
];

export default function AuthShowcase({ initialIndex = 0 }) {
  const [activeIdx, setActiveIdx] = useState(initialIndex);

  useEffect(() => {
    const timer = setInterval(() => {
      setActiveIdx((prev) => (prev + 1) % SLIDES.length);
    }, 2200);
    return () => clearInterval(timer);
  }, []);

  const slide = SLIDES[activeIdx];

  return (
    <div className="auth-right">
      <div className="auth-right__panel">
        <div className="auth-right__art">
          <img key={slide.image} src={slide.image} alt={slide.title} />
          <div className="auth-right__float-card">
            <div>
              <div className="fc-title">{slide.title}</div>
              <div className="fc-sub">{slide.sub}</div>
            </div>
            <div
              className="fc-ring"
              style={{ background: `conic-gradient(#22c55e 0% ${slide.pct}%, #e5e7eb ${slide.pct}% 100%)` }}
            >
              <span>{slide.pct}%</span>
            </div>
          </div>
        </div>

        <div className="auth-right__dots">
          {SLIDES.map((s, idx) => (
            <button
              key={s.title}
              type="button"
              aria-label={`Slide ${idx + 1}`}
              className={idx === activeIdx ? "active" : ""}
              onClick={() => setActiveIdx(idx)}
              style={{
                width: idx === activeIdx ? 20 : 7,
                height: 7,
                borderRadius: 999,
                background: idx === activeIdx ? "#111318" : "#cbd5e1",
                padding: 0,
                transition: "all 0.25s ease",
              }}
            />
          ))}
        </div>

        <div className="auth-right__caption">
          {slide.captionPrefix}
          <strong>{slide.captionHighlight}</strong>
        </div>
      </div>
    </div>
  );
}
