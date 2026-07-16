import type { ClassSession, Slide } from "../types/course";

interface NotesPanelProps {
  slide: Slide | null;
  classSession?: ClassSession | null;
  slideIndex?: number;
}

export default function NotesPanel({
  slide,
  classSession,
  slideIndex = 0,
}: NotesPanelProps) {
  if (!slide && !classSession) return null;

  const wordCount = (text?: string) =>
    (text || "").trim().split(/\s+/).filter(Boolean).length;

  return (
    <aside className="transcript-panel">
      <div className="transcript-header">
        <h3>Teaching transcript</h3>
        <p>
          Full spoken script for this section. Read aloud as the lecture; slides
          are visual support only.
        </p>
      </div>

      <div className="transcript-scroll">
        {classSession?.class_transcript_intro && slideIndex === 0 && (
          <section className="transcript-section">
            <h4>Class opening</h4>
            <p className="transcript-meta">
              {wordCount(classSession.class_transcript_intro)} words
            </p>
            <div className="transcript-body">
              {classSession.class_transcript_intro}
            </div>
          </section>
        )}

        {slide && (
          <section className="transcript-section">
            <h4>Section · {slide.title}</h4>
            <p className="transcript-meta">
              {wordCount(slide.speaker_notes)} words · slide {slideIndex + 1}
              {classSession ? ` of ${classSession.slides.length}` : ""}
            </p>
            <div className="transcript-body">
              {slide.speaker_notes ||
                "No transcript generated for this slide. Re-generate the class."}
            </div>
          </section>
        )}

        {classSession?.class_transcript_close &&
          classSession.slides &&
          slideIndex === classSession.slides.length - 1 && (
            <section className="transcript-section">
              <h4>Class closing</h4>
              <p className="transcript-meta">
                {wordCount(classSession.class_transcript_close)} words
              </p>
              <div className="transcript-body">
                {classSession.class_transcript_close}
              </div>
            </section>
          )}

        {classSession && (
          <>
            <section className="transcript-section">
              <h4>Learning objectives</h4>
              <ul>
                {classSession.learning_objectives.map((o, i) => (
                  <li key={i}>{o}</li>
                ))}
              </ul>
            </section>

            {classSession.quiz?.length > 0 && (
              <section className="transcript-section">
                <h4>Quiz · with answers</h4>
                {classSession.quiz.map((q, i) => (
                  <div key={i} className="quiz-block">
                    <strong>
                      {i + 1}. {q.question}
                    </strong>
                    <ul>
                      {q.options.map((opt, j) => (
                        <li
                          key={j}
                          className={
                            j === q.correct_index ? "quiz-correct" : undefined
                          }
                        >
                          {j === q.correct_index ? "✓ " : ""}
                          {opt}
                        </li>
                      ))}
                    </ul>
                    {q.explanation && (
                      <p className="why-text">Why: {q.explanation}</p>
                    )}
                  </div>
                ))}
              </section>
            )}

            {classSession.homework?.length > 0 && (
              <section className="transcript-section">
                <h4>Homework</h4>
                {classSession.homework.map((h, i) => (
                  <div key={i} className="quiz-block">
                    <strong>
                      {h.title} · {h.estimated_minutes} min
                    </strong>
                    <p className="why-text" style={{ fontStyle: "normal" }}>
                      {h.description}
                    </p>
                  </div>
                ))}
              </section>
            )}
          </>
        )}
      </div>
    </aside>
  );
}