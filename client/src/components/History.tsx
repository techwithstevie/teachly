import { useEffect, useState } from "react";
import type { CourseMetadata } from "../api";
import { getCourseById, listCourses, deleteCourse } from "../api";
import { FaTrash } from "react-icons/fa";

interface HistoryProps {
  onLoadCourse: (course: any) => void;
  onBack: () => void;
}

export default function History({ onLoadCourse, onBack }: HistoryProps) {
  const [courses, setCourses] = useState<CourseMetadata[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    loadCourses();
  }, []);

  const loadCourses = async () => {
    try {
      setLoading(true);
      setError("");
      const data = await listCourses();
      setCourses(data);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleLoadCourse = async (courseId: string) => {
    try {
      const course = await getCourseById(courseId);
      onLoadCourse(course);
    } catch (err) {
      alert("Failed to load course: " + (err as Error).message);
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  const levelLabel = (level: string) =>
    level.charAt(0).toUpperCase() + level.slice(1);

  return (
    <div className="history-page">
      <div className="history-header">
        <button className="btn btn-ghost" onClick={onBack}>
          ← Back
        </button>
        <h1>Course History</h1>
        <button className="btn btn-secondary" onClick={loadCourses}>
          Refresh
        </button>
      </div>

      {loading && (
        <div className="history-loading">
          <span className="pulse" />
          <span>Loading courses...</span>
        </div>
      )}

      {error && (
        <div className="history-error">
          <span>Error: {error}</span>
        </div>
      )}

      {!loading && !error && courses.length === 0 && (
        <div className="history-empty">
          <div className="empty-hero">📚</div>
          <h2>No courses yet</h2>
          <p>Generate your first course to see it here.</p>
        </div>
      )}

      {!loading && !error && courses.length > 0 && (
        <div className="history-list">
          {courses.map((course) => (
            <div
              key={course.id}
              className="history-card"
              onClick={() => handleLoadCourse(course.id)}
            >
              <div className="history-card-main">
                <h3 className="history-card-title">{course.title}</h3>
                {course.subtitle && (
                  <p className="history-card-subtitle">{course.subtitle}</p>
                )}
                <p className="history-card-description">
                  {course.description}
                </p>
                <div className="history-card-meta">
                  <span className="badge badge-gold">
                    {course.total_weeks} weeks
                  </span>
                  <span className="badge badge-blue">
                    {levelLabel(course.audience_level)}
                  </span>
                  <span className="badge">{course.size}</span>
                  <span className="history-date">
                    {formatDate(course.created_at)}
                  </span>
                </div>
              </div>
              <div className="history-card-actions">
                <button className="btn btn-primary btn-sm">
                  Load
                </button>
                {/* DELETE BUTTON */}
                <button className="btn btn-error btn-sm delete-btn"
                  onClick={async (e) => {
                    e.stopPropagation(); // prevent the card click from loading
                    if (!window.confirm(`Delete "${course.title}"? This cannot be undone.`))
                      return;
                    try {
                      await deleteCourse(course.id);
                      // Refresh the list after a successful delete
                      loadCourses();
                    } catch (err) {
                      alert("Failed to delete course: " + (err as Error).message);
                    }
                  }}
                  aria-label={`Delete ${course.title}`}
                >
                  <FaTrash className="icon" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
