import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import feedbackService from '../../services/feedback';
import coursesService from '../../services/courses';
import './AdminHomePage.css';

export function AdminHomePage() {
  const { user } = useAuth();
  const [courses, setCourses] = useState([]);
  const [selectedCourseId, setSelectedCourseId] = useState('');
  const [exportingFormat, setExportingFormat] = useState(null);
  const [exportNotice, setExportNotice] = useState('');

  useEffect(() => {
    let cancelled = false;
    async function loadCourses() {
      try {
        const res = await coursesService.getCourses(1, 100);
        const items = res?.items || [];
        const filtered =
          user?.role === 'lecturer' && user?.user_id
            ? items.filter((c) => c.lecturer_id === user.user_id)
            : items;
        if (!cancelled) setCourses(filtered);
      } catch {
        // Ignore if courses fail to load
      }
    }
    loadCourses();
    return () => {
      cancelled = true;
    };
  }, [user]);

  const handleExport = async (format) => {
    try {
      setExportingFormat(format);
      setExportNotice('');
      const filename = await feedbackService.exportFeedbackReport(format, {
        courseId: selectedCourseId ? Number(selectedCourseId) : null,
      });
      setExportNotice(`Downloaded ${filename}`);
    } catch (err) {
      setExportNotice(err.message || 'Export failed.');
    } finally {
      setExportingFormat(null);
    }
  };

  const now = new Date();
  const formattedLastLogin = `${String(now.getDate()).padStart(2, '0')}.${String(now.getMonth() + 1).padStart(2, '0')}.${now.getFullYear()} ${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;

  const deptName = user?.email?.includes('sarah.connor')
    ? 'Data Science & Artificial Intelligence'
    : user?.email?.includes('bob.student')
    ? 'Information Systems'
    : 'Computer Science & Engineering';

  return (
    <div className="admin-home-container">
      <div className="admin-profile-table-wrapper">
        <table className="admin-profile-grid">
          <tbody>
            <tr>
              <td className="admin-info-label">NAME :</td>
              <td className="admin-info-value">{user?.fullName || 'System Administrator'}</td>
            </tr>
            <tr>
              <td className="admin-info-label">ROLE :</td>
              <td className="admin-info-value">{(user?.role || 'ADMIN').toUpperCase()}</td>
            </tr>
            <tr>
              <td className="admin-info-label">EMAIL :</td>
              <td className="admin-info-value">{user?.email || 'admin@university.edu'}</td>
            </tr>
            <tr>
              <td className="admin-info-label">DEPARTMENT :</td>
              <td className="admin-info-value">{deptName}</td>
            </tr>
            <tr>
              <td className="admin-info-label">LAST LOGIN :</td>
              <td className="admin-info-value">{formattedLastLogin}</td>
            </tr>
          </tbody>
        </table>
      </div>

      {/* Export Feedback Report Card (for Lecturers & Admins) */}
      <div className="admin-export-card">
        <div className="admin-export-title">EXPORT FEEDBACK REPORT</div>
        <p className="admin-export-desc">
          Download a meeting-ready PDF or Excel (.xlsx) summary of student feedbacks, AI sentiment, and recurring topics.
        </p>

        {courses.length > 0 && (
          <div className="admin-export-filter">
            <label htmlFor="home-export-course">Filter by course:</label>
            <select
              id="home-export-course"
              value={selectedCourseId}
              onChange={(e) => setSelectedCourseId(e.target.value)}
              className="admin-export-select"
            >
              <option value="">All My Courses / Feedbacks</option>
              {courses.map((c) => (
                <option key={c.course_id} value={String(c.course_id)}>
                  {c.title}
                </option>
              ))}
            </select>
          </div>
        )}

        <div className="admin-export-actions">
          <button
            type="button"
            className="admin-export-btn pdf"
            onClick={() => handleExport('pdf')}
            disabled={exportingFormat !== null}
          >
            {exportingFormat === 'pdf' ? 'Generating PDF...' : 'Export PDF'}
          </button>
          <button
            type="button"
            className="admin-export-btn excel"
            onClick={() => handleExport('excel')}
            disabled={exportingFormat !== null}
          >
            {exportingFormat === 'excel' ? 'Generating Excel...' : 'Export Excel'}
          </button>
        </div>

        {exportNotice && (
          <div className="admin-export-notice" role="status">
            {exportNotice}
          </div>
        )}
      </div>
    </div>
  );
}

export default AdminHomePage;
