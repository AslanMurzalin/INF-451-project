import React from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import Header from '../components/Header';
import Sidebar from '../components/Sidebar';
import './MainLayout.css';

export function MainLayout() {
  const location = useLocation();

  const getPageTitle = (pathname) => {
    // Lecturer paths
    if (pathname.includes('/lecturer/courses')) return 'COURSES & AI SUMMARIES';
    if (pathname.includes('/lecturer/enrollments')) return 'ENROLLMENTS';
    if (pathname.includes('/lecturer/feedbacks')) return 'FEEDBACKS';
    if (pathname.includes('/lecturer/surveys')) return 'SURVEYS';
    if (pathname.includes('/lecturer/topics')) return 'TOPICS';
    if (pathname.includes('/lecturer/settings')) return 'SETTINGS';
    if (pathname === '/lecturer' || pathname === '/lecturer/') return '';

    // Admin paths
    if (pathname.includes('/admin/feedbacks')) return 'FEEDBACKS';
    if (pathname.includes('/admin/surveys-results')) return 'SURVEYS';
    if (pathname.includes('/admin/sentiment-breakdown')) return 'SENTIMENT BREAKDOWN';
    if (pathname.includes('/admin/topics')) return 'TOPICS';
    if (pathname.includes('/admin/sources')) return 'SOURCES';
    if (pathname.includes('/admin/courses-services')) return 'COURSES & SERVICES';
    if (pathname.includes('/admin/enrollments')) return 'ENROLLMENTS';
    if (pathname.includes('/admin/settings')) return 'SETTINGS';
    if (pathname === '/admin' || pathname === '/admin/') return '';

    // Student paths
    if (pathname.includes('/feedback/view')) return 'MY FEEDBACK';
    if (pathname.includes('/feedback')) return 'NEW FEEDBACK';
    if (pathname.includes('/surveys')) return 'SURVEYS';
    if (pathname.includes('/services')) return 'SERVICES';
    if (pathname.includes('/courses')) return 'COURSES';
    if (pathname.includes('/settings')) return 'SETTINGS';

    return '';
  };

  const title = getPageTitle(location.pathname);

  return (
    <div className="sis-main-layout">
      <Header title={title} />
      <div className="sis-layout-body">
        <Sidebar />
        <main className="sis-layout-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default MainLayout;
