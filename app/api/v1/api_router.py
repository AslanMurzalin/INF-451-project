from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth,
    users,
    departments,
    courses,
    services,
    surveys,
    feedback_sources,
    feedbacks,
    analytics,
    topics,
    enrollments,
    reports,
    alerts,
    notifications,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication & Profile"])
api_router.include_router(users.router, prefix="/users", tags=["Users Management (Admin)"])
api_router.include_router(departments.router, prefix="/departments", tags=["Departments"])
api_router.include_router(courses.router, prefix="/courses", tags=["Courses (Data Sources)"])
api_router.include_router(services.router, prefix="/services", tags=["Campus Services (Data Sources)"])
api_router.include_router(surveys.router, prefix="/surveys", tags=["Surveys (Data Sources)"])
api_router.include_router(feedback_sources.router, prefix="/sources", tags=["Feedback Sources Configuration"])
api_router.include_router(feedbacks.router, prefix="/feedbacks", tags=["Feedback & AI Sentiment"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Sentiment Analytics & Breakdown"])
api_router.include_router(topics.router, prefix="/topics", tags=["AI Topic Detection & Drill-Down"])
api_router.include_router(enrollments.router, prefix="/enrollments", tags=["Course Enrollments (M:N Linker)"])
api_router.include_router(reports.router, prefix="/reports", tags=["Feedback Report Export (PDF & Excel)"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["Admin Sentiment Drop Alerts"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["Deadline Reminders & Email Notifications"])
