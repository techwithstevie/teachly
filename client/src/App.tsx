import { useMemo, useState } from "react";
import SlideDeck from "./components/SlideDeck.tsx";
import Sidebar from "./components/Sidebar.tsx";
import NotesPanel from "./components/NotesPanel.tsx";
import { generateCourseStream, exportCourse } from "./api.ts";
import type { Course, AudienceLevel, ClassSession, Slide } from "./types/course";

export default function App() {
  const [topic, setTopic] = useState("");
  const [audienceLevel, setAudienceLevel] =
    useState<AudienceLevel>("intermediate");
  const [numModules, setNumModules] = useState(2);
  const [classesPerModule, setClassesPerModule] = useState(2);
  const [course, setCourse] = useState<Course | null>(null);
  const [moduleIdx, setModuleIdx] = useState(0);
  const [classIdx, setClassIdx] = useState(0);
  const [slideIdx, setSlideIdx] = useState(0);
  const [showCapstone, setShowCapstone] = useState(false);
  const [loading, setLoading] = useState(false);
  const [showNotes, setShowNotes] = useState(true);
  const [status, setStatus] = useState("");

  const activeClass: ClassSession | null = useMemo(() => {
    if (!course || showCapstone) return null;
    return course.modules[moduleIdx]?.classes[classIdx] ?? null;
  }, [course, moduleIdx, classIdx, showCapstone]);

  const activeSlide: Slide | null = activeClass?.slides[slideIdx] ?? null;

  const handleGenerate = async () => {
    if (!topic.trim()) return;
    setLoading(true);
    setStatus("Connecting to course generator…");
    try {
      const data = await generateCourseStream(
        {
          topic,
          audience_level: audienceLevel,
          num_modules: numModules,
          classes_per_module: classesPerModule,
          weeks: Math.max(numModules * classesPerModule, 8),
          target_slides_per_class: 12,
        },
        (message) => setStatus(message)
      );
      setCourse(data);
      setModuleIdx(0);
      setClassIdx(0);
      setSlideIdx(0);
      setShowCapstone(false);
      setStatus("Course ready.");
    } catch (err) {
      alert("Failed to generate course: " + (err as Error).message);
      setStatus("");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">T</div>
          <div className="brand-text">
            <span className="brand-name">Teachly</span>
            <span className="brand-tag">Course Studio</span>
          </div>
        </div>

        <div className="topbar-divider" />

        <div className="topbar-field">
          <span className="topbar-field-icon">⌕</span>
          <input
            placeholder="Course topic — e.g. Applied Machine Learning Systems"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !loading && handleGenerate()}
            disabled={loading}
          />
        </div>

        <select
          value={audienceLevel}
          onChange={(e) => setAudienceLevel(e.target.value as AudienceLevel)}
          disabled={loading}
          aria-label="Audience level"
        >
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>

        <select
          value={numModules}
          onChange={(e) => setNumModules(Number(e.target.value))}
          disabled={loading}
          title="Modules"
        >
          {[2, 3, 4, 5, 6].map((n) => (
            <option key={n} value={n}>
              {n} modules
            </option>
          ))}
        </select>

        <select
          value={classesPerModule}
          onChange={(e) => setClassesPerModule(Number(e.target.value))}
          disabled={loading}
          title="Classes per module"
        >
          {[2, 3, 4].map((n) => (
            <option key={n} value={n}>
              {n} classes/mod
            </option>
          ))}
        </select>

        <div className="topbar-actions">
          <button
            className="btn btn-primary"
            onClick={handleGenerate}
            disabled={loading || !topic.trim()}
          >
            {loading ? "Generating…" : "Generate course"}
          </button>
          {course && (
            <button
              className="btn btn-gold"
              onClick={() => exportCourse(course.id)}
            >
              Export PPTX
            </button>
          )}
          {course && (
            <button
              className="btn btn-ghost"
              onClick={() => setShowNotes((s) => !s)}
            >
              {showNotes ? "Hide transcript" : "Show transcript"}
            </button>
          )}
        </div>
      </header>

      {(status || loading) && (
        <div className="status-bar">
          {loading && <span className="pulse" />}
          <span>{status || "Working…"}</span>
        </div>
      )}

      <div className={`main-area ${showNotes && course ? "" : "no-transcript"}`}>
        {course ? (
          <>
            <Sidebar
              course={course}
              moduleIdx={moduleIdx}
              classIdx={classIdx}
              slideIdx={slideIdx}
              showCapstone={showCapstone}
              onSelectModule={(m) => {
                setShowCapstone(false);
                setModuleIdx(m);
                setClassIdx(0);
                setSlideIdx(0);
              }}
              onSelectClass={(c) => {
                setShowCapstone(false);
                setClassIdx(c);
                setSlideIdx(0);
              }}
              onSelectSlide={(s) => {
                setShowCapstone(false);
                setSlideIdx(s);
              }}
              onSelectCapstone={() => setShowCapstone(true)}
            />

            <div className="slide-stage">
              {showCapstone ? (
                <>
                  <nav className="breadcrumb">
                    <span>{course.title}</span>
                    <span className="breadcrumb-sep">/</span>
                    <strong>Capstone · {course.capstone_project.title}</strong>
                  </nav>
                  <article className="slide-frame" style={{ minHeight: 480 }}>
                    <div className="slide-frame-inner">
                      <div className="slide-kicker">Capstone project</div>
                      <h1 className="slide-title">
                        {course.capstone_project.title}
                      </h1>
                      <hr className="slide-rule" />
                      <p style={{ color: "var(--paper-muted)", lineHeight: 1.65 }}>
                        {course.capstone_project.overview}
                      </p>
                      <h3
                        style={{
                          fontFamily: "var(--font-serif)",
                          marginTop: 20,
                        }}
                      >
                        Requirements
                      </h3>
                      <ul className="slide-bullets">
                        {course.capstone_project.requirements?.map((r, i) => (
                          <li key={i}>{r}</li>
                        ))}
                      </ul>
                      <footer className="slide-footer">
                        <span className="slide-footer-brand">{course.title}</span>
                        <span>See transcript panel for full exemplar</span>
                      </footer>
                    </div>
                  </article>
                </>
              ) : (
                <>
                  <nav className="breadcrumb" aria-label="Location">
                    <span>{course.title}</span>
                    <span className="breadcrumb-sep">/</span>
                    <span>
                      Module {moduleIdx + 1}:{" "}
                      {course.modules[moduleIdx]?.title}
                    </span>
                    <span className="breadcrumb-sep">/</span>
                    <strong>
                      Class {activeClass?.class_number}: {activeClass?.title}
                    </strong>
                  </nav>
                  <SlideDeck
                    slide={activeSlide}
                    courseTitle={course.title}
                    slideNumber={slideIdx + 1}
                    slideCount={activeClass?.slides.length ?? 0}
                  />
                </>
              )}
            </div>

            {showNotes && (
              <NotesPanel
                slide={showCapstone ? null : activeSlide}
                classSession={showCapstone ? null : activeClass}
                slideIndex={slideIdx}
                capstone={course.capstone_project}
                showCapstone={showCapstone}
              />
            )}
          </>
        ) : (
          <div className="empty-state">
            <div className="empty-hero">T</div>
            <h1>Design a full university course</h1>
            <p>
              Multi-module curricula with live code demos, full teaching
              transcripts, homework solutions, and a capstone exemplar.
            </p>
            <div className="empty-hints">
              <span>Code demonstrations</span>
              <span>Worked homework solutions</span>
              <span>Capstone build process</span>
              <span>PowerPoint export</span>
            </div>
          </div>
        )}
      </div>

      {course && activeClass && !showCapstone && (
        <footer className="nav-controls">
          <button
            className="btn btn-secondary"
            disabled={slideIdx === 0}
            onClick={() => setSlideIdx((i) => Math.max(0, i - 1))}
          >
            ← Previous
          </button>
          <span>
            Slide {slideIdx + 1} of {activeClass.slides.length}
          </span>
          <button
            className="btn btn-secondary"
            disabled={slideIdx >= activeClass.slides.length - 1}
            onClick={() =>
              setSlideIdx((i) =>
                Math.min(activeClass.slides.length - 1, i + 1)
              )
            }
          >
            Next →
          </button>
        </footer>
      )}
    </div>
  );
}