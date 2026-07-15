import { useState } from "react";
import SlideDeck from "./components/SlideDeck.tsx";
import Sidebar from "./components/Sidebar.tsx";
import NotesPanel from "./components/NotesPanel.tsx";
import { generateLecture, exportLecture } from "./api.ts";
import type { Lecture, AudienceLevel } from "./types/lecture";

export default function App() {
  const [topic, setTopic] = useState<string>("");
  const [audienceLevel, setAudienceLevel] = useState<AudienceLevel>("intermediate");
  const [lecture, setLecture] = useState<Lecture | null>(null);
  const [activeSlideIdx, setActiveSlideIdx] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(false);
  const [showNotes, setShowNotes] = useState<boolean>(true);

  const handleGenerate = async () => {
    if (!topic.trim()) return;
    setLoading(true);
    try {
      const data = await generateLecture(topic, audienceLevel);
      setLecture(data);
      setActiveSlideIdx(0);
    } catch (err) {
      alert("Failed to generate lecture: " + (err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async () => {
    if (!lecture) return;
    await exportLecture(lecture.id);
  };

  const activeSlide = lecture ? lecture.slides[activeSlideIdx] : null;

  return (
    <div className="app-shell">
      <div className="topbar">
        <input
          placeholder="Lecture topic, e.g. Attention Mechanisms in Transformers"
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleGenerate()}
        />
        <select
          value={audienceLevel}
          onChange={(e) => setAudienceLevel(e.target.value as AudienceLevel)}
        >
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>
        <button onClick={handleGenerate} disabled={loading}>
          {loading ? "Generating..." : "Generate Lecture"}
        </button>
        {lecture && <button onClick={handleExport}>Export PPTX</button>}
        {lecture && (
          <button onClick={() => setShowNotes((s) => !s)}>
            {showNotes ? "Hide Notes" : "Show Notes"}
          </button>
        )}
      </div>

      <div className="main-area">
        {lecture ? (
          <>
            <Sidebar
              slides={lecture.slides}
              activeIdx={activeSlideIdx}
              onSelect={setActiveSlideIdx}
            />
            <div className="slide-stage">
              <SlideDeck slide={activeSlide} />
            </div>
            {showNotes && <NotesPanel slide={activeSlide} />}
          </>
        ) : (
          <div className="empty-state">
            Enter a topic above and click "Generate Lecture" to begin.
          </div>
        )}
      </div>

      {lecture && (
        <div className="nav-controls">
          <button
            onClick={() => setActiveSlideIdx((i) => Math.max(0, i - 1))}
            disabled={activeSlideIdx === 0}
          >
            {"\u2190"} Previous
          </button>
          <span>
            Slide {activeSlideIdx + 1} of {lecture.slides.length}
          </span>
          <button
            onClick={() =>
              setActiveSlideIdx((i) => Math.min(lecture.slides.length - 1, i + 1))
            }
            disabled={activeSlideIdx === lecture.slides.length - 1}
          >
            Next {"\u2192"}
          </button>
        </div>
      )}
    </div>
  );
}
