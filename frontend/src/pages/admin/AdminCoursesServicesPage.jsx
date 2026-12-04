import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import adminService from '../../services/admin';
import request from '../../services/api';
import CourseSummaryModal from '../../components/CourseSummaryModal';
import './AdminCoursesServicesPage.css';

export function AdminCoursesServicesPage({ coursesOnly = false }) {
  const { user } = useAuth();
  const isCoursesOnly = coursesOnly || user?.role === 'lecturer';
  const isAdmin = user?.role === 'admin' && !coursesOnly;
  const [items, setItems] = useState([]);
  const [semesterInfo, setSemesterInfo] = useState(null);
  const [rollingOver, setRollingOver] = useState(false);
  const [rolloverMsg, setRolloverMsg] = useState('');
  const [loading, setLoading] = useState(true);
  const [selectedCourseForSummary, setSelectedCourseForSummary] = useState(null);

  async function loadData() {
    try {
      setLoading(true);
      const [data, sem] = await Promise.all([
        adminService.getCoursesAndServices(),
        isAdmin ? request('/courses/semester/current').catch(() => null) : Promise.resolve(null),
      ]);
      setItems(
        isCoursesOnly
          ? data.filter(item => item.feedbackType?.toLowerCase().includes('course'))
          : data
      );
      if (sem) setSemesterInfo(sem);
    } catch (err) {
      console.error('Failed to load courses & services:', err);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, [isCoursesOnly, isAdmin]);

  const handleSemesterRollover = async () => {
    if (!window.confirm(
      'Start a new semester? This will delete all current courses and student enrollments while preserving all campus service, library, cafeteria, and survey feedbacks.'
    )) {
      return;
    }
    try {
      setRollingOver(true);
      const res = await request('/courses/semester/rollover', { method: 'POST' });
      setRolloverMsg(
        `Semester rollover complete: removed ${res.deleted_courses} course(s) and ${res.deleted_enrollments} enrollment(s). Preserved ${res.preserved_public_feedbacks} public/campus feedback(s).`
      );
      await loadData();
    } catch (err) {
      setRolloverMsg('Failed to run semester rollover.');
    } finally {
      setRollingOver(false);
    }
  };

  const handleOpenSummary = (item) => {
    let numericCourseId = 1;
    if (item.course_id) {
      numericCourseId = Number(item.course_id);
    } else if (typeof item.id === 'string' && item.id.startsWith('course-')) {
      numericCourseId = parseInt(item.id.replace('course-', ''), 10) || 1;
    } else if (typeof item.id === 'number') {
      numericCourseId = item.id;
    }

    setSelectedCourseForSummary({
      course_id: numericCourseId,
      title: item.name,
      department_name: item.department || 'Academic Department',
      lecturer_name: item.lecturer || 'Faculty Lecturer',
    });
  };

  return (
    <div className="admin-cs-container">
      <div className="admin-cs-wrapper">
        <div className="cs-subtitle">
          {isCoursesOnly
            ? 'COURSES & AI FEEDBACK SUMMARIES'
            : 'COURSES, CAMPUS SERVICES & AI FEEDBACK SUMMARIES'}
        </div>

        {isAdmin && semesterInfo && (
          <div className="semester-rollover-bar">
            <div className="semester-info-block">
              <span className="semester-label">CURRENT ACADEMIC PERIOD:</span>
              <strong>{semesterInfo.semester_name}</strong>
              <span className="semester-counts">
                • {semesterInfo.total_courses} courses • {semesterInfo.total_enrollments} enrollments
              </span>
            </div>
            <button
              type="button"
              className="semester-rollover-btn"
              onClick={handleSemesterRollover}
              disabled={rollingOver}
              title="Clear all courses & enrollments for the new semester while preserving campus & public feedbacks"
            >
              {rollingOver ? 'ROLLING OVER...' : '↻ NEW SEMESTER ROLLOVER'}
            </button>
          </div>
        )}

        {rolloverMsg && <div className="semester-rollover-notice">{rolloverMsg}</div>}

        {loading ? (
          <div className="cs-loading">Loading...</div>
        ) : (
          <div className="cs-table-wrapper">
            <table className="cs-data-table">
              <thead>
                <tr>
                  <th className="th-cs-name">{isCoursesOnly ? 'COURSE' : 'COURSE / SERVICE'}</th>
                  <th className="th-cs-type">FEEDBACK TYPE</th>
                  <th className="th-cs-status">STATUS</th>
                  <th className="th-cs-actions">AI ACTIONS</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item, idx) => {
                  const isCourse = item.feedbackType?.toLowerCase().includes('course');
                  return (
                    <tr key={item.id || idx}>
                      <td className="td-cs-name">{item.name}</td>
                      <td className="td-cs-type">{item.feedbackType}</td>
                      <td className="td-cs-status">{item.status}</td>
                      <td className="td-cs-actions">
                        {isCourse ? (
                          <button
                            type="button"
                            className="cs-ai-summary-btn"
                            onClick={() => handleOpenSummary(item)}
                            title="Generate AI-powered summary of student feedback for this course"
                          >
                            ✨ AI Summary
                          </button>
                        ) : (
                          <span className="cs-na-text">—</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {selectedCourseForSummary && (
        <CourseSummaryModal
          course={selectedCourseForSummary}
          onClose={() => setSelectedCourseForSummary(null)}
        />
      )}
    </div>
  );
}

export default AdminCoursesServicesPage;
