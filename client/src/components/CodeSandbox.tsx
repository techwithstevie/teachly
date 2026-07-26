import type { CodeExample } from "../types/course";

interface CodeSandboxProps {
  codeExample?: CodeExample | null;
}

export default function CodeSandbox({ codeExample }: CodeSandboxProps) {
  if (!codeExample) {
    return (
      <section className="code-sandbox empty-sandbox">
        <div className="code-sandbox-header">
          <h3>Lesson code sandbox</h3>
        </div>
        <div className="code-sandbox-body">
          <p>No code demo is available for this lesson yet.</p>
          <p>Generate a course with code-driven lesson content to see the sandbox.</p>
        </div>
      </section>
    );
  }

  return (
    <section className="code-sandbox">
      <div className="code-sandbox-header">
        <h3>Lesson code sandbox</h3>
        <span className="badge badge-blue">Python demo</span>
      </div>
      <div className="code-sandbox-body">
        <pre className="code-block">
          <code>{codeExample.code}</code>
        </pre>
        {codeExample.explanation && (
          <div className="code-sandbox-explanation">
            <h4>Explanation</h4>
            <p>{codeExample.explanation}</p>
          </div>
        )}
        {codeExample.expected_output?.trim() && (
          <div className="code-sandbox-output">
            <h4>Expected output</h4>
            <pre className="output-block">
              <code>{codeExample.expected_output}</code>
            </pre>
          </div>
        )}
      </div>
    </section>
  );
}
