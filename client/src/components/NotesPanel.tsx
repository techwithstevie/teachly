import type { Lesson } from "../types/course";

interface NotesPanelProps {
  lesson?: Lesson | null;
}

function wordCount(text?: string) {
  return (text || "").trim().split(/\s+/).filter(Boolean).length;
}

export default function NotesPanel({ lesson }: NotesPanelProps) {
  if (!lesson) return null;

  return (
    <aside className="transcript-panel">
      <div className="transcript-header">
        <h3>Teaching transcript</h3>
        <p>
          Full spoken script plus code demos and teaching guidance.
        </p>
      </div>
      <div className="transcript-scroll">
        {lesson.lesson_transcript_intro && (
          <section className="transcript-section">
            <h4>Lesson opening</h4>
            <p className="transcript-meta">
              {wordCount(lesson.lesson_transcript_intro)} words
            </p>
            <div className="transcript-body">
              {lesson.lesson_transcript_intro}
            </div>
          </section>
        )}

        {lesson.lesson_transcript_close && (
          <section className="transcript-section">
            <h4>Lesson closing</h4>
            <p className="transcript-meta">
              {wordCount(lesson.lesson_transcript_close)} words
            </p>
            <div className="transcript-body">
              {lesson.lesson_transcript_close}
            </div>
          </section>
        )}

        <section className="transcript-section">
          <h4>Learning objectives</h4>
          <ul>
            {lesson.learning_objectives.map((o: string, i: number) => (
              <li key={i}>{o}</li>
            ))}
          </ul>
        </section>

        {lesson.readings.length > 0 && (
          <section className="transcript-section">
            <h4>Readings</h4>
            <ul>
              {lesson.readings.map((reading, index) => (
                <li key={index}>{reading}</li>
              ))}
            </ul>
          </section>
        )}

        <section className="transcript-section">
          <h4>Key takeaways</h4>
          <ul>
            {lesson.key_takeaways.map((takeaway, index) => (
              <li key={index}>{takeaway}</li>
            ))}
          </ul>
        </section>
      </div>
    </aside>
  );
}