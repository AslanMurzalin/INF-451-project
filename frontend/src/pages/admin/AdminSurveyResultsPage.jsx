import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import surveysService from '../../services/surveys';
import feedbackService from '../../services/feedback';
import adminService from '../../services/admin';
import coursesService from '../../services/courses';
import servicesService from '../../services/services';
import { StarIcon } from '../../assets/icons';
import './AdminSurveyResultsPage.css';

export function AdminSurveyResultsPage() {
  const { user } = useAuth();
  const [surveys, setSurveys] = useState([]);
  const [analytics, setAnalytics] = useState([]);
  const [availableSources, setAvailableSources] = useState([]);
  const [courses, setCourses] = useState([]);
  const [services, setServices] = useState([]);
  const [selectedSurveyModal, setSelectedSurveyModal] = useState(null);
  const [loading, setLoading] = useState(true);

  // Create Survey Modal State
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newDescription, setNewDescription] = useState('');
  const [newSourceType, setNewSourceType] = useState('SURVEY');
  const [newCourseId, setNewCourseId] = useState('');
  const [newServiceId, setNewServiceId] = useState('');
  const [newStartDate, setNewStartDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [newEndDate, setNewEndDate] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 30);
    return d.toISOString().slice(0, 10);
  });

  // Survey Body Builder (stars + slidedown)
  const [questions, setQuestions] = useState([
    { id: 'q_1', type: 'stars', label: 'Overall Quality', required: true },
  ]);
  const [newQType, setNewQType] = useState('stars');
  const [newQLabel, setNewQLabel] = useState('');
  const [newQOptions, setNewQOptions] = useState('Too Slow, Optimal, Too Fast');

  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState('');

  async function loadSurveyData() {
    try {
      setLoading(true);
      const [surveysData, analyticsData, activeSrcs, coursesData, servicesData] = await Promise.all([
        surveysService.getSurveys(1, 50),
        feedbackService.getSurveyAnalytics(),
        adminService.getActiveFeedbackSources(),
        coursesService.getCourses(1, 50).catch(() => ({ items: [] })),
        servicesService.getServices(1, 50).catch(() => ({ items: [] })),
      ]);

      setSurveys(surveysData?.items || []);
      setAnalytics(analyticsData || []);
      setAvailableSources(activeSrcs || []);
      const cList = coursesData?.items || [];
      const sList = servicesData?.items || [];
      setCourses(cList);
      setServices(sList);
      if (activeSrcs?.length > 0 && !activeSrcs.some(s => s.source_type === newSourceType)) {
        setNewSourceType(activeSrcs[0].source_type);
      }
      if (cList.length > 0 && !newCourseId) setNewCourseId(String(cList[0].course_id));
      if (sList.length > 0 && !newServiceId) setNewServiceId(String(sList[0].service_id));
    } catch (err) {
      console.error('Failed to load survey analytics:', err);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadSurveyData();
  }, []);

  const selectedSourceObj = availableSources.find(s => s.source_type === newSourceType);

  const handleAddQuestion = () => {
    if (!newQLabel.trim()) return;
    if (newQType === 'slidedown') {
      const opts = newQOptions.split(',').map(o => o.trim()).filter(Boolean);
      if (opts.length < 2) {
        setCreateError('Slidedown question requires at least 2 comma-separated options.');
        return;
      }
      setQuestions(prev => [
        ...prev,
        { id: `q_${Date.now()}`, type: 'slidedown', label: newQLabel.trim(), options: opts, required: true }
      ]);
    } else {
      setQuestions(prev => [
        ...prev,
        { id: `q_${Date.now()}`, type: 'stars', label: newQLabel.trim(), required: true }
      ]);
    }
    setCreateError('');
    setNewQLabel('');
  };

  const handleRemoveQuestion = (qId) => {
    setQuestions(prev => prev.filter(q => q.id !== qId));
  };

  const handleCreateSurvey = async (e) => {
    e.preventDefault();
    setCreateError('');

    if (newTitle.trim().length < 2) {
      setCreateError('Survey title must be at least 2 characters.');
      return;
    }

    if (questions.length === 0) {
      setCreateError('Add at least one star rating or slidedown question to the survey body.');
      return;
    }

    const startIso = `${newStartDate}T00:00:00Z`;
    const endIso = `${newEndDate}T23:59:59Z`;
    if (new Date(endIso) <= new Date(startIso)) {
      setCreateError('End date must be after start date.');
      return;
    }

    try {
      setCreating(true);
      await surveysService.createSurvey({
        title: newTitle.trim(),
        description: newDescription.trim() || null,
        source_type: newSourceType,
        course_id: selectedSourceObj?.target_entity === 'course' ? newCourseId : null,
        service_id: selectedSourceObj?.target_entity === 'service' ? newServiceId : null,
        questions,
        start_date: startIso,
        end_date: endIso,
      });
      setNewTitle('');
      setNewDescription('');
      setQuestions([{ id: 'q_1', type: 'stars', label: 'Overall Quality', required: true }]);
      setShowCreateModal(false);
      await loadSurveyData();
    } catch (err) {
      setCreateError(err?.data?.detail || err?.message || 'Failed to create survey.');
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteSurvey = async (survey) => {
    if (!window.confirm(`Delete survey "${survey.title}"?`)) return;
    try {
      await surveysService.deleteSurvey(survey.survey_id);
      await loadSurveyData();
    } catch (err) {
      console.error('Failed to delete survey:', err);
    }
  };

  const getAnalyticsForSurvey = (surveyId, title) => {
    return analytics.find(
      (a) => a.surveyId === Number(surveyId) || a.surveyTitle === title
    ) || {
      surveyId,
      responsesCount: 0,
      averageRating: 0,
      ratingsBreakdown: { 5: 0, 4: 0, 3: 0, 2: 0, 1: 0 },
      criteriaScores: {},
      responses: []
    };
  };

  return (
    <div className="admin-surveys-container">
      <div className="admin-surveys-topbar">
        <div className="admin-surveys-subtitle">
          INSTITUTIONAL SURVEYS & CAMPAIGN RESULTS
        </div>
        <button
          type="button"
          className="create-survey-btn"
          onClick={() => {
            setCreateError('');
            setShowCreateModal(true);
          }}
        >
          + CREATE SURVEY
        </button>
      </div>

      {loading ? (
        <div className="admin-surveys-loading">Loading survey results and analytics...</div>
      ) : (
        <div className="surveys-results-grid">
          {surveys.map((survey) => {
            const data = getAnalyticsForSurvey(survey.survey_id, survey.title);
            const total = data.responsesCount;
            const avg = data.averageRating || 0;

            return (
              <div key={survey.survey_id} className="survey-result-card">
                <div className="survey-card-head">
                  <span className="survey-topic-badge">{survey.source_type || survey.topic || 'SURVEY'}</span>
                  <span className="survey-badge-active">{survey.is_active === false ? 'CLOSED' : 'ACTIVE CAMPAIGN'}</span>
                </div>

                <h3 className="survey-head-title">{survey.title}</h3>
                <p className="survey-head-desc">
                  {survey.description || `${(survey.questions || []).length} configured question(s)`}
                </p>

                {/* Metrics Row */}
                <div className="survey-metrics-box">
                  <div className="metric-box-item">
                    <span className="m-label">TOTAL RESPONSES</span>
                    <span className="m-val">{total}</span>
                  </div>
                  <div className="metric-box-item">
                    <span className="m-label">AVERAGE RATING</span>
                    <div className="m-val-stars">
                      <StarIcon size={14} filled={true} color="#f59e0b" />
                      <span>{avg > 0 ? `${avg} / 5` : 'N/A'}</span>
                    </div>
                  </div>
                </div>

                {/* Criteria breakdown */}
                {Object.keys(data.criteriaScores).length > 0 && (
                  <div className="criteria-averages-section">
                    <div className="crit-sec-title">CRITERIA SATISFACTION SCORES:</div>
                    <div className="crit-bars-stack">
                      {Object.entries(data.criteriaScores).map(([crit, score]) => (
                        <div key={crit} className="crit-bar-row">
                          <span className="crit-name">{crit}</span>
                          <div className="crit-progress-bg">
                            <div
                              className="crit-progress-fill"
                              style={{ width: `${(Number(score) / 5) * 100}%` }}
                            />
                          </div>
                          <span className="crit-score-num">{score} / 5</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div className="survey-card-footer">
                  <button
                    type="button"
                    className="view-responses-btn"
                    onClick={() => setSelectedSurveyModal({ survey, data })}
                  >
                    VIEW STUDENT RESPONSES ({total}) →
                  </button>
                  {(user?.role === 'admin' || (survey.created_by && survey.created_by === user?.userId)) && (
                    <button
                      type="button"
                      className="delete-survey-btn"
                      onClick={() => handleDeleteSurvey(survey)}
                      title="Delete this survey"
                    >
                      DELETE
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Responses Modal */}
      {selectedSurveyModal && (
        <div className="modal-backdrop" onClick={() => setSelectedSurveyModal(null)}>
          <div className="modal-card survey-responses-modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header-row">
              <h3 className="modal-title">
                RESPONSES FOR: {selectedSurveyModal.survey.title}
              </h3>
              <button
                type="button"
                className="modal-close-icon-btn"
                onClick={() => setSelectedSurveyModal(null)}
              >
                ✕
              </button>
            </div>

            <div className="survey-modal-body">
              {selectedSurveyModal.data.responses.length === 0 ? (
                <div className="no-responses-hint">No student responses submitted for this survey yet.</div>
              ) : (
                <div className="responses-list-stack">
                  {selectedSurveyModal.data.responses.map((resp) => (
                    <div key={resp.id} className="survey-response-item">
                      <div className="resp-header">
                        <span className="resp-student">
                          {resp.isAnonymous ? 'Anonymous Student' : `${resp.studentName} (${resp.studentEmail})`}
                        </span>
                        <div className="resp-meta">
                          <span className="resp-date">{resp.feedbackDate}</span>
                          <span className="resp-rating-badge">★ {resp.rating} / 5</span>
                        </div>
                      </div>

                      <div className="resp-feedback-text">
                        "{resp.feedback}"
                      </div>

                      {resp.customAnswers && Object.keys(resp.customAnswers).length > 0 && (
                        <div className="resp-custom-answers">
                          {Object.entries(resp.customAnswers).map(([k, v]) => (
                            <div key={k} className="resp-ca-item">
                              <strong>{k}:</strong> {v}
                            </div>
                          ))}
                        </div>
                      )}

                      {resp.responseNote && (
                        <div className="resp-official-note">
                          <strong>Admin Note:</strong> {resp.responseNote}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="modal-actions">
              <button
                type="button"
                className="modal-cancel-btn"
                onClick={() => setSelectedSurveyModal(null)}
              >
                CLOSE
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create Custom Survey Modal */}
      {showCreateModal && (
        <div className="modal-backdrop" onClick={() => setShowCreateModal(false)}>
          <div className="modal-card create-survey-modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header-row">
              <h3 className="modal-title">CREATE CUSTOM SURVEY</h3>
              <button
                type="button"
                className="modal-close-icon-btn"
                onClick={() => setShowCreateModal(false)}
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleCreateSurvey} className="create-survey-form">
              {createError && <div className="create-survey-error">{createError}</div>}

              <div className="create-survey-field">
                <label htmlFor="survey-source-select">SURVEY SOURCE (DEFINED BY ADMIN)</label>
                <select
                  id="survey-source-select"
                  value={newSourceType}
                  onChange={(e) => setNewSourceType(e.target.value)}
                >
                  {availableSources.map(src => (
                    <option key={src.source_type} value={src.source_type}>
                      {src.display_name} [{src.target_entity?.toUpperCase()}]
                    </option>
                  ))}
                </select>
              </div>

              {selectedSourceObj?.target_entity === 'course' && courses.length > 0 && (
                <div className="create-survey-field">
                  <label htmlFor="survey-course-select">TARGET COURSE</label>
                  <select
                    id="survey-course-select"
                    value={newCourseId}
                    onChange={(e) => setNewCourseId(e.target.value)}
                  >
                    {courses.map(c => (
                      <option key={c.course_id} value={c.course_id}>{c.title}</option>
                    ))}
                  </select>
                </div>
              )}

              {selectedSourceObj?.target_entity === 'service' && services.length > 0 && (
                <div className="create-survey-field">
                  <label htmlFor="survey-service-select">TARGET CAMPUS SERVICE</label>
                  <select
                    id="survey-service-select"
                    value={newServiceId}
                    onChange={(e) => setNewServiceId(e.target.value)}
                  >
                    {services.map(srv => (
                      <option key={srv.service_id} value={srv.service_id}>{srv.name}</option>
                    ))}
                  </select>
                </div>
              )}

              <div className="create-survey-field">
                <label htmlFor="survey-title-input">SURVEY TITLE</label>
                <input
                  id="survey-title-input"
                  type="text"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  placeholder="e.g. Midterm Course Pace & Lab Feedback"
                  required
                />
              </div>

              <div className="create-survey-field">
                <label htmlFor="survey-desc-input">DESCRIPTION (OPTIONAL)</label>
                <input
                  id="survey-desc-input"
                  type="text"
                  value={newDescription}
                  onChange={(e) => setNewDescription(e.target.value)}
                  placeholder="Short instructions for students..."
                />
              </div>

              <div className="create-survey-dates-row">
                <div className="create-survey-field">
                  <label htmlFor="survey-start-input">START DATE</label>
                  <input
                    id="survey-start-input"
                    type="date"
                    value={newStartDate}
                    onChange={(e) => setNewStartDate(e.target.value)}
                    required
                  />
                </div>
                <div className="create-survey-field">
                  <label htmlFor="survey-end-input">END DATE</label>
                  <input
                    id="survey-end-input"
                    type="date"
                    value={newEndDate}
                    onChange={(e) => setNewEndDate(e.target.value)}
                    required
                  />
                </div>
              </div>

              {/* Survey Body Builder: Stars & Slidedown */}
              <div className="survey-builder-box">
                <div className="survey-builder-title">SURVEY BODY (STARS &amp; SLIDEDOWN BAR)</div>
                <div className="survey-builder-add-row">
                  <select
                    value={newQType}
                    onChange={(e) => setNewQType(e.target.value)}
                    className="builder-type-select"
                  >
                    <option value="stars">★ Star Rating (1–5)</option>
                    <option value="slidedown">▾ Slidedown Bar</option>
                  </select>
                  <input
                    type="text"
                    value={newQLabel}
                    onChange={(e) => setNewQLabel(e.target.value)}
                    placeholder="Question text..."
                  />
                  <button type="button" className="builder-add-q-btn" onClick={handleAddQuestion}>
                    + ADD
                  </button>
                </div>

                {newQType === 'slidedown' && (
                  <input
                    type="text"
                    value={newQOptions}
                    onChange={(e) => setNewQOptions(e.target.value)}
                    placeholder="Comma-separated options (e.g. Too Slow, Optimal, Too Fast)"
                    className="builder-options-input"
                  />
                )}

                <div className="survey-questions-preview">
                  {questions.map((q) => (
                    <div key={q.id} className="survey-q-pill">
                      <span>
                        <strong>{q.type === 'stars' ? '★ STARS' : '▾ SLIDEDOWN'}:</strong> {q.label}
                        {q.options ? ` (${q.options.join(' / ')})` : ''}
                      </span>
                      <button type="button" onClick={() => handleRemoveQuestion(q.id)} title="Remove question">
                        ✕
                      </button>
                    </div>
                  ))}
                </div>
              </div>

              <div className="modal-actions">
                <button
                  type="button"
                  className="modal-cancel-btn"
                  onClick={() => setShowCreateModal(false)}
                >
                  CANCEL
                </button>
                <button
                  type="submit"
                  className="create-survey-submit-btn"
                  disabled={creating}
                >
                  {creating ? 'CREATING...' : 'CREATE SURVEY'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default AdminSurveyResultsPage;
