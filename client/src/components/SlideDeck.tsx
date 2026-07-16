import type { Slide } from "../types/course";

const BASE_URL = "http://localhost:5001";

interface SlideDeckProps {
  slide: Slide | null;
  courseTitle?: string;
  slideNumber?: number;
  slideCount?: number;
}

export default function SlideDeck({
  slide,
  courseTitle = "Teachly",
  slideNumber = 0,
  slideCount = 0,
}: SlideDeckProps) {
  if (!slide) {
    return (
      <div className="slide-frame">
        <div className="slide-frame-inner">
          <p style={{ color: "var(--paper-muted)" }}>No slide selected.</p>
        </div>
      </div>
    );
  }

  const chartSrc = slide.chart_image_url
    ? slide.chart_image_url.startsWith("http")
      ? slide.chart_image_url
      : `${BASE_URL}${slide.chart_image_url}`
    : null;

  const hasMedia = Boolean(chartSrc || slide.code_example);

  return (
    <article className="slide-frame" aria-label={slide.title}>
      <div className="slide-frame-inner">
        <div className="slide-kicker">
          {slide.code_example ? "Lecture · live code demo" : "Lecture slide"}
        </div>
        <h1 className="slide-title">{slide.title}</h1>
        <hr className="slide-rule" />

        <div className={`slide-body ${hasMedia ? "has-media" : ""}`}>
          <ul className="slide-bullets">
            {(slide.bullets || []).map((b, i) => (
              <li key={i}>{b}</li>
            ))}
          </ul>

          {hasMedia && (
            <div className="slide-media">
              {chartSrc && (
                <div className="slide-chart">
                  <img
                    src={chartSrc}
                    alt={slide.chart_data?.title || "Chart"}
                  />
                </div>
              )}
              {slide.code_example && (
                <>
                  <pre className="slide-code">
                    <code>{slide.code_example.code}</code>
                  </pre>
                  {slide.code_example.explanation && (
                    <p className="slide-code-caption">
                      {slide.code_example.explanation}
                    </p>
                  )}
                  {slide.code_example.expected_output?.trim() && (
                    <p className="slide-code-caption">
                      Expected output: {slide.code_example.expected_output}
                    </p>
                  )}
                </>
              )}
            </div>
          )}
        </div>

        <footer className="slide-footer">
          <span className="slide-footer-brand">{courseTitle}</span>
          <span>
            {slideNumber > 0 && slideCount > 0
              ? `${slideNumber} / ${slideCount}`
              : ""}
          </span>
        </footer>
      </div>
    </article>
  );
}