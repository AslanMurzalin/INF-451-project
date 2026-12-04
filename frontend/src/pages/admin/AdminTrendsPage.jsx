import React, { useState, useEffect, useMemo } from 'react';
import { useAuth } from '../../context/AuthContext';
import feedbackService from '../../services/feedback';
import coursesService from '../../services/courses';
import servicesService from '../../services/services';
import './AdminTrendsPage.css';

const TOPIC_COLORS = [
  '#0284c7', // sky blue
  '#7c3aed', // violet
  '#d97706', // amber
  '#059669', // emerald
  '#db2777', // pink
  '#4f46e5', // indigo
  '#dc2626', // red
  '#0d9488', // teal
];

function SentimentTrendChart({ semesters }) {
  const [hoveredIdx, setHoveredIdx] = useState(null);

  const width = 760;
  const height = 280;
  const pad = { top: 24, right: 28, bottom: 48, left: 48 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const xFor = (idx) => {
    if (semesters.length <= 1) return pad.left + plotW / 2;
    return pad.left + (idx / (semesters.length - 1)) * plotW;
  };
  const yFor = (pct) => {
    const val = pct == null ? 0 : Math.max(0, Math.min(100, pct));
    return pad.top + plotH - (val / 100) * plotH;
  };

  const buildPath = (key) => {
    const pts = semesters
      .map((s, idx) => (s[key] == null ? null : `${xFor(idx)},${yFor(s[key])}`))
      .filter(Boolean);
    return pts.length >= 2 ? `M ${pts.join(' L ')}` : '';
  };

  const series = [
    { key: 'positive_percentage', label: 'Positive %', color: '#16a34a' },
    { key: 'neutral_percentage', label: 'Neutral %', color: '#64748b' },
    { key: 'negative_percentage', label: 'Negative %', color: '#dc2626' },
  ];

  const activeSem = hoveredIdx != null ? semesters[hoveredIdx] : null;

  return (
    <div className="trend-chart-card">
      <div className="trend-chart-header">
        <div>
          <h3>Sentiment Trend Across Semesters</h3>
          <p>Percentage of analyzed feedback classified as Positive, Neutral, or Negative per semester</p>
        </div>
        <div className="trend-legend" aria-label="Sentiment legend">
          {series.map((s) => (
            <span key={s.key} className="legend-item">
              <span className="legend-dot" style={{ backgroundColor: s.color }} />
              {s.label}
            </span>
          ))}
        </div>
      </div>

      <div className="svg-chart-wrap">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="trend-svg"
          role="img"
          aria-label="Line chart of sentiment percentages across semesters"
        >
          {/* Horizontal gridlines */}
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
                <text
                  x={pad.left - 8}
                  y={y + 4}
                  textAnchor="end"
                  fontSize="11"
                  fill="#64748b"
                >
                  {tick}%
                </text>
              </g>
            );
          })}

          {/* Hover vertical guide */}
          {hoveredIdx != null && (
            <line
              x1={xFor(hoveredIdx)}
              y1={pad.top}
              x2={xFor(hoveredIdx)}
              y2={pad.top + plotH}
              stroke="#94a3b8"
              strokeDasharray="3 3"
            />
          )}

          {/* Lines */}
          {series.map((s) => {
            const d = buildPath(s.key);
            if (!d) return null;
            return (
              <path
                key={s.key}
                d={d}
                fill="none"
                stroke={s.color}
                strokeWidth="3"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            );
          })}

          {/* Data points & X-axis labels */}
          {semesters.map((sem, idx) => {
            const x = xFor(idx);
            return (
              <g
                key={sem.semester_code}
                className="chart-point-group"
                onMouseEnter={() => setHoveredIdx(idx)}
                onMouseLeave={() => setHoveredIdx(null)}
              >
                <rect
                  x={x - 28}
                  y={pad.top}
                  width={56}
                  height={plotH + 34}
                  fill="transparent"
                />
                {series.map((s) => {
                  if (sem[s.key] == null) return null;
                  const y = yFor(sem[s.key]);
                  return (
                    <circle
                      key={s.key}
                      cx={x}
                      cy={y}
                      r={hoveredIdx === idx ? 6 : 4.5}
                      fill="#ffffff"
                      stroke={s.color}
                      strokeWidth="2.5"
                    />
                  );
                })}
                <text
                  x={x}
                  y={height - 20}
                  textAnchor="middle"
                  fontSize="12"
                  fontWeight="700"
                  fill="#1e293b"
                >
                  {sem.semester_code}
                </text>
                <text
                  x={x}
                  y={height - 6}
                  textAnchor="middle"
                  fontSize="10"
                  fill="#64748b"
                >
                  n={sem.analyzed_feedbacks}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {activeSem && (
        <div className="chart-hover-bar" role="status">
          <strong>{activeSem.semester_code}</strong> ({activeSem.period}):{' '}
          <span className="pos-text">Positive {activeSem.positive_percentage ?? '—'}% ({activeSem.positive_count})</span> ·{' '}
          <span className="neu-text">Neutral {activeSem.neutral_percentage ?? '—'}% ({activeSem.neutral_count})</span> ·{' '}
          <span className="neg-text">Negative {activeSem.negative_percentage ?? '—'}% ({activeSem.negative_count})</span>
        </div>
      )}
    </div>
  );
}

function TopicTrendChart({ semesters, allTopics }) {
  const [hiddenTopics, setHiddenTopics] = useState({});
  const [hoveredIdx, setHoveredIdx] = useState(null);

  const visibleTopics = useMemo(
    () => allTopics.slice(0, 8),
    [allTopics]
  );

  const toggleTopic = (name) => {
    setHiddenTopics((prev) => ({ ...prev, [name]: !prev[name] }));
  };

  if (visibleTopics.length === 0) {
    return (
      <div className="trend-chart-card">
        <h3>Topic Frequency Across Semesters</h3>
        <p className="empty-topics-note">No recurring topics were detected in feedbacks for this selection yet.</p>
      </div>
    );
  }

  // Build count lookup: semester_code -> { topicName: count }
  const countMap = {};
  let maxCount = 1;
  semesters.forEach((sem) => {
    countMap[sem.semester_code] = {};
    (sem.topics || []).forEach((t) => {
      countMap[sem.semester_code][t.topic_name] = t.count;
      if (!hiddenTopics[t.topic_name] && t.count > maxCount) {
        maxCount = t.count;
      }
    });
  });

  const width = 760;
  const height = 280;
  const pad = { top: 24, right: 28, bottom: 48, left: 48 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const xFor = (idx) => {
    if (semesters.length <= 1) return pad.left + plotW / 2;
    return pad.left + (idx / (semesters.length - 1)) * plotW;
  };
  const yFor = (val) => pad.top + plotH - (val / maxCount) * plotH;

  const yTicks = Array.from({ length: Math.min(maxCount, 5) + 1 }, (_, i) =>
    Math.round((i / Math.min(maxCount, 5)) * maxCount)
  );
  const uniqueTicks = [...new Set(yTicks)];

  const activeSem = hoveredIdx != null ? semesters[hoveredIdx] : null;

  return (
    <div className="trend-chart-card">
      <div className="trend-chart-header">
        <div>
          <h3>Topic Frequency Across Semesters</h3>
          <p>Number of feedback entries mentioning each AI-detected topic per semester</p>
        </div>
      </div>

      <div className="topic-filter-pills" role="group" aria-label="Toggle topics in chart">
        {visibleTopics.map((topicName, i) => {
          const color = TOPIC_COLORS[i % TOPIC_COLORS.length];
          const isHidden = !!hiddenTopics[topicName];
          return (
            <button
              key={topicName}
              type="button"
              className={`topic-pill-btn ${isHidden ? 'muted' : ''}`}
              onClick={() => toggleTopic(topicName)}
              aria-pressed={!isHidden}
            >
              <span className="legend-dot" style={{ backgroundColor: isHidden ? '#cbd5e1' : color }} />
              {topicName}
            </button>
          );
        })}
      </div>

      <div className="svg-chart-wrap">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="trend-svg"
          role="img"
          aria-label="Line chart of topic frequencies across semesters"
        >
          {uniqueTicks.map((tick) => {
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
                <text
                  x={pad.left - 8}
                  y={y + 4}
                  textAnchor="end"
                  fontSize="11"
                  fill="#64748b"
                >
                  {tick}
                </text>
              </g>
            );
          })}

          {hoveredIdx != null && (
            <line
              x1={xFor(hoveredIdx)}
              y1={pad.top}
              x2={xFor(hoveredIdx)}
              y2={pad.top + plotH}
              stroke="#94a3b8"
              strokeDasharray="3 3"
            />
          )}

          {visibleTopics.map((topicName, tIdx) => {
            if (hiddenTopics[topicName]) return null;
            const color = TOPIC_COLORS[tIdx % TOPIC_COLORS.length];
            const pathD = semesters
              .map((sem, sIdx) => {
                const cnt = countMap[sem.semester_code][topicName] || 0;
                return `${sIdx === 0 ? 'M' : 'L'} ${xFor(sIdx)},${yFor(cnt)}`;
              })
              .join(' ');

            return (
              <g key={topicName}>
                <path
                  d={pathD}
                  fill="none"
                  stroke={color}
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                {semesters.map((sem, sIdx) => {
                  const cnt = countMap[sem.semester_code][topicName] || 0;
                  return (
                    <circle
                      key={`${topicName}-${sem.semester_code}`}
                      cx={xFor(sIdx)}
                      cy={yFor(cnt)}
                      r={hoveredIdx === sIdx ? 5.5 : 4}
                      fill="#ffffff"
                      stroke={color}
                      strokeWidth="2"
                    />
                  );
                })}
              </g>
            );
          })}

          {semesters.map((sem, idx) => {
            const x = xFor(idx);
            return (
              <g
                key={sem.semester_code}
                className="chart-point-group"
                onMouseEnter={() => setHoveredIdx(idx)}
                onMouseLeave={() => setHoveredIdx(null)}
              >
                <rect
                  x={x - 28}
                  y={pad.top}
                  width={56}
                  height={plotH + 34}
                  fill="transparent"
                />
                <text
                  x={x}
                  y={height - 16}
                  textAnchor="middle"
                  fontSize="12"
                  fontWeight="700"
                  fill="#1e293b"
                >
                  {sem.semester_code}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {activeSem && (
        <div className="chart-hover-bar" role="status">
          <strong>{activeSem.semester_code}</strong>:{' '}
          {visibleTopics
            .filter((t) => !hiddenTopics[t])
            .map((t) => `${t}: ${countMap[activeSem.semester_code][t] || 0}`)
            .join(' · ')}
        </div>
      )}
    </div>
  );
}

export function AdminTrendsPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';

  const [entityType, setEntityType] = useState('course'); // 'course' | 'service'
  const [entities, setEntities] = useState([]);
  const [selectedId, setSelectedId] = useState('');
  const [trendData, setTrendData] = useState(null);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingTrends, setLoadingTrends] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!isAdmin) return;
    let cancelled = false;

    async function loadEntities() {
      try {
        setLoadingList(true);
        setError('');
        setTrendData(null);
        if (entityType === 'course') {
          const res = await coursesService.getCourses(1, 100);
          const items = (res?.items || []).map((c) => ({
            id: c.course_id,
            name: c.title,
          }));
          if (!cancelled) {
            setEntities(items);
            setSelectedId(items.length > 0 ? String(items[0].id) : '');
          }
        } else {
          const res = await servicesService.getServices(1, 100);
          const items = (res?.items || []).map((s) => ({
            id: s.service_id,
            name: s.name,
          }));
          if (!cancelled) {
            setEntities(items);
            setSelectedId(items.length > 0 ? String(items[0].id) : '');
          }
        }
      } catch (err) {
        if (!cancelled) {
          console.error('Failed to load entities for trend analysis:', err);
          setError('Failed to load courses/services list.');
        }
      } finally {
        if (!cancelled) setLoadingList(false);
      }
    }

    loadEntities();
    return () => {
      cancelled = true;
    };
  }, [entityType, isAdmin]);

  useEffect(() => {
    if (!isAdmin || !selectedId) return;
    let cancelled = false;

    async function loadTrends() {
      try {
        setLoadingTrends(true);
        setError('');
        const res = await feedbackService.getTrends(entityType, Number(selectedId));
        if (!cancelled) setTrendData(res);
      } catch (err) {
        if (!cancelled) {
          console.error('Failed to load trends:', err);
          setError('Failed to fetch semester trend analysis from server.');
        }
      } finally {
        if (!cancelled) setLoadingTrends(false);
      }
    }

    loadTrends();
    return () => {
      cancelled = true;
    };
  }, [entityType, selectedId, isAdmin]);

  if (!isAdmin) {
    return (
      <div className="trends-restricted-box">
        <div className="restricted-card">
          <div className="restricted-icon">🔒</div>
          <h2>ACCESS RESTRICTED</h2>
          <p>
            Only users with the <strong>ADMIN</strong> role can access Semester Trend Analysis.
          </p>
        </div>
      </div>
    );
  }

  const semesters = trendData?.semesters || [];
  const hasSufficientData = Boolean(trendData?.has_sufficient_data);
  const totalFeedbacks = semesters.reduce((acc, s) => acc + s.total_feedbacks, 0);

  let positiveDelta = null;
  if (hasSufficientData && semesters.length >= 2) {
    const prev = semesters[semesters.length - 2].positive_percentage;
    const curr = semesters[semesters.length - 1].positive_percentage;
    if (prev != null && curr != null) {
      positiveDelta = Math.round((curr - prev) * 10) / 10;
    }
  }

  return (
    <div className="admin-trends-container">
      <div className="trends-header">
        <div className="trends-subtitle">
          SPRINT 6 · TREND ANALYSIS OVER TIME
        </div>
        <p className="trends-description">
          Track how student sentiment and AI-detected topic frequencies evolve across university semesters
          (Fall: Sep 1 – Jan 19, Spring: Jan 20 – Jun 30, Summer Break: Jul 1 – Aug 31) to measure whether improvements are working.
        </p>
      </div>

      {/* Controls Bar */}
      <div className="trends-controls-bar">
        <div className="trends-tabs-group" role="tablist" aria-label="Entity category">
          <button
            type="button"
            role="tab"
            id="tab-course"
            aria-selected={entityType === 'course'}
            className="trends-tab-btn"
            onClick={() => setEntityType('course')}
          >
            COURSES
          </button>
          <button
            type="button"
            role="tab"
            id="tab-service"
            aria-selected={entityType === 'service'}
            className="trends-tab-btn"
            onClick={() => setEntityType('service')}
          >
            CAMPUS SERVICES
          </button>
        </div>

        <div className="trends-entity-selector">
          <label htmlFor="trend-entity-select">
            Select {entityType === 'course' ? 'Course' : 'Service'}:
          </label>
          <select
            id="trend-entity-select"
            className="trends-select"
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            disabled={loadingList || entities.length === 0}
          >
            {entities.length === 0 ? (
              <option value="">No {entityType}s available</option>
            ) : (
              entities.map((ent) => (
                <option key={ent.id} value={String(ent.id)}>
                  {ent.name}
                </option>
              ))
            )}
          </select>
        </div>
      </div>

      {error && <div className="trends-error-banner">{error}</div>}

      {(loadingList || loadingTrends) && (
        <div className="trends-loading-box">Loading semester trend data...</div>
      )}

      {/* Constraint: At least two semesters of data are needed to show a trend */}
      {!loadingList && !loadingTrends && trendData && !hasSufficientData && (
        <div className="trends-insufficient-card" role="status">
          <div className="insufficient-icon">📊</div>
          <h3>Not Enough Semesters to Show a Trend</h3>
          <p className="insufficient-message">
            {trendData.message || 'At least two semesters of data are needed to show a trend.'}
          </p>
          <div className="insufficient-meta">
            <span>Selected: <strong>{trendData.entity_name}</strong></span>
            <span>Semesters with data: <strong>{trendData.semester_count}</strong> / 2 required</span>
          </div>
          {semesters.length === 1 && (
            <div className="single-semester-note">
              Current single-semester snapshot: <strong>{semesters[0].semester_code}</strong> ({semesters[0].total_feedbacks} feedback{semesters[0].total_feedbacks === 1 ? '' : 's'})
            </div>
          )}
        </div>
      )}

      {/* Charts & Summary Table when >= 2 semesters exist */}
      {!loadingList && !loadingTrends && trendData && hasSufficientData && (
        <>
          <div className="trends-kpi-grid">
            <div className="trend-kpi-card">
              <div className="kpi-label">SELECTED {entityType.toUpperCase()}</div>
              <div className="kpi-value small-text">{trendData.entity_name}</div>
              <div className="kpi-hint">{trendData.semester_count} semesters tracked</div>
            </div>
            <div className="trend-kpi-card">
              <div className="kpi-label">TOTAL FEEDBACKS</div>
              <div className="kpi-value">{totalFeedbacks}</div>
              <div className="kpi-hint">Across {trendData.semester_count} semesters</div>
            </div>
            <div className="trend-kpi-card">
              <div className="kpi-label">LATEST POSITIVE SHIFT</div>
              <div className={`kpi-value ${positiveDelta == null ? '' : positiveDelta >= 0 ? 'pos-text' : 'neg-text'}`}>
                {positiveDelta == null ? 'N/A' : `${positiveDelta >= 0 ? '+' : ''}${positiveDelta}%`}
              </div>
              <div className="kpi-hint">
                {semesters[semesters.length - 2].semester_code} → {semesters[semesters.length - 1].semester_code}
              </div>
            </div>
            <div className="trend-kpi-card">
              <div className="kpi-label">TOP RECURRING TOPIC</div>
              <div className="kpi-value small-text">{trendData.all_topics[0] || 'None'}</div>
              <div className="kpi-hint">{trendData.all_topics.length} distinct topics detected</div>
            </div>
          </div>

          <div className="trends-charts-grid">
            <SentimentTrendChart semesters={semesters} />
            <TopicTrendChart semesters={semesters} allTopics={trendData.all_topics} />
          </div>

          <div className="trend-chart-card">
            <div
              tabIndex={0}
              role="region"
              aria-labelledby="trends-table-caption"
              className="trends-table-wrapper"
            >
              <table className="trends-summary-table">
                <caption id="trends-table-caption">
                  Semester-by-semester sentiment and topic breakdown for {trendData.entity_name}
                </caption>
                <thead>
                  <tr>
                    <th>Semester</th>
                    <th>Period</th>
                    <th>Feedbacks</th>
                    <th>Positive</th>
                    <th>Neutral</th>
                    <th>Negative</th>
                    <th>Top Topics</th>
                  </tr>
                </thead>
                <tbody>
                  {semesters.map((sem) => (
                    <tr key={sem.semester_code}>
                      <th>{sem.semester_code}</th>
                      <td>{sem.period}</td>
                      <td>{sem.total_feedbacks} ({sem.analyzed_feedbacks} analyzed)</td>
                      <td className="pos-text">
                        {sem.positive_percentage != null ? `${sem.positive_percentage}% (${sem.positive_count})` : '—'}
                      </td>
                      <td className="neu-text">
                        {sem.neutral_percentage != null ? `${sem.neutral_percentage}% (${sem.neutral_count})` : '—'}
                      </td>
                      <td className="neg-text">
                        {sem.negative_percentage != null ? `${sem.negative_percentage}% (${sem.negative_count})` : '—'}
                      </td>
                      <td>
                        {sem.topics.length === 0
                          ? 'None'
                          : sem.topics.map((t) => `${t.topic_name} (${t.count})`).join(', ')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

export default AdminTrendsPage;
