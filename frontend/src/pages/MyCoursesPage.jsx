import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import coursesService from '../services/courses';
import enrollmentsService from '../services/enrollments';
import surveysService from '../services/surveys';
import feedbackService from '../services/feedback';
import CourseSummaryModal from '../components/CourseSummaryModal';
import './MyCoursesPage.css';

export function MyCoursesPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [courses, setCourses] = useState([]);
  const [activeSurveys, setActiveSurveys] = useState([]);
  const [evaluatedCourseIds, setEvaluatedCourseIds] = useState(new Set());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [summaryCourse, setSummaryCourse] = useState(null);

  const isLecturerOrAdmin = user?.role === 'lecturer' || user?.role === 'admin';

  useEffect(() => {
    async function fetchData() {
      try {
        setLoading(true);
        const [courseData, surveysData, feedbacks] = await Promise.all([
          isLecturerOrAdmin
            ? coursesService.getCourses(1, 50)
            : enrollmentsService.getMyCourses().catch(() => []),
          surveysService.getSurveys(1, 50, 'active').catch(() => ({ items: [] })),
          feedbackService.getFeedbacks('COURSE_EVALUATION').catch(() => []),
        ]);

        const items = Array.isArray(courseData) ? courseData : (courseData?.items || []);
        setCourses(items);
        setActiveSurveys(surveysData?.items || []);

        const evaluated = new Set();
        feedbacks.forEach(f => {
          if (f.targetId) evaluated.add(Number(f.targetId));
        });
        setEvaluatedCourseIds(evaluated);
      } catch (err) {
        console.error('Error fetching courses:', err);
        setError('Failed to load enrolled courses.');
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, [isLecturerOrAdmin]);

  const getCourseSurvey = (courseId) => {
    return activeSurveys.find(s => Number(s.course_id) === Number(courseId)) || null;
  };

  const handleTakeSurvey = (course, survey) => {
    navigate(
      `/feedback?type=${encodeURIComponent(survey.source_type || 'COURSE_EVALUATION')}&courseId=${course.course_id}&surveyId=${survey.survey_id}`
    );
  };

  const handleGeneralCourseFeedback = (course) => {
    navigate(`/feedback?type=COURSE_EVALUATION&courseId=${course.course_id}`);
  };

  return (
    <div className="courses-page-container">
      {/* Compact Student Context Header */}
      <div className="courses-context-bar">
        <div className="courses-context-info">
          <span className="courses-context-name">{user?.fullName || 'Student'}</span>
          <span className="courses-context-meta">{user?.email} • {(user?.role || 'STUDENT').toUpperCase()}</span>
        </div>
        <div className="courses-context-count">
          Enrolled Courses: <strong>{courses.length}</strong>
        </div>
      </div>

      {/* Enrolled Courses & Active Course Surveys */}
      <div className="enrolled-courses-section">
        <div className="enrolled-courses-header">
          <h2>MY ENROLLED COURSES &amp; COURSE SURVEYS</h2>
        </div>

        {loading ? (
          <div className="courses-status-state">Loading enrolled courses...</div>
        ) : error && courses.length === 0 ? (
          <div className="courses-status-state error">{error}</div>
        ) : courses.length === 0 ? (
          <div className="courses-status-state">
            You are not enrolled in any courses this semester yet. You can still leave feedback for{' '}
            <button
              type="button"
              className="inline-link-btn"
              onClick={() => navigate('/feedback?type=SERVICE_REVIEW')}
            >
              Campus Services
            </button>{' '}
            or{' '}
            <button
              type="button"
              className="inline-link-btn"
              onClick={() => navigate('/surveys')}
            >
              Active Surveys
            </button>.
          </div>
        ) : (
          <div className="courses-table-wrapper">
            <table className="courses-data-table">
              <thead>
                <tr>
                  <th>CODE / TITLE</th>
                  <th>LECTURER</th>
                  <th>DEPARTMENT</th>
                  <th>ACTIVE SURVEY</th>
                  <th>ACTION</th>
                  {isLecturerOrAdmin && <th>AI SUMMARY</th>}
                </tr>
              </thead>
              <tbody>
                {courses.map((course) => {
                  const isEvaluated = evaluatedCourseIds.has(Number(course.course_id));
                  const courseSurvey = getCourseSurvey(course.course_id);

                  return (
                    <tr key={course.course_id}>
                      <td className="course-title-cell">{course.title}</td>
                      <td>{course.lecturer_name || 'Assigned Instructor'}</td>
                      <td>{course.department_name || 'Academic Department'}</td>
                      <td>
                        {courseSurvey ? (
                          <span className="survey-available-tag" title={courseSurvey.title}>
                            ● {courseSurvey.title}
                          </span>
                        ) : (
                          <span className="no-survey-tag">No active survey</span>
                        )}
                      </td>
                      <td>
                        {isEvaluated ? (
                          <span className="evaluation-done-tag">✓ EVALUATED</span>
                        ) : courseSurvey ? (
                          <button
                            type="button"
                            className="course-eval-btn"
                            onClick={() => handleTakeSurvey(course, courseSurvey)}
                          >
                            TAKE SURVEY →
                          </button>
                        ) : (
                          <button
                            type="button"
                            className="course-general-fb-btn"
                            onClick={() => handleGeneralCourseFeedback(course)}
                            title="Leave general feedback for this course"
                          >
                            FEEDBACK
                          </button>
                        )}
                      </td>
                      {isLecturerOrAdmin && (
                        <td>
                          <button
                            type="button"
                            className="course-summarize-btn"
                            onClick={() => setSummaryCourse(course)}
                            title="Request AI-generated summary of all feedback for this course"
                          >
                            ✨ Summarize feedback
                          </button>
                        </td>
                      )}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {summaryCourse && (
        <CourseSummaryModal
          course={summaryCourse}
          onClose={() => setSummaryCourse(null)}
        />
      )}
    </div>
  );
}

export default MyCoursesPage;
