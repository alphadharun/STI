import React, { useEffect } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useAuthStore } from '@/store/authStore';
import { AppShell } from '@/components/layout/AppShell';
import { LoginPage } from '@/features/auth/LoginPage';
import { NotificationsPage } from '@/features/notifications/NotificationsPage';
import { StudentDashboard } from '@/features/student/StudentDashboard';
import { StudentProfilePage } from '@/features/student/StudentProfilePage';
import { StudentSkillsPage } from '@/features/student/StudentSkillsPage';
import { StudentActivitiesPage, AddActivityPage } from '@/features/student/StudentActivitiesPage';
import {
  StudentEventsPage,
  StudentApplicationsPage,
  StudentInvitationsPage,
  StudentHistoryPage,
} from '@/features/student/StudentEventsPage';
import { AnalyticsDashboard } from '@/features/analytics/AnalyticsDashboard';
import { FacultyStudentsPage } from '@/features/faculty/FacultyStudentsPage';
import { FacultyVerificationPage, FacultySkillVerificationPage } from '@/features/faculty/FacultyVerificationPage';
import { FacultyEventsPage } from '@/features/faculty/FacultyEventsPage';
import { FacultyMatchingPage } from '@/features/matching/FacultyMatchingPage';
import { FacultyTeamsPage, FacultyAllocationsPage, FacultyEvaluationsPage } from '@/features/faculty/FacultyTeamsPage';
import {
  AdminUsersPage,
  AdminDepartmentsPage,
  AdminCategoriesPage,
  AdminAIConfigPage,
  AdminAuditLogsPage,
} from '@/features/admin/AdminPages';
import { UserRole } from '@/services/api';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false },
  },
});

function ProtectedRoute({
  allowedRoles,
  children,
}: {
  allowedRoles?: UserRole[];
  children: React.ReactNode;
}) {
  const { user, token } = useAuthStore();
  if (!token || !user) return <Navigate to="/login" replace />;
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to={`/${user.role.toLowerCase()}/dashboard`} replace />;
  }
  return <AppShell>{children}</AppShell>;
}

function RootRedirect() {
  const { user, token } = useAuthStore();
  if (!token || !user) return <Navigate to="/login" replace />;
  return <Navigate to={`/${user.role.toLowerCase()}/dashboard`} replace />;
}

export default function App() {
  const { hydrate } = useAuthStore();
  useEffect(() => {
    hydrate();
  }, [hydrate]);

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<RootRedirect />} />

          {/* Shared */}
          <Route path="/notifications" element={<ProtectedRoute><NotificationsPage /></ProtectedRoute>} />

          {/* Student Portal */}
          <Route path="/student/dashboard" element={<ProtectedRoute allowedRoles={['STUDENT']}><StudentDashboard /></ProtectedRoute>} />
          <Route path="/student/profile" element={<ProtectedRoute allowedRoles={['STUDENT']}><StudentProfilePage /></ProtectedRoute>} />
          <Route path="/student/skills" element={<ProtectedRoute allowedRoles={['STUDENT']}><StudentSkillsPage /></ProtectedRoute>} />
          <Route path="/student/activities" element={<ProtectedRoute allowedRoles={['STUDENT']}><StudentActivitiesPage mode="activities" /></ProtectedRoute>} />
          <Route path="/student/activities/new" element={<ProtectedRoute allowedRoles={['STUDENT']}><AddActivityPage /></ProtectedRoute>} />
          <Route path="/student/verification" element={<ProtectedRoute allowedRoles={['STUDENT']}><StudentActivitiesPage mode="verification" /></ProtectedRoute>} />
          <Route path="/student/events" element={<ProtectedRoute allowedRoles={['STUDENT']}><StudentEventsPage /></ProtectedRoute>} />
          <Route path="/student/applications" element={<ProtectedRoute allowedRoles={['STUDENT']}><StudentApplicationsPage /></ProtectedRoute>} />
          <Route path="/student/invitations" element={<ProtectedRoute allowedRoles={['STUDENT']}><StudentInvitationsPage /></ProtectedRoute>} />
          <Route path="/student/history" element={<ProtectedRoute allowedRoles={['STUDENT']}><StudentHistoryPage /></ProtectedRoute>} />

          {/* Faculty Portal */}
          <Route path="/faculty/dashboard" element={<ProtectedRoute allowedRoles={['FACULTY']}><AnalyticsDashboard title="Faculty Dashboard" description="Overview of accessible students, pending verifications, active events, and allocations." /></ProtectedRoute>} />
          <Route path="/faculty/students" element={<ProtectedRoute allowedRoles={['FACULTY']}><FacultyStudentsPage /></ProtectedRoute>} />
          <Route path="/faculty/verification" element={<ProtectedRoute allowedRoles={['FACULTY']}><FacultyVerificationPage /></ProtectedRoute>} />
          <Route path="/faculty/skill-verification" element={<ProtectedRoute allowedRoles={['FACULTY']}><FacultySkillVerificationPage /></ProtectedRoute>} />
          <Route path="/faculty/events" element={<ProtectedRoute allowedRoles={['FACULTY']}><FacultyEventsPage /></ProtectedRoute>} />
          <Route path="/faculty/matching" element={<ProtectedRoute allowedRoles={['FACULTY']}><FacultyMatchingPage /></ProtectedRoute>} />
          <Route path="/faculty/compare" element={<ProtectedRoute allowedRoles={['FACULTY']}><FacultyMatchingPage compareOnly /></ProtectedRoute>} />
          <Route path="/faculty/teams" element={<ProtectedRoute allowedRoles={['FACULTY']}><FacultyTeamsPage /></ProtectedRoute>} />
          <Route path="/faculty/allocations" element={<ProtectedRoute allowedRoles={['FACULTY']}><FacultyAllocationsPage /></ProtectedRoute>} />
          <Route path="/faculty/evaluations" element={<ProtectedRoute allowedRoles={['FACULTY']}><FacultyEvaluationsPage /></ProtectedRoute>} />
          <Route path="/faculty/analytics" element={<ProtectedRoute allowedRoles={['FACULTY']}><AnalyticsDashboard title="Analytics & Reports" /></ProtectedRoute>} />

          {/* Admin Portal */}
          <Route path="/admin/dashboard" element={<ProtectedRoute allowedRoles={['ADMIN']}><AnalyticsDashboard title="Admin Dashboard" description="Institution-wide metrics across students, faculty, departments, and events." isAdmin /></ProtectedRoute>} />
          <Route path="/admin/users" element={<ProtectedRoute allowedRoles={['ADMIN']}><AdminUsersPage /></ProtectedRoute>} />
          <Route path="/admin/departments" element={<ProtectedRoute allowedRoles={['ADMIN']}><AdminDepartmentsPage /></ProtectedRoute>} />
          <Route path="/admin/categories" element={<ProtectedRoute allowedRoles={['ADMIN']}><AdminCategoriesPage /></ProtectedRoute>} />
          <Route path="/admin/ai-config" element={<ProtectedRoute allowedRoles={['ADMIN']}><AdminAIConfigPage /></ProtectedRoute>} />
          <Route path="/admin/audit-logs" element={<ProtectedRoute allowedRoles={['ADMIN']}><AdminAuditLogsPage /></ProtectedRoute>} />
          <Route path="/admin/analytics" element={<ProtectedRoute allowedRoles={['ADMIN']}><AnalyticsDashboard title="Reports & Analytics" isAdmin /></ProtectedRoute>} />

          <Route path="*" element={<RootRedirect />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
