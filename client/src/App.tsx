import { useMemo, useState } from "react";
import { generateCourseStream } from "./api.ts";
import History from "./components/History.tsx";
import NotesPanel from "./components/NotesPanel.tsx";
import Sidebar from "./components/Sidebar.tsx";
import CodeSandbox from "./components/CodeSandbox.tsx";
import type { AudienceLevel, Course, CourseSize, Lesson } from "./types/course";

export default function App() {
  const [topic, setTopic] = useState("");
  const [audienceLevel, setAudienceLevel] =
    useState<AudienceLevel>("intermediate");
  const [size, setSize] = useState<CourseSize>("medium");
  const [course, setCourse] = useState<Course | null>(null);
  const [lessonIdx, setLessonIdx] = useState(0);
  const [loading, setLoading] = useState(false);
  const [showNotes, setShowNotes] = useState(true);
  const [showSidebar, setShowSidebar] = useState(true);
  const [status, setStatus] = useState("");
  const [view, setView] = useState<"home" | "history">("home");

  const activeLesson: Lesson | null = useMemo(() => {
    if (!course) return null;
    return course.lessons[lessonIdx] ?? null;
  }, [course, lessonIdx]);

  const handleGenerate = async () => {
    if (!topic.trim()) return;
    setLoading(true);
    setStatus("Connecting to course generator…");
    try {
      const data = await generateCourseStream(
        {
          topic,
          audience_level: audienceLevel,
          size,
          weeks: 12,
        },
        (message) => setStatus(message)
      );
      setCourse(data);
      setLessonIdx(0);
      setStatus("Course ready.");
      setView("home");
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
          value={size}
          onChange={(e) => setSize(e.target.value as CourseSize)}
          disabled={loading}
          title="Course size"
        >
          <option value="small">Small (3 lessons)</option>
          <option value="medium">Medium (6 lessons)</option>
          <option value="large">Large (10 lessons)</option>
        </select>

        <div className="topbar-actions">
          <button
            className="btn btn-ghost"
            onClick={() => setView(view === "history" ? "home" : "history")}
          >
            {view === "history" ? "New course" : "History"}
          </button>
          <button
            className="btn btn-primary"
            onClick={handleGenerate}
            disabled={loading || !topic.trim()}
          >
            {loading ? "Generating…" : "Generate course"}
          </button>
          {course && (
            <>
              <button
                className="btn btn-ghost"
                onClick={() => setShowSidebar((s) => !s)}
              >
                {showSidebar ? "Hide sidebar" : "Show sidebar"}
              </button>
              <button
                className="btn btn-ghost"
                onClick={() => setShowNotes((s) => !s)}
              >
                {showNotes ? "Hide transcript" : "Show transcript"}
              </button>
            </>
          )}
        </div>
      </header>

      {(status || loading) && (
        <div className="status-bar">
          {loading && <span className="pulse" />}
          <span>{status || "Working…"}</span>
        </div>
      )}

      {view === "history" ? (
        <History
          onLoadCourse={(loadedCourse) => {
            setCourse(loadedCourse);
            setLessonIdx(0);
            setView("home");
          }}
          onBack={() => setView("home")}
        />
      ) : (
        <div className={`main-area ${showNotes && course ? "" : "no-transcript"} ${showSidebar && course ? "" : "no-sidebar"}`}>
          {course ? (
            <>
              {showSidebar && (
                <Sidebar
                  course={course}
                  lessonIdx={lessonIdx}
                  onSelectLesson={(l) => setLessonIdx(l)}
                />
              )}

              <div className="lesson-stage">
                <>
                  <nav className="breadcrumb" aria-label="Location">
                    <span>{course.title}</span>
                    <span className="breadcrumb-sep">/</span>
                    <strong>
                      Lesson {activeLesson?.lesson_number}: {activeLesson?.title}
                    </strong>
                  </nav>
                  <div className="lesson-content">
                    <h2>{activeLesson?.title}</h2>
                    <p>{activeLesson?.summary}</p>
                  </div>
                  <CodeSandbox codeExample={activeLesson?.code_example} />
                </>
              </div>

              {showNotes && activeLesson && (
                <NotesPanel lesson={activeLesson} />
              )}
            </>
          ) : (
            <div className="empty-state">
              <div className="empty-hero">T</div>
              <h1>Design a full university course</h1>
              <p>
                Multi-module curricula with live code demos and full teaching
                transcripts.
              </p>
              <div className="empty-hints">
                <span>Code demonstrations</span>
                <span>Transcript-ready lectures</span>
                <span>Lesson sandbox</span>
              </div>
            </div>
          )}
        </div>
      )}

      {course && activeLesson && view === "home" && (
        <footer className="nav-controls">
          <button
            className="btn btn-secondary"
            disabled={lessonIdx === 0}
            onClick={() => setLessonIdx((i) => Math.max(0, i - 1))}
          >
            ← Previous lesson
          </button>
          <span>
            Lesson {activeLesson.lesson_number} of {course.lessons.length}
          </span>
          <button
            className="btn btn-secondary"
            disabled={lessonIdx >= course.lessons.length - 1}
            onClick={() =>
              setLessonIdx((i) => Math.min(course.lessons.length - 1, i + 1))
            }
          >
            Next lesson →
          </button>
        </footer>
      )}
    </div>
  );
}