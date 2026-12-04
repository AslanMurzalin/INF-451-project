import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import ProtectedRoute from './components/ProtectedRoute';
import MainLayout from './layouts/MainLayout';
import LoginPage from './pages/LoginPage';
import MyCoursesPage from './pages/MyCoursesPage';
import GiveFeedbackPage from './pages/GiveFeedbackPage';
import ViewFeedbackPage from './pages/ViewFeedbackPage';
import SurveysListPage from './pages/SurveysListPage';
import ServicesListPage from './pages/ServicesListPage';
import SettingsPage from './pages/SettingsPage';
import AdminHomePage from './pages/admin/AdminHomePage';
import AdminFeedbacksPage from './pages/admin/AdminFeedbacksPage';
import AdminSurveyResultsPage from './pages/admin/AdminSurveyResultsPage';
import AdminSourcesPage from './pages/admin/AdminSourcesPage';
import AdminCoursesServicesPage from './pages/admin/AdminCoursesServicesPage';
import AdminSentimentBreakdownPage from './pages/admin/AdminSentimentBreakdownPage';
import AdminTopicsPage from './pages/admin/AdminTopicsPage';
import AdminTrendsPage from './pages/admin/AdminTrendsPage';
import AdminDashboardPage from './pages/admin/AdminDashboardPage';
import CourseEnrollmentsPage from './pages/admin/CourseEnrollmentsPage';

function RootRedirect() {
  const { user, isAuthenticated, loading } = useAuth();
  if (loading) return null;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  if (user?.role === 'admin') return <Navigate to="/admin" replace />;
  if (user?.role === 'lecturer') return <Navigate to="/lecturer" replace />;
  return <Navigate to="/courses" replace />;
}

export function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <Router>
          <Routes>
            {/* Public login route */}
            <Route path="/login" element={<LoginPage />} />

            {/* Protected routes wrapped in MainLayout */}
            <Route
              element={
                <ProtectedRoute>
                  <MainLayout />
                </ProtectedRoute>
              }
            >
              {/* Student routes */}
              <Route path="/courses" element={<MyCoursesPage />} />
              <Route path="/feedback" element={<GiveFeedbackPage />} />
              <Route path="/feedback/view" element={<ViewFeedbackPage />} />
              <Route path="/surveys" element={<SurveysListPage />} />
              <Route path="/services" element={<ServicesListPage />} />
              <Route path="/settings" element={<SettingsPage />} />

              {/* Lecturer routes */}
              <Route path="/lecturer" element={<ProtectedRoute allowedRoles={['lecturer', 'admin']}><AdminHomePage /></ProtectedRoute>} />
              <Route path="/lecturer/courses" element={<ProtectedRoute allowedRoles={['lecturer', 'admin']}><AdminCoursesServicesPage coursesOnly={true} /></ProtectedRoute>} />
              <Route path="/lecturer/enrollments" element={<ProtectedRoute allowedRoles={['lecturer', 'admin']}><CourseEnrollmentsPage /></ProtectedRoute>} />
              <Route path="/lecturer/feedbacks" element={<ProtectedRoute allowedRoles={['lecturer', 'admin']}><AdminFeedbacksPage /></ProtectedRoute>} />
              <Route path="/lecturer/surveys" element={<ProtectedRoute allowedRoles={['lecturer', 'admin']}><AdminSurveyResultsPage /></ProtectedRoute>} />
              <Route path="/lecturer/topics" element={<ProtectedRoute allowedRoles={['lecturer', 'admin']}><AdminTopicsPage /></ProtectedRoute>} />
              <Route path="/lecturer/settings" element={<ProtectedRoute allowedRoles={['lecturer', 'admin']}><SettingsPage /></ProtectedRoute>} />

              {/* Admin routes */}
              <Route path="/admin" element={<ProtectedRoute allowedRoles={['admin']}><AdminHomePage /></ProtectedRoute>} />
              <Route path="/admin/dashboard" element={<ProtectedRoute allowedRoles={['admin']}><AdminDashboardPage /></ProtectedRoute>} />
              <Route path="/admin/feedbacks" element={<ProtectedRoute allowedRoles={['admin']}><AdminFeedbacksPage /></ProtectedRoute>} />
              <Route path="/admin/surveys-results" element={<ProtectedRoute allowedRoles={['admin']}><AdminSurveyResultsPage /></ProtectedRoute>} />
              <Route path="/admin/sentiment-breakdown" element={<ProtectedRoute allowedRoles={['admin']}><AdminSentimentBreakdownPage /></ProtectedRoute>} />
              <Route path="/admin/topics" element={<ProtectedRoute allowedRoles={['admin']}><AdminTopicsPage /></ProtectedRoute>} />
              <Route path="/admin/trends" element={<ProtectedRoute allowedRoles={['admin']}><AdminTrendsPage /></ProtectedRoute>} />
              <Route path="/admin/sources" element={<ProtectedRoute allowedRoles={['admin']}><AdminSourcesPage /></ProtectedRoute>} />
              <Route path="/admin/courses-services" element={<ProtectedRoute allowedRoles={['admin']}><AdminCoursesServicesPage /></ProtectedRoute>} />
              <Route path="/admin/enrollments" element={<ProtectedRoute allowedRoles={['admin']}><CourseEnrollmentsPage /></ProtectedRoute>} />
              <Route path="/admin/settings" element={<ProtectedRoute allowedRoles={['admin']}><SettingsPage /></ProtectedRoute>} />
            </Route>

            {/* Dynamic root redirect */}
            <Route path="/" element={<RootRedirect />} />
            <Route path="*" element={<RootRedirect />} />
          </Routes>
        </Router>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
