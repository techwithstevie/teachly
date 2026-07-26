"""
SQLite database module for course storage.
"""
import sqlite3
import json
import os
from typing import Optional, Dict, Any
from contextlib import contextmanager

DB_PATH = "courses.db"


@contextmanager
def get_db_connection():
    """Context manager for database connections."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    """Initialize the database with courses table."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS courses (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                subtitle TEXT,
                audience_level TEXT NOT NULL,
                description TEXT NOT NULL,
                prerequisites TEXT,
                learning_outcomes TEXT,
                total_weeks INTEGER NOT NULL,
                size TEXT NOT NULL,
                course_data TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()


def save_course(course_id: str, course_data: Dict[str, Any]) -> bool:
    """
    Save a course to the database.
    
    Args:
        course_id: Unique identifier for the course
        course_data: Dictionary containing the full course data
        
    Returns:
        True if successful, False otherwise
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO courses 
                (id, title, subtitle, audience_level, description, prerequisites, 
                 learning_outcomes, total_weeks, size, course_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                course_id,
                course_data.get("title", ""),
                course_data.get("subtitle", ""),
                course_data.get("audience_level", ""),
                course_data.get("description", ""),
                json.dumps(course_data.get("prerequisites", [])),
                json.dumps(course_data.get("learning_outcomes", [])),
                course_data.get("total_weeks", 0),
                course_data.get("size", ""),
                json.dumps(course_data)
            ))
            conn.commit()
            return True
    except Exception as e:
        print(f"Error saving course: {e}")
        return False


def get_course(course_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve a course from the database by ID.
    
    Args:
        course_id: Unique identifier for the course
        
    Returns:
        Course data dictionary if found, None otherwise
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT course_data FROM courses WHERE id = ?", (course_id,))
            row = cursor.fetchone()
            if row:
                return json.loads(row["course_data"])
            return None
    except Exception as e:
        print(f"Error retrieving course: {e}")
        return None


def list_courses() -> list[Dict[str, Any]]:
    """
    List all courses with basic metadata.
    
    Returns:
        List of course metadata dictionaries
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, title, subtitle, audience_level, 
                       description, total_weeks, size, created_at
                FROM courses
                ORDER BY created_at DESC
            """)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    except Exception as e:
        print(f"Error listing courses: {e}")
        return []


def delete_course(course_id: str) -> bool:
    """
    Delete a course from the database.
    
    Args:
        course_id: Unique identifier for the course
        
    Returns:
        True if successful, False otherwise
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM courses WHERE id = ?", (course_id,))
            conn.commit()
            return cursor.rowcount > 0
    except Exception as e:
        print(f"Error deleting course: {e}")
        return False


# Initialize database on module import
init_db()
