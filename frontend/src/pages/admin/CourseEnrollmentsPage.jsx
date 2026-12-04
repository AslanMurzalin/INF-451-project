import React, { useState, useEffect, useMemo } from 'react';
import { useAuth } from '../../context/AuthContext';
import coursesService from '../../services/courses';
import departmentsService from '../../services/departments';
import enrollmentsService from '../../services/enrollments';
import './CourseEnrollmentsPage.css';

export function CourseEnrollmentsPage() {
  const { user } = useAuth();
  const isLecturer = user?.role === 'lecturer';

  const [courses, setCourses] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [selectedCourseId, setSelectedCourseId] = useState('');

  // Enrolled students (Right panel)
  const [enrolledStudents, setEnrolledStudents] = useState([]);
  const [enrolledFilter, setEnrolledFilter] = useState('');

  // Search & bulk add (Left panel)
  const [searchQuery, setSearchQuery] = useState('');
  const [deptFilter, setDeptFilter] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [selectedStudentIds, setSelectedStudentIds] = useState(new Set());

  const [loadingCourses, setLoadingCourses] = useState(true);
  const [loadingPanel, setLoadingPanel] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  // Load courses & departments once
  useEffect(() => {
    async function init() {
      try {
        setLoadingCourses(true);
        const [coursesData, deptsData] = await Promise.all([
          coursesService.getCourses(1, 100),
          departmentsService.getDepartments().catch(() => []),
        ]);
        const allCourses = coursesData?.items || [];
        const visibleCourses = isLecturer && user?.userId
          ? allCourses.filter(c => Number(c.lecturer_id) === Number(user.userId))
          : allCourses;

        setCourses(visibleCourses);
        setDepartments(Array.isArray(deptsData) ? deptsData : (deptsData?.items || []));
        if (visibleCourses.length > 0) {
          setSelectedCourseId(String(visibleCourses[0].course_id));
        }
      } catch (err) {
        console.error('Failed to load courses:', err);
        setError('Failed to load courses.');
      } finally {
        setLoadingCourses(false);
      }
    }
    init();
  }, [isLecturer, user?.userId]);

  // Load enrolled + search students when course or search filters change
  const refreshCourseData = async (courseId = selectedCourseId, q = searchQuery, dept = deptFilter) => {
    if (!courseId) return;
    try {
      setLoadingPanel(true);
      setError('');
      const [enrolled, searched] = await Promise.all([
        enrollmentsService.getCourseStudents(courseId),
        enrollmentsService.searchStudentsForCourse(courseId, q, dept || null, 100),
      ]);
      setEnrolledStudents(enrolled || []);
      setSearchResults(searched || []);
    } catch (err) {
      console.error('Failed to load enrollment data:', err);
      setError(err?.data?.detail || 'Failed to load enrollment data.');
    } finally {
      setLoadingPanel(false);
    }
  };

  useEffect(() => {
    if (selectedCourseId) {
      setSelectedStudentIds(new Set());
      refreshCourseData(selectedCourseId, searchQuery, deptFilter);
    }
  }, [selectedCourseId, searchQuery, deptFilter]);

  const toggleStudentSelection = (studentId) => {
    setSelectedStudentIds(prev => {
      const next = new Set(prev);
      if (next.has(studentId)) {
        next.delete(studentId);
      } else {
        next.add(studentId);
      }
      return next;
    });
  };

  const selectableStudents = useMemo(
    () => searchResults.filter(s => !s.is_enrolled),
    [searchResults]
  );

  const handleSelectAllVisible = () => {
    setSelectedStudentIds(new Set(selectableStudents.map(s => s.user_id)));
  };

  const handleClearSelection = () => {
    setSelectedStudentIds(new Set());
  };

  const handleBulkEnroll = async (source = 'manual') => {
    if (!selectedCourseId || selectedStudentIds.size === 0) return;
    try {
      setSubmitting(true);
      setError('');
      const res = await enrollmentsService.bulkEnroll(
        selectedCourseId,
        Array.from(selectedStudentIds),
        source
      );
      setSelectedStudentIds(new Set());
      setNotice(`Added ${res.added_count} student(s) (${res.skipped_count} skipped).`);
      setTimeout(() => setNotice(''), 4000);
      await refreshCourseData(selectedCourseId, searchQuery, deptFilter);
    } catch (err) {
      setError(err?.data?.detail || 'Failed to enroll selected students.');
    } finally {
      setSubmitting(false);
    }
  };

  const handlePortalSyncTrigger = async () => {
    if (!selectedCourseId || selectableStudents.length === 0) {
      setNotice('All visible students are already enrolled.');
      setTimeout(() => setNotice(''), 3000);
      return;
    }
    try {
      setSubmitting(true);
      setError('');
      const ids = selectableStudents.map(s => s.user_id);
      const res = await enrollmentsService.bulkEnroll(selectedCourseId, ids, 'portal_sync');
      setSelectedStudentIds(new Set());
      setNotice(`Portal sync trigger: confirmed ${res.added_count} student(s) for this course.`);
      setTimeout(() => setNotice(''), 4000);
      await refreshCourseData(selectedCourseId, searchQuery, deptFilter);
    } catch (err) {
      setError(err?.data?.detail || 'Portal sync trigger failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleRemoveStudent = async (student) => {
    if (!window.confirm(`Remove ${student.full_name} from this course?`)) return;
    try {
      setError('');
      await enrollmentsService.removeStudent(selectedCourseId, student.user_id);
      setNotice(`Removed ${student.full_name} from course.`);
      setTimeout(() => setNotice(''), 3000);
      await refreshCourseData(selectedCourseId, searchQuery, deptFilter);
    } catch (err) {
      setError(err?.data?.detail || 'Failed to remove student.');
    }
  };

  const filteredEnrolled = useMemo(() => {
    if (!enrolledFilter.trim()) return enrolledStudents;
    const q = enrolledFilter.toLowerCase();
    return enrolledStudents.filter(
      s => s.full_name.toLowerCase().includes(q) || s.email.toLowerCase().includes(q)
    );
  }, [enrolledStudents, enrolledFilter]);

  return (
    <div className="enrollments-page-container">
      <div className="enrollments-topbar">
        <div className="enrollments-subtitle">
          COURSE &amp; STUDENT ENROLLMENT LINKER (M:N)
        </div>
        <button
          type="button"
          className="portal-sync-btn"
          onClick={handlePortalSyncTrigger}
          disabled={submitting || !selectedCourseId}
          title="Simulate automated university portal enrollment trigger for confirmed students"
        >
          ↻ SIMULATE PORTAL SYNC
        </button>
      </div>

      {/* Course Selector */}
      <div className="enrollments-course-bar">
        <label htmlFor="enroll-course-select">SELECT COURSE :</label>
        {loadingCourses ? (
          <span>Loading courses...</span>
        ) : courses.length === 0 ? (
          <span className="enrollments-empty-inline">No courses assigned to your account.</span>
        ) : (
          <select
            id="enroll-course-select"
            value={selectedCourseId}
            onChange={(e) => setSelectedCourseId(e.target.value)}
            className="enroll-course-select"
          >
            {courses.map(c => (
              <option key={c.course_id} value={c.course_id}>
                {c.title} {c.lecturer_name ? `— ${c.lecturer_name}` : ''}
              </option>
            ))}
          </select>
        )}
      </div>

      {notice && <div className="enroll-notice-banner">{notice}</div>}
      {error && <div className="enroll-error-banner">{error}</div>}

      {selectedCourseId && (
        <div className="enrollments-split-grid">
          {/* Left Panel: Search & Bulk Add */}
          <div className="enroll-panel">
            <div className="enroll-panel-header">
              <h3>ADD STUDENTS TO COURSE</h3>
              <span className="enroll-count-badge">{selectableStudents.length} available</span>
            </div>

            <div className="enroll-search-row">
              <input
                type="text"
                placeholder="Search student by name or email..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="enroll-search-input"
              />
              <select
                value={deptFilter}
                onChange={(e) => setDeptFilter(e.target.value)}
                className="enroll-dept-select"
              >
                <option value="">All Departments</option>
                {departments.map(d => (
                  <option key={d.department_id} value={d.department_id}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="enroll-bulk-actions">
              <div className="bulk-select-links">
                <button type="button" onClick={handleSelectAllVisible} disabled={selectableStudents.length === 0}>
                  Select all ({selectableStudents.length})
                </button>
                <button type="button" onClick={handleClearSelection} disabled={selectedStudentIds.size === 0}>
                  Clear
                </button>
              </div>
              <button
                type="button"
                className="bulk-enroll-submit-btn"
                disabled={selectedStudentIds.size === 0 || submitting}
                onClick={() => handleBulkEnroll('manual')}
              >
                {submitting ? 'ENROLLING...' : `+ ENROLL SELECTED (${selectedStudentIds.size})`}
              </button>
            </div>

            <div className="enroll-list-box">
              {loadingPanel ? (
                <div className="enroll-loading">Searching students...</div>
              ) : searchResults.length === 0 ? (
                <div className="enroll-empty">No students match your search.</div>
              ) : (
                searchResults.map(s => (
                  <label
                    key={s.user_id}
                    className={`enroll-student-row ${s.is_enrolled ? 'already-enrolled' : ''}`}
                  >
                    <input
                      type="checkbox"
                      checked={s.is_enrolled || selectedStudentIds.has(s.user_id)}
                      disabled={s.is_enrolled}
                      onChange={() => toggleStudentSelection(s.user_id)}
                    />
                    <div className="enroll-student-info">
                      <span className="enroll-student-name">{s.full_name}</span>
                      <span className="enroll-student-meta">
                        {s.email} {s.department_name ? `• ${s.department_name}` : ''}
                      </span>
                    </div>
                    {s.is_enrolled && <span className="enrolled-pill">ENROLLED</span>}
                  </label>
                ))
              )}
            </div>
          </div>

          {/* Right Panel: Currently Enrolled */}
          <div className="enroll-panel">
            <div className="enroll-panel-header">
              <h3>ENROLLED STUDENTS</h3>
              <span className="enroll-count-badge">{enrolledStudents.length} total</span>
            </div>

            <div className="enroll-search-row">
              <input
                type="text"
                placeholder="Filter enrolled students..."
                value={enrolledFilter}
                onChange={(e) => setEnrolledFilter(e.target.value)}
                className="enroll-search-input"
              />
            </div>

            <div className="enroll-list-box">
              {loadingPanel ? (
                <div className="enroll-loading">Loading roster...</div>
              ) : filteredEnrolled.length === 0 ? (
                <div className="enroll-empty">No students enrolled in this course yet.</div>
              ) : (
                filteredEnrolled.map(st => (
                  <div key={st.enrollment_id} className="enroll-student-row">
                    <div className="enroll-student-info">
                      <span className="enroll-student-name">{st.full_name}</span>
                      <span className="enroll-student-meta">
                        {st.email} {st.department_name ? `• ${st.department_name}` : ''}
                      </span>
                    </div>
                    <span className={`source-tag ${st.source === 'portal_sync' ? 'tag-portal' : 'tag-manual'}`}>
                      {st.source === 'portal_sync' ? 'PORTAL' : 'MANUAL'}
                    </span>
                    <button
                      type="button"
                      className="enroll-remove-btn"
                      onClick={() => handleRemoveStudent(st)}
                      title="Unenroll student"
                    >
                      REMOVE
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default CourseEnrollmentsPage;
