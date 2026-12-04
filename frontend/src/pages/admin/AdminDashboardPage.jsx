import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import feedbackService from '../../services/feedback';
import './AdminDashboardPage.css';

function InstitutionTrendChart({ trends }) {
  const width = 680;
  const height = 220;
  const pad = { top: 20, right: 24, bottom: 40, left: 44 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const xFor = (idx) => {
    if (trends.length <= 1) return pad.left + plotW / 2;
    return pad.left + (idx / (trends.length - 1)) * plotW;
  };
  const yFor = (pct) => {
    const val = pct == null ? 0 : Math.max(0, Math.min(100, pct));
    return pad.top + plotH - (val / 100) * plotH;
  };

  const series = [
    { key: 'positive_percentage', label: 'Positive %', color: '#16a34a' },
    { key: 'neutral_percentage', label: 'Neutral %', color: '#64748b' },
    { key: 'negative_percentage', label: 'Negative %', color: '#dc2626' },
  ];

  const buildPath = (key) => {
    const pts = trends
      .map((s, idx) => (s[key] == null ? null : `${xFor(idx)},${yFor(s[key])}`))
      .filter(Boolean);
    return pts.length >= 2 ? `M ${pts.join(' L ')}` : '';
  };

  return (
    <div className="dash-svg-wrap">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="dash-trend-svg"
        role="img"
        aria-label="Institution-wide sentiment trend across semesters"
      >
        {[0, 25, 50, 75, 100].map((tick) => {
          const y = yFor(tick);
          return (
            <g key={tick}>
              <line
                x1={pad.left}
                y1={y}
                x2={width - pad.right}
                y2={y}
                stroke="#e2e8f0"
                strokeDasharray={tick === 0 ? undefined : '4 4'}
              />
              <text x={pad.left - 8} y={y + 4} textAnchor="end" fontSize="11" fill="#64748b">
                {tick}%
              </text>
            </g>
          );
        })}

        {series.map((s) => {
          const d = buildPath(s.key);
          if (!d) return null;
          return (
            <path
              key={s.key}
              d={d}
              fill="none"
              stroke={s.color}
              strokeWidth="2.75"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          );
        })}

        {trends.map((sem, idx) => {
          const x = xFor(idx);
          return (
            <g key={sem.semester_code}>
              {series.map((s) => {
                if (sem[s.key] == null) return null;
                return (
                  <circle
                    key={s.key}
                    cx={x}
                    cy={yFor(sem[s.key])}
                    r={4.5}
                    fill="#ffffff"
                    stroke={s.color}
                    strokeWidth="2.2"
                  />
                );
              })}
              <text x={x} y={height - 16} textAnchor="middle" fontSize="11" fontWeight="700" fill="#1e293b">
                {sem.semester_code}
              </text>
              <text x={x} y={height - 4} textAnchor="middle" fontSize="10" fill="#64748b">
                n={sem.analyzed_feedbacks}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function AdminDashboardPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [exportingFormat, setExportingFormat] = useState(null);

  const handleExport = async (format) => {
    try {
      setExportingFormat(format);
      await feedbackService.exportFeedbackReport(format);
    } catch (err) {
      setError(err.message || 'Failed to export report.');
    } finally {
      setExportingFormat(null);
    }
  };

  useEffect(() => {
    if (!isAdmin) return;
    let cancelled = false;

    async function loadDashboard() {
      try {
        setLoading(true);
        setError('');
        const res = await feedbackService.getInstitutionDashboard();
        if (!cancelled) setData(res);
      } catch (err) {
        if (!cancelled) {
          console.error('Failed to load institution dashboard:', err);
          setError('Failed to load institution-wide dashboard data.');
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadDashboard();
    return () => {
      cancelled = true;
    };
  }, [isAdmin]);

  if (!isAdmin) {
    return (
      <div className="dash-restricted-box">
        <div className="restricted-card">
          <div className="restricted-icon">🔒</div>
          <h2>ACCESS RESTRICTED</h2>
          <p>Only users with the <strong>ADMIN</strong> role can access the Institution-Wide Dashboard.</p>
        </div>
      </div>
    );
  }

  const overall = data?.overall_sentiment;
  const departments = data?.departments || [];
  const topTopics = data?.top_topics || [];
  const trends = data?.trends || [];
  const problemAreas = data?.problem_areas || [];

  return (
    <div className="admin-dashboard-container">
      <div className="dash-header">
        <div>
          <div className="dash-subtitle">SPRINT 6 · INSTITUTION-WIDE EXECUTIVE DASHBOARD</div>
          <p className="dash-description">
            Aggregated sentiment, top recurring topics, and semester trends across all university departments to pinpoint institution-wide problem areas.
          </p>
        </div>
        <div className="dash-quick-links">
          <button
            type="button"
            className="dash-export-btn pdf"
            onClick={() => handleExport('pdf')}
            disabled={exportingFormat !== null}
          >
            {exportingFormat === 'pdf' ? 'Exporting...' : 'Export PDF'}
          </button>
          <button
            type="button"
            className="dash-export-btn excel"
            onClick={() => handleExport('excel')}
            disabled={exportingFormat !== null}
          >
            {exportingFormat === 'excel' ? 'Exporting...' : 'Export Excel'}
          </button>
          <Link to="/admin/trends" className="dash-link-btn">Detailed Course/Service Trends →</Link>
        </div>
      </div>

      {error && <div className="dash-error-banner">{error}</div>}
      {loading && <div className="dash-loading-box">Loading institution-wide analytics...</div>}

      {!loading && data && (
        <>
          {/* KPI Cards */}
          <div className="dash-kpi-grid">
            <div className="dash-kpi-card">
              <div className="kpi-label">INSTITUTION SATISFACTION</div>
              <div className="kpi-value">
                {overall?.satisfaction_index != null ? `${overall.satisfaction_index}/100` : 'N/A'}
              </div>
              <div className="kpi-hint">
                Positive: {overall?.positive_percentage ?? '—'}% · Negative: {overall?.negative_percentage ?? '—'}%
              </div>
            </div>

            <div className="dash-kpi-card">
              <div className="kpi-label">TOTAL FEEDBACKS</div>
              <div className="kpi-value">{overall?.total_feedbacks ?? 0}</div>
              <div className="kpi-hint">{overall?.total_analyzed ?? 0} AI-analyzed</div>
            </div>

            <div className="dash-kpi-card">
              <div className="kpi-label">DEPARTMENTS TRACKED</div>
              <div className="kpi-value">
                {overall?.departments_with_data ?? 0} / {overall?.total_departments ?? 0}
              </div>
              <div className="kpi-hint">Departments with analyzed feedback</div>
            </div>

            <div className={`dash-kpi-card ${problemAreas.length > 0 ? 'kpi-alert' : ''}`}>
              <div className="kpi-label">FLAGGED PROBLEM AREAS</div>
              <div className="kpi-value">{problemAreas.length}</div>
              <div className="kpi-hint">Departments &amp; topics needing attention</div>
            </div>
          </div>

          {/* Problem Areas + Institution Trend Row */}
          <div className="dash-two-col">
            {/* Problem Areas Spotlight */}
            <section className="dash-panel" aria-labelledby="problem-areas-heading">
              <div className="dash-panel-header">
                <h2 id="problem-areas-heading">Institution-Wide Problem Areas</h2>
                <span className="dash-badge-count">{problemAreas.length} flagged</span>
              </div>

              {problemAreas.length === 0 ? (
                <div className="dash-empty-note">No critical problem areas flagged across departments.</div>
              ) : (
                <ul className="problem-areas-list">
                  {problemAreas.map((item, idx) => (
                    <li key={`${item.kind}-${item.title}-${idx}`} className={`problem-item severity-${item.severity}`}>
                      <div className="problem-item-top">
                        <span className={`severity-pill ${item.severity}`}>
                          {item.kind.toUpperCase()} · {item.severity.toUpperCase()}
                        </span>
                        <span className="problem-metric">{item.metric_label}</span>
                      </div>
                      <div className="problem-title">{item.title}</div>
                      <div className="problem-detail">{item.detail}</div>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {/* Institution-Wide Semester Trend */}
            <section className="dash-panel" aria-labelledby="inst-trend-heading">
              <div className="dash-panel-header">
                <div>
                  <h2 id="inst-trend-heading">Institution-Wide Sentiment Trend</h2>
                  <p className="dash-panel-sub">Aggregated across all courses, services &amp; surveys by semester</p>
                </div>
                <div className="dash-legend">
                  <span className="legend-item"><span className="legend-dot pos" />Pos</span>
                  <span className="legend-item"><span className="legend-dot neu" />Neu</span>
                  <span className="legend-item"><span className="legend-dot neg" />Neg</span>
                </div>
              </div>

              {overall && overall.total_analyzed > 0 && (
                <div className="overall-bar-wrap" aria-label="Overall institution sentiment distribution">
                  <div className="stacked-bar">
                    <div className="bar-pos" style={{ width: `${overall.positive_percentage || 0}%` }} />
                    <div className="bar-neu" style={{ width: `${overall.neutral_percentage || 0}%` }} />
                    <div className="bar-neg" style={{ width: `${overall.negative_percentage || 0}%` }} />
                  </div>
                </div>
              )}

              {data.has_sufficient_trend_data ? (
                <InstitutionTrendChart trends={trends} />
              ) : (
                <div className="dash-insufficient-trend" role="status">
                  {data.trend_message || 'At least two semesters of data are needed to display a trend.'}
                </div>
              )}
            </section>
          </div>

          {/* Department Comparison Table */}
          <section className="dash-panel" aria-labelledby="dept-table-caption">
            <div
              tabIndex={0}
              role="region"
              aria-labelledby="dept-table-caption"
              className="dash-table-wrapper"
            >
              <table className="dash-table">
                <caption id="dept-table-caption">
                  Sentiment &amp; Top Topics Across All Departments
                </caption>
                <thead>
                  <tr>
                    <th>Department</th>
                    <th>Status</th>
                    <th>Courses</th>
                    <th>Feedbacks</th>
                    <th>Sentiment Split</th>
                    <th>Satisfaction</th>
                    <th>Top Topics</th>
                  </tr>
                </thead>
                <tbody>
                  {departments.map((dept) => (
                    <tr key={dept.department_id}>
                      <th>{dept.department_name}</th>
                      <td>
                        <span className={`status-pill status-${dept.problem_level}`}>
                          {dept.problem_level.replace('_', ' ').toUpperCase()}
                        </span>
                      </td>
                      <td>{dept.course_count}</td>
                      <td>{dept.total_feedbacks} ({dept.analyzed_feedbacks} analyzed)</td>
                      <td>
                        {dept.has_data ? (
                          <div className="mini-sentiment-cell">
                            <div className="stacked-bar small">
                              <div className="bar-pos" style={{ width: `${dept.positive_percentage || 0}%` }} />
                              <div className="bar-neu" style={{ width: `${dept.neutral_percentage || 0}%` }} />
                              <div className="bar-neg" style={{ width: `${dept.negative_percentage || 0}%` }} />
                            </div>
                            <span className="mini-pct-text">
                              +{dept.positive_percentage}% / ~{dept.neutral_percentage}% / -{dept.negative_percentage}%
                            </span>
                          </div>
                        ) : (
                          <span className="muted-text">No data</span>
                        )}
                      </td>
                      <td>{dept.satisfaction_index != null ? `${dept.satisfaction_index}/100` : '—'}</td>
                      <td>
                        {dept.top_topics.length === 0
                          ? 'None'
                          : dept.top_topics.map((t) => `${t.topic_name} (${t.count})`).join(', ')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {/* Top Topics Across All Departments */}
          <section className="dash-panel" aria-labelledby="topics-table-caption">
            <div
              tabIndex={0}
              role="region"
              aria-labelledby="topics-table-caption"
              className="dash-table-wrapper"
            >
              <table className="dash-table">
                <caption id="topics-table-caption">
                  Top Institution-Wide Topics &amp; Affected Departments
                </caption>
                <thead>
                  <tr>
                    <th>Topic</th>
                    <th>Total Mentions</th>
                    <th>Predominant Sentiment</th>
                    <th>Pos / Neu / Neg</th>
                    <th>Affected Departments</th>
                  </tr>
                </thead>
                <tbody>
                  {topTopics.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="muted-text">No AI-detected topics yet.</td>
                    </tr>
                  ) : (
                    topTopics.map((topic) => (
                      <tr key={topic.topic_id}>
                        <th>{topic.topic_name}</th>
                        <td>{topic.total_count}</td>
                        <td>
                          <span className={`sentiment-pill ${topic.predominant_sentiment}`}>
                            {topic.predominant_sentiment.toUpperCase()}
                          </span>
                        </td>
                        <td>
                          <span className="pos-text">{topic.positive_count}</span> /{' '}
                          <span className="neu-text">{topic.neutral_count}</span> /{' '}
                          <span className="neg-text">{topic.negative_count}</span>
                        </td>
                        <td>
                          {topic.affected_departments.length > 0
                            ? topic.affected_departments.join(', ')
                            : 'Campus Services / General'}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
}

export default AdminDashboardPage;
