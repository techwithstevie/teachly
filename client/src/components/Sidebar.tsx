import type { Slide } from "../types/lecture";

interface SidebarProps {
  slides: Slide[];
  activeIdx: number;
  onSelect: (idx: number) => void;
}

export default function Sidebar({ slides, activeIdx, onSelect }: SidebarProps) {
  return (
    <div className="sidebar">
      {slides.map((slide, i) => (
        <div
          key={i}
          className={`sidebar-item ${i === activeIdx ? "active" : ""}`}
          onClick={() => onSelect(i)}
        >
          {i + 1}. {slide.title}
        </div>
      ))}
    </div>
  );
}
