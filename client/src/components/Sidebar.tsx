import type { Course } from "../types/course";

interface SidebarProps {
  course: Course;
  moduleIdx: number;
  classIdx: number;
  slideIdx: number;
  showCapstone: boolean;
  onSelectModule: (m: number) => void;
  onSelectClass: (c: number) => void;
  onSelectSlide: (s: number) => void;
  onSelectCapstone: () => void;
}

export default function Sidebar({
  course,
  moduleIdx,
  classIdx,
  slideIdx,
  showCapstone,
  onSelectModule,
  onSelectClass,
  onSelectSlide,
  onSelectCapstone,
}: SidebarProps) {
  const activeClass = course.modules[moduleIdx]?.classes[classIdx];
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
          <span className="badge">{course.modules.length} modules</span>
        </div>
      </div>

      <div className="sidebar-scroll">
        {course.modules.map((mod, mi) => (
          <div key={mi} className="nav-module">
            <button
              type="button"
              className={`nav-module-btn ${!showCapstone && mi === moduleIdx ? "active" : ""
                }`}
              onClick={() => onSelectModule(mi)}
            >
              <span className="nav-index">M{mod.module_number}</span>
              <span className="nav-label">{mod.title}</span>
            </button>

            {!showCapstone &&
              mi === moduleIdx &&
              mod.classes.map((cls, ci) => (
                <div key={ci}>
                  <button
                    type="button"
                    className={`nav-class-btn ${ci === classIdx ? "active" : ""}`}
                    onClick={() => onSelectClass(ci)}
                  >
                    Class {cls.class_number}: {cls.title}
                  </button>

                  {ci === classIdx &&
                    activeClass?.slides.map((slide, si) => (
                      <button
                        key={si}
                        type="button"
                        className={`nav-slide-btn ${si === slideIdx ? "active" : ""
                          }`}
                        onClick={() => onSelectSlide(si)}
                      >
                        <span className="nav-slide-num">
                          {String(si + 1).padStart(2, "0")}
                        </span>
                        <span>
                          {slide.code_example ? "⌘ " : ""}
                          {slide.title}
                        </span>
                      </button>
                    ))}
                </div>
              ))}
          </div>
        ))}

        <div className="nav-module" style={{ marginTop: 12 }}>
          <button
            type="button"
            className={`nav-module-btn ${showCapstone ? "active" : ""}`}
            onClick={onSelectCapstone}
          >
            <span className="nav-index">★</span>
            <span className="nav-label">
              Capstone: {course.capstone_project?.title || "Final project"}
            </span>
          </button>
        </div>
      </div>
    </aside>
  );
}