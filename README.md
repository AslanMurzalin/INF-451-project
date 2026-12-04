# AI-Enhanced Student Feedback Analysis System
## Sprint 1 — Foundations (Auth & Data Sources)

A clean, modular, model-oriented FastAPI monolith implementing Sprint 1 Foundations:
- **US1.1 — Student/Staff Login**: User authentication (JWT + bcrypt), university role-based access control (`student`, `lecturer`, `admin`), profile & password management.
- **US1.2 — Admin Configures Feedback Sources**: Feedback source types (`course_evaluation`, `survey`, `service_review`), survey management with active/upcoming/past windows, source configuration overview.
- **US1.3 — Admin Manages Courses/Services**: Department CRUD, Course management linking to lecturers and departments, and Campus Services with categories.

---

### Tech Stack
- **Framework**: FastAPI (v0.115+)
- **ORM & Migrations**: SQLAlchemy (v2.0+) & Alembic
- **Validation**: Pydantic v2
- **Security**: PyJWT & bcrypt
- **Rate Limiting**: SlowAPI
- **Testing**: pytest & HTTPX

---

### File Structure (Model-Oriented)

```
├── app/
│   ├── core/
│   │   ├── config.py           # Application settings (Pydantic BaseSettings)
│   │   ├── database.py         # SQLAlchemy engine, session, Base, get_db
│   │   ├── security.py         # Bcrypt password hashing & PyJWT tokens
│   │   ├── rate_limiter.py     # SlowAPI limiter instance
│   │   └── dependencies.py     # Auth dependencies & RBAC RoleChecker
│   ├── models/                 # Complete ERD models
│   │   ├── enums.py            # UserRole, FeedbackSourceType, SentimentLabel, etc.
│   │   ├── department.py       # Department model
│   │   ├── user.py             # User model
│   │   ├── course.py           # Course model
│   │   ├── service.py          # Campus Service model
│   │   ├── survey.py           # Survey model
│   │   ├── feedback.py         # Feedback model
│   │   ├── ai_analysis.py      # AIAnalysis model
│   │   ├── topic.py            # Topic & FeedbackTopic models
│   │   ├── trend_snapshot.py   # TrendSnapshot model
│   │   ├── alert.py            # Alert model
│   │   └── report.py           # Report model
│   ├── schemas/                # Pydantic schemas (DTOs)
│   ├── crud/                   # Repository / CRUD layer
│   └── api/
│       └── v1/
│           ├── api_router.py
│           └── endpoints/      # 27 RESTful endpoints
│               ├── auth.py
│               ├── users.py
│               ├── departments.py
│               ├── courses.py
│               ├── services.py
│               ├── surveys.py
│               └── feedback_sources.py
├── alembic/                    # Database migrations
├── alembic.ini
├── requirements.txt
├── seed.py                     # Initial database seeding script
├── test_main.http              # HTTP Client requests for testing
└── tests/                      # Automated test suite (30 passing tests)
```

---

### Getting Started

1. **Activate Virtual Environment**:
   ```powershell
   .venv\Scripts\activate
   ```

2. **Run Database Migrations**:
   ```powershell
   alembic upgrade head
   ```

3. **Seed Database with Sample Data**:
   ```powershell
   python seed.py
   ```
   **Default Seed Accounts**:
   | Role | Email | Password |
   |---|---|---|
   | **Admin** | `admin@university.edu` | `AdminPassword123!` |
   | **Lecturer** | `alan.smith@university.edu` | `LecturerPassword123!` |
   | **Lecturer** | `sarah.connor@university.edu` | `LecturerPassword123!` |
   | **Student** | `alice.student@university.edu` | `StudentPassword123!` |
   | **Student** | `bob.student@university.edu` | `StudentPassword123!` |

4. **Start Development Server**:
   ```powershell
   uvicorn main:app --reload
   ```
   - Interactive Swagger API Documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
   - ReDoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

5. **Run Automated Tests**:
   ```powershell
   pytest tests/ -v
   ```


---

## Sprint 2 — Frontend Foundation, Feedback Submission & Survey Workflows

### Features Implemented
- **React + Vite Frontend Application (`frontend/`)**:
  - Role-based routing and protected views (`ProtectedRoute`, `MainLayout`, `Sidebar`, `Header`) with Light/Dark theme switching (`ThemeContext`).
  - **Student Feedback Submission (`GiveFeedbackPage` — `/feedback`)**: Submit course evaluations, campus service reviews, and survey responses with star ratings, dropdown (`slidedown`) criteria, text comments, and anonymous submission toggle.
  - **Feedback History & Portals**: Student feedback history (`ViewFeedbackPage` — `/feedback/view`), enrolled courses (`MyCoursesPage` — `/courses`), active surveys (`SurveysListPage` — `/surveys`), campus services (`ServicesListPage` — `/services`), and user settings (`SettingsPage` — `/settings`).
  - **Admin & Source Management UI**: Feedback source configuration (`AdminSourcesPage` — `/admin/sources`), incoming feedback list (`AdminFeedbacksPage` — `/admin/feedbacks`), survey results (`AdminSurveyResultsPage` — `/admin/surveys-results`), and admin dashboard (`AdminDashboardPage` — `/admin/dashboard`).

---

## Sprint 3 — Role-Based Workflows, Advanced Filtering & Moderation

### Features Implemented
- **Lecturer Role Integration**:
  - Added Lecturer login support (`LoginPage`), role-based navigation/redirects (`App.jsx`, `Sidebar.jsx`), and `"My Courses Only"` quick filter toggle in the feedback moderation view.
- **Advanced Multi-Criteria Filtering (`AdminFeedbacksPage`)**:
  - Filter feedback entries by source type, academic department (`departmentsService`), rating, lecturer, moderation status, and search query.
  - Date range filtering with presets (`Last 7 Days`, `Last 30 Days`, `Semester`) and custom `From` / `To` date selection (`parseFeedbackDate`).
  - Automatic metadata enrichment on submission (`department`, `lecturerName`) in `GiveFeedbackPage`.

---

## Sprint 4 — Sentiment Analysis

### Features Implemented
- **US4.1 — Automatic Sentiment Scoring**:
  - Rule-based & heuristic AI sentiment analysis engine (`app/services/sentiment_analyzer.py`) evaluating text content and ratings.
  - Automatic classification into `POSITIVE`, `NEUTRAL`, or `NEGATIVE` with confidence scoring (0.0 – 1.0).
  - Non-blocking submission: feedback submissions store an initial `PENDING` analysis status (`"Sentiment pending"`) so student submission is never blocked, followed by automatic asynchronous scoring.
  - Sentiment badges displayed next to each entry in feedback repository lists for lecturers and administrators with confidence metrics.
  - Filter by sentiment status (`POSITIVE`, `NEUTRAL`, `NEGATIVE`, `PENDING`) in the moderation repository.

- **US4.2 — Sentiment Breakdown by Category**:
  - Aggregation endpoint `GET /api/v1/analytics/sentiment-breakdown?category_type={course|service|survey}` protected by Admin role check (`require_admin`).
  - Interactive Admin Sentiment Breakdown page (`/admin/sentiment-breakdown`) featuring category switch tabs (`Courses`, `Campus Services`, `Ad-hoc Surveys`).
  - Stacked sentiment distribution charts showing positive, neutral, and negative shares side-by-side.
  - Comprehensive satisfaction benchmark matrix table with health status indicators (`EXCELLENT`, `SATISFACTORY`, `ATTENTION NEEDED`).
  - Strict calculation rule: Percentages are calculated only from entries with completed sentiment scoring (pending submissions are excluded from percentage denominator).
  - Category empty-state handling: Items with no feedback data display a `"No data"` badge without percentages or errors.

### Sprint 4 Endpoints
| Method | Endpoint | Description | Access |
|---|---|---|---|
| `POST` | `/api/v1/feedbacks` | Submit student/staff feedback & trigger AI sentiment scoring | Authenticated |
| `GET` | `/api/v1/feedbacks` | List feedback entries with sentiment labels and filter parameters | Lecturer, Admin |
| `GET` | `/api/v1/feedbacks/{id}` | Retrieve single feedback entry with detailed AI analysis | Authenticated |
| `POST` | `/api/v1/feedbacks/{id}/analyze` | Trigger or re-run AI sentiment scoring | Lecturer, Admin |
| `GET` | `/api/v1/analytics/sentiment-breakdown` | Category sentiment breakdown and satisfaction percentages | Admin Only |

---

## Sprint 5 — Topic Detection & Summarization

### Features Implemented
- **US5.1 — Topic Detection**:
  - Rule-based & heuristic AI Topic Detection engine (`app/services/topic_detector.py`) analyzing feedback text into recurring themes and common problems (e.g. `"Grading Delays"`, `"Cafeteria Hygiene & Food Quality"`, `"Teaching Quality & Lecture Clarity"`, `"Practical Labs & Hands-on Exercises"`, `"Campus Wi-Fi & IT Support"`).
  - Automated topic association on feedback creation: feedback submissions automatically detect themes and link to `topics` and `feedback_topics` with relevance scoring.
  - Strict recurrence constraint: In accordance with US5.1 specifications, topics are displayed only if they appear in more than one feedback entry (`min_count >= 2`).
  - Staff & Admin Topic Management Dashboard (`/admin/topics`): Overview KPI cards, recurring problem highlights, occurrence threshold filter, and drill-down modal showing all associated student feedback entries.
  - Re-indexing capability to re-run AI topic detection across all stored feedback entries.

- **US5.2 — AI-Generated Course Feedback Summary**:
  - AI-Powered Course Feedback Summarization engine (`app/services/course_summarizer.py`).
  - Generates an executive overview, synthesizes main positive points (strengths commended by students), and highlights main problem areas (delays, pacing, workload).
  - Strict course scoping: The summary is generated exclusively from the feedback belonging to the selected course without cross-contamination.
  - Course-level RBAC: Lecturers can request summaries for courses they teach; Administrators have institutional access.
  - Explicit AI labeling: All summaries are marked with `is_ai_generated: true` and prominent badges in the UI.
  - Empty state handling: Courses without feedback return HTTP 400 with the exact specification message `"Not enough feedback to summarize"`.
  - Interactive Course Summary Modal accessible directly from Course Management (`/admin/courses-services`) and Enrolled Courses (`/courses`).

### Sprint 5 Endpoints
| Method | Endpoint | Description | Access |
|---|---|---|---|
| `GET` | `/api/v1/topics` | List detected recurring topics (count > 1 per US5.1 constraint) | Lecturer, Admin |
| `GET` | `/api/v1/topics/{topic_id}` | Retrieve topic details and drill down into all related feedback entries | Lecturer, Admin |
| `POST` | `/api/v1/topics/reindex` | Trigger bulk AI topic detection across all feedback entries | Lecturer, Admin |
| `GET` | `/api/v1/courses/{course_id}/summary` | Retrieve AI-generated summary of all feedback for a course | Lecturer, Admin |
| `POST` | `/api/v1/courses/{course_id}/summarize` | Trigger or refresh AI summary for a course | Lecturer, Admin |

---

## Sprint 6 — Trend Analysis, Institution Dashboard, Enrollments & Report Export

### Features Implemented
- **Semester Trend Analysis (`app/services/trend_service.py`, `app/services/semester_manager.py`)**:
  - Aggregates sentiment and topic frequencies across university academic semesters (`Semester 1: Fall Sep 1 – Jan 19`, `Semester 2: Spring Jan 20 – Jun 30`, `Summer Break`).
  - Enforces minimum data threshold (`has_sufficient_data`, requiring at least two semesters of data to draw a trend) for courses and campus services.
  - Interactive Admin Trends page (`AdminTrendsPage` — `/admin/trends`).
- **Institution-Wide Admin Dashboard (`app/services/dashboard_service.py`)**:
  - Institution-wide sentiment summary, department-by-department comparison, top recurring topics, semester trends, and flagged problem areas across all departments (`AdminDashboardPage` — `/admin/dashboard`).
- **Course Enrollments Management (`app/crud/crud_enrollment.py`, `app/models/enrollment.py`)**:
  - M:N student-to-course enrollment linker with fast student search, single-transaction bulk enrollment, unenrollment, and `My Courses` retrieval (`CourseEnrollmentsPage` — `/admin/enrollments`, `/lecturer/enrollments`).
- **Feedback Report Export (`app/services/report_service.py`)**:
  - Export feedback reports in **PDF** (ReportLab) and **Excel (`.xlsx`)** (OpenPyXL) formats for meetings, with optional `course_id` and `source_type` filters.
  - Role-based scoping: Lecturers export feedback scoped to their own taught courses/created surveys; Admins export across all feedback.
- **Automated Tests**: Added `tests/test_trends.py`, `tests/test_institution_dashboard.py`, `tests/test_enrollments.py`, and `tests/test_report_export.py`.

### Sprint 6 Endpoints
| Method | Endpoint | Description | Access |
|---|---|---|---|
| `GET` | `/api/v1/analytics/trends` | Semester-over-semester sentiment & topic trends for a course or service | Admin Only |
| `GET` | `/api/v1/analytics/institution-dashboard` | Institution-wide sentiment, department comparison, and flagged problem areas | Admin Only |
| `GET` | `/api/v1/reports/export` | Export feedback report in `pdf` or `excel` format | Lecturer, Admin |
| `GET` | `/api/v1/enrollments/course/{course_id}` | List students enrolled in a course | Lecturer (own), Admin |
| `GET` | `/api/v1/enrollments/students/search` | Search students with enrollment status check for a course | Lecturer (own), Admin |
| `POST` | `/api/v1/enrollments/course/{course_id}/bulk` | Bulk-enroll students into a course | Lecturer (own), Admin |
| `DELETE` | `/api/v1/enrollments/course/{course_id}/student/{student_id}` | Remove a student from a course | Lecturer (own), Admin |
| `GET` | `/api/v1/enrollments/my-courses` | List courses the current user is enrolled in | Authenticated |

---

## Sprint 7 — Alerts, Deadline Reminders (FastMail) & AI Resilience

### Features Implemented
- **Admin Sentiment Drop Alerts (`app/services/alert_service.py`, `app/api/v1/endpoints/alerts.py`)**:
  - Automatically monitors sentiment polarity across courses and campus services when new feedback is analyzed.
  - Triggers `Alert` records in the database (with 24-hour deduplication) and sends HTML email notifications to all admins via `fastapi-mail` (`FastMail`) when sentiment drops sharply (`SENTIMENT_DROP_THRESHOLD`).
- **Student Survey Deadline Reminders (`app/services/reminder_service.py`, `app/models/reminder_log.py`, `app/api/v1/endpoints/notifications.py`)**:
  - Background scheduler (`lifespan` in `main.py`) and manual trigger endpoint scan active surveys approaching their deadline (`REMINDER_HOURS_BEFORE_DEADLINE`).
  - Emails target students who have not yet submitted feedback via `FastMail`, with `SurveyReminderLog` deduplication so each student is notified once per survey.
- **Email Infrastructure (`app/services/email_service.py`)**:
  - Configurable SMTP integration via `.env` (`MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_FROM`, `MAIL_SUPPRESS_SEND`) with safe `SUPPRESS_SEND` fallback when SMTP credentials are not configured.
- **AI Service Outage Resilience (`app/crud/crud_feedback.py`, `ViewFeedbackPage.jsx`, `AdminFeedbacksPage.jsx`)**:
  - Raw feedback submission and retrieval never fail if the sentiment analyzer or topic detector is down or `AI_SERVICE_ENABLED=False`.
  - Sets `ai_available: false` and `analysis.status = "failed"` while preserving `raw_text`, rating, and metadata, and displays an explicit `⚠️ AI unavailable` badge in the UI.
- **Automated Tests**: Added `tests/test_notifications_alerts.py` and `tests/test_ai_resilience.py` (`64 passed` across full suite).

### Sprint 7 Endpoints
| Method | Endpoint | Description | Access |
|---|---|---|---|
| `GET` | `/api/v1/alerts/` | List sentiment drop alerts for the current admin | Admin Only |
| `GET` | `/api/v1/alerts/unread-count` | Get count of unread alerts | Admin Only |
| `PATCH` | `/api/v1/alerts/{alert_id}/read` | Mark an alert as read | Admin Only |
| `POST` | `/api/v1/alerts/read-all` | Mark all admin alerts as read | Admin Only |
| `POST` | `/api/v1/alerts/check` | Manually scan all courses and services for sentiment drops | Admin Only |
| `POST` | `/api/v1/notifications/reminders/send` | Trigger FastMail deadline reminder emails for upcoming surveys | Lecturer, Admin |
| `GET` | `/api/v1/notifications/reminders/upcoming` | List upcoming survey deadlines and submission/reminder status | Authenticated |
