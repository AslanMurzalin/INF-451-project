import React from 'react';
import { NavLink, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { AvatarSilhouette } from '../assets/icons';
import './Sidebar.css';

export function Sidebar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const isLecturer = user?.role === 'lecturer' || (!user?.role && location.pathname.startsWith('/lecturer'));
  const isAdmin = user?.role === 'admin' || (!isLecturer && !user?.role && location.pathname.startsWith('/admin'));

  const homePath = isLecturer ? '/lecturer' : isAdmin ? '/admin' : '/courses';
  const isHomeActive = isLecturer
    ? location.pathname === '/lecturer' || location.pathname === '/lecturer/'
    : isAdmin
    ? location.pathname === '/admin' || location.pathname === '/admin/'
    : location.pathname === '/courses';

  const handleLogout = async (e) => {
    e.preventDefault();
    await logout();
    navigate('/login');
  };

  return (
    <aside className="sis-sidebar">
      {/* Home Button */}
      <NavLink
        to={homePath}
        className={`sis-sidebar-home-btn ${isHomeActive ? 'active' : ''}`}
      >
        HOME
      </NavLink>

      {/* Staff Home Avatar Icon */}
      {(isAdmin || isLecturer) && isHomeActive && (
        <div className="sis-sidebar-avatar-wrapper">
          <AvatarSilhouette size={54} color="currentColor" />
        </div>
      )}

      {/* Navigation List based on Role */}
      <nav className="sis-sidebar-nav">
        {isLecturer ? (
          <>
            <NavLink
              to="/lecturer/courses"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              COURSES
            </NavLink>

            <NavLink
              to="/lecturer/enrollments"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              ENROLLMENTS
            </NavLink>

            <NavLink
              to="/lecturer/feedbacks"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              FEEDBACKS
            </NavLink>

            <NavLink
              to="/lecturer/surveys"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              SURVEYS
            </NavLink>

            <NavLink
              to="/lecturer/topics"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              TOPICS
            </NavLink>
          </>
        ) : isAdmin ? (
          <>
            <NavLink
              to="/admin/dashboard"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              DASHBOARD
            </NavLink>

            <NavLink
              to="/admin/feedbacks"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              FEEDBACKS
            </NavLink>

            <NavLink
              to="/admin/surveys-results"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              SURVEYS
            </NavLink>

            <NavLink
              to="/admin/sentiment-breakdown"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              SENTIMENT
            </NavLink>

            <NavLink
              to="/admin/topics"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              TOPICS
            </NavLink>

            <NavLink
              to="/admin/trends"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              TRENDS
            </NavLink>

            <NavLink
              to="/admin/sources"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              SOURCES
            </NavLink>

            <NavLink
              to="/admin/courses-services"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              COURSES &amp; SERVICES
            </NavLink>

            <NavLink
              to="/admin/enrollments"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              ENROLLMENTS
            </NavLink>
          </>
        ) : (
          <>
            <NavLink
              to="/courses"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              COURSES
            </NavLink>

            <NavLink
              to="/feedback"
              end
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              NEW FEEDBACK
            </NavLink>

            <NavLink
              to="/surveys"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              SURVEYS
            </NavLink>

            <NavLink
              to="/services"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              SERVICES
            </NavLink>

            <NavLink
              to="/feedback/view"
              className={({ isActive }) => `sis-sidebar-nav-item ${isActive ? 'active' : ''}`}
            >
              MY FEEDBACK
            </NavLink>
          </>
        )}

        <button
          onClick={handleLogout}
          className="sis-sidebar-nav-item sis-sidebar-exit-btn"
          title="Log out"
        >
          EXIT
        </button>
      </nav>
    </aside>
  );
}

export default Sidebar;
