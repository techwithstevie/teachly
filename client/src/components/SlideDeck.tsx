import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { vscDarkPlus } from "react-syntax-highlighter/dist/esm/styles/prism";
import type { Slide } from "../types/lecture";

const BASE_URL = "http://localhost:5001";

interface SlideDeckProps {
  slide: Slide | null;
}

export default function SlideDeck({ slide }: SlideDeckProps) {
  if (!slide) return null;

  return (
    <div className="slide-card">
      <h1>{slide.title}</h1>
      <ul>
        {slide.bullets.map((b, i) => (
          <li key={i}>{b}</li>
        ))}
      </ul>

      {slide.chart_image_url && (
        <img
          className="chart-img"
          src={`${BASE_URL}${slide.chart_image_url}`}
          alt={slide.chart_data?.title ?? "chart"}
        />
      )}

      {slide.code_example && (
        <div className="code-block">
          <SyntaxHighlighter language="python" style={vscDarkPlus}>
            {slide.code_example.code}
          </SyntaxHighlighter>
        </div>
      )}
    </div>
  );
}
