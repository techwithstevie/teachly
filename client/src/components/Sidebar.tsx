import type { Course } from "../types/course";

interface SidebarProps {
  course: Course;
  lessonIdx: number;
  onSelectLesson: (l: number) => void;
}

export default function Sidebar({
  course,
  lessonIdx,
  onSelectLesson,
}: SidebarProps) {
  const levelLabel =
    course.audience_level.charAt(0).toUpperCase() +
    course.audience_level.slice(1);

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <h2 className="sidebar-course-title">{course.title}</h2>
        <div className="sidebar-meta">
          <span className="badge badge-gold">{course.total_weeks} weeks</span>
          <span className="badge badge-blue">{levelLabel}</span>
          <span className="badge">{course.size}</span>
        </div>
      </div>

      <div className="sidebar-scroll">
        {course.lessons.map((lesson, li) => (
          <div key={li} className="nav-module">
            <button
              type="button"
              className={`nav-module-btn ${li === lessonIdx ? "active" : ""}`}
              onClick={() => onSelectLesson(li)}
            >
              <span className="nav-index">L{lesson.lesson_number}</span>
              <span className="nav-label">{lesson.title}</span>
            </button>
          </div>
        ))}

      </div>
    </aside>
  );
}