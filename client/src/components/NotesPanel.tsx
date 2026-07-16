import type { ClassSession, Slide, HomeworkItem, CapstoneProject } from "../types/course";

interface NotesPanelProps {
  slide: Slide | null;
  classSession?: ClassSession | null;
  slideIndex?: number;
  capstone?: CapstoneProject | null;
  showCapstone?: boolean;
}

function wordCount(text?: string) {
  return (text || "").trim().split(/\s+/).filter(Boolean).length;
}

function CodeBlock({ code, label }: { code: string; label?: string }) {
  if (!code?.trim()) return null;
  return (
    <div style={{ marginTop: 10 }}>
      {label && (
        <div
          style={{
            fontSize: 11,
            fontWeight: 700,
            letterSpacing: "0.06em",
            textTransform: "uppercase",
            color: "var(--text-muted)",
            marginBottom: 6,
          }}
        >
          {label}
        </div>
      )}
      <pre className="slide-code" style={{ maxHeight: 280 }}>
        <code>{code}</code>
      </pre>
    </div>
  );
}

function HomeworkCard({ hw, index }: { hw: HomeworkItem; index: number }) {
  return (
    <div className="quiz-block" style={{ marginBottom: 16 }}>
      <strong>
        Homework {index + 1}: {hw.title}
      </strong>
      <p className="why-text" style={{ fontStyle: "normal", color: "var(--text-secondary)" }}>
        {hw.estimated_minutes} min · {hw.description}
      </p>

      {hw.learning_goals && hw.learning_goals.length > 0 && (
        <>
          <p className="transcript-meta">Learning goals</p>
          <ul>
            {hw.learning_goals.map((g, i) => (
              <li key={i}>{g}</li>
            ))}
          </ul>
        </>
      )}

      <p className="transcript-meta" style={{ marginTop: 12 }}>
        How to build it
      </p>
      <div className="transcript-body" style={{ fontSize: 13 }}>
        {hw.build_process}
      </div>

      {hw.starter_code?.trim() && (
        <CodeBlock code={hw.starter_code} label="Starter code" />
      )}

      <p className="transcript-meta" style={{ marginTop: 12 }}>
        Instructor solution (worked example)
      </p>
      <CodeBlock code={hw.solution_code} label="Reference solution" />

      <p className="transcript-meta" style={{ marginTop: 12 }}>
        Solution walkthrough
      </p>
      <div className="transcript-body" style={{ fontSize: 13 }}>
        {hw.solution_walkthrough}
      </div>

      {hw.sample_output?.trim() && (
        <>
          <p className="transcript-meta" style={{ marginTop: 12 }}>
            Sample output
          </p>
          <pre className="slide-code" style={{ maxHeight: 160 }}>
            <code>{hw.sample_output}</code>
          </pre>
        </>
      )}
    </div>
  );
}

function CapstoneCard({ capstone }: { capstone: CapstoneProject }) {
  return (
    <section className="transcript-section">
      <h4>Capstone · {capstone.title}</h4>
      <div className="transcript-body" style={{ marginBottom: 12 }}>
        {capstone.overview}
      </div>

      <p className="transcript-meta">Objectives</p>
      <ul>
        {capstone.objectives?.map((o, i) => (
          <li key={i}>{o}</li>
        ))}
      </ul>

      <p className="transcript-meta">Requirements</p>
      <ul>
        {capstone.requirements?.map((r, i) => (
          <li key={i}>{r}</li>
        ))}
      </ul>

      {capstone.rubrics && capstone.rubrics.length > 0 && (
        <>
          <p className="transcript-meta">Rubric</p>
          <ul>
            {capstone.rubrics.map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        </>
      )}

      <p className="transcript-meta" style={{ marginTop: 12 }}>
        Build process
      </p>
      <div className="transcript-body">{capstone.build_process}</div>

      <p className="transcript-meta" style={{ marginTop: 12 }}>
        Solution architecture
      </p>
      <div className="transcript-body">{capstone.solution_architecture}</div>

      <CodeBlock
        code={capstone.solution_code}
        label="Instructor exemplar solution"
      />

      <p className="transcript-meta" style={{ marginTop: 12 }}>
        Walkthrough of the exemplar
      </p>
      <div className="transcript-body">{capstone.solution_walkthrough}</div>

      {capstone.sample_output?.trim() && (
        <>
          <p className="transcript-meta" style={{ marginTop: 12 }}>
            Sample output
          </p>
          <pre className="slide-code">
            <code>{capstone.sample_output}</code>
          </pre>
        </>
      )}
    </section>
  );
}

export default function NotesPanel({
  slide,
  classSession,
  slideIndex = 0,
  capstone = null,
  showCapstone = false,
}: NotesPanelProps) {
  if (showCapstone && capstone) {
    return (
      <aside className="transcript-panel">
        <div className="transcript-header">
          <h3>Capstone studio</h3>
          <p>
            Full project brief, build process, and instructor worked example so
            students know what to build and how.
          </p>
        </div>
        <div className="transcript-scroll">
          <CapstoneCard capstone={capstone} />
        </div>
      </aside>
    );
  }

  if (!slide && !classSession) return null;

  return (
    <aside className="transcript-panel">
      <div className="transcript-header">
        <h3>Teaching transcript</h3>
        <p>
          Full spoken script plus code demos. Homework includes instructor
          solutions and build steps.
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

            {slide.code_example && (
              <>
                <p className="transcript-meta" style={{ marginTop: 14 }}>
                  Live code demonstration
                </p>
                <CodeBlock code={slide.code_example.code} label="Demo code" />
                {slide.code_example.explanation && (
                  <p className="why-text" style={{ fontStyle: "normal" }}>
                    {slide.code_example.explanation}
                  </p>
                )}
                {slide.code_example.expected_output?.trim() && (
                  <>
                    <p className="transcript-meta">Expected output</p>
                    <pre className="slide-code" style={{ maxHeight: 140 }}>
                      <code>{slide.code_example.expected_output}</code>
                    </pre>
                  </>
                )}
              </>
            )}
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
                <h4>Homework · requirements + instructor solutions</h4>
                {classSession.homework.map((h, i) => (
                  <HomeworkCard key={i} hw={h} index={i} />
                ))}
              </section>
            )}
          </>
        )}
      </div>
    </aside>
  );
}