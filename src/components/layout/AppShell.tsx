import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Activity,
  ArrowLeft,
  Award,
  BarChart3,
  Bell,
  Building2,
  Calendar,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Cpu,
  FilePlus2,
  FolderKanban,
  GitCompare,
  History,
  LayoutDashboard,
  LogOut,
  Mail,
  Menu,
  ShieldCheck,
  Sliders,
  Sparkles,
  User,
  UserCheck,
  Users,
  X,
  ClipboardCheck,
  Layers,
} from 'lucide-react';
import { clsx } from 'clsx';
import { useAuthStore } from '@/store/authStore';
import { api } from '@/services/api';

interface NavItem {
  label: string;
  to: string;
  icon: React.ComponentType<{ className?: string }>;
}

const STUDENT_NAV: NavItem[] = [
  { label: 'Dashboard', to: '/student/dashboard', icon: LayoutDashboard },
  { label: 'My Skills', to: '/student/skills', icon: Sparkles },
  { label: 'My Activities', to: '/student/activities', icon: Activity },
  { label: 'Event Opportunities', to: '/student/events', icon: Calendar },
  { label: 'Event Invitations', to: '/student/invitations', icon: Mail },
  { label: 'History', to: '/student/history', icon: History },
];

const FACULTY_NAV: NavItem[] = [
  { label: 'Dashboard', to: '/faculty/dashboard', icon: LayoutDashboard },
  { label: 'Student Directory', to: '/faculty/students', icon: Users },
  { label: 'Verification', to: '/faculty/verification', icon: CheckCircle2 },
  { label: 'Event Management', to: '/faculty/events', icon: Calendar },
  { label: 'AI Student Matching', to: '/faculty/matching', icon: Cpu },
  { label: 'Team Formation', to: '/faculty/teams', icon: Layers },
  { label: 'Event Allocation', to: '/faculty/allocations', icon: UserCheck },
];

const ADMIN_NAV: NavItem[] = [
  { label: 'Dashboard', to: '/admin/dashboard', icon: LayoutDashboard },
  { label: 'User Management', to: '/admin/users', icon: Users },
  { label: 'Departments & Academic', to: '/admin/departments', icon: Building2 },
  { label: 'Categories', to: '/admin/categories', icon: Layers },
  { label: 'AI Configuration', to: '/admin/ai-config', icon: Sliders },
  { label: 'Audit Logs', to: '/admin/audit-logs', icon: ShieldCheck },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuthStore();
  const location = useLocation();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems =
    user?.role === 'STUDENT'
      ? STUDENT_NAV
      : user?.role === 'FACULTY'
      ? FACULTY_NAV
      : ADMIN_NAV;

  const { data: notifData } = useQuery({
    queryKey: ['notifications-badge'],
    queryFn: () => api.get<{ unread_count: number }>('/notifications'),
    refetchInterval: 30000,
    enabled: !!user,
  });

  const unreadCount = notifData?.unread_count || 0;

  const currentLabel =
    location.pathname === '/notifications'
      ? 'Notifications'
      : location.pathname === '/student/activities/new'
      ? 'Add Activity'
      : location.pathname === '/student/verification'
      ? 'Verification Status'
      : (navItems.find((n) => location.pathname === n.to) || navItems[0])?.label;

  const dashboardHome = `/${(user?.role || 'student').toLowerCase()}/dashboard`;
  const isDashboardHome = location.pathname === dashboardHome;

  const handleBack = () => {
    if (window.history.length > 1) {
      navigate(-1);
    } else {
      navigate(dashboardHome);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const sidebarContent = (
    <div className="flex flex-col h-full bg-sidebar border-r border-border">
      {/* Brand */}
      <div className="h-14 px-3.5 flex items-center justify-between border-b border-border">
        <Link to={`/${user?.role.toLowerCase()}/dashboard`} className="flex items-center gap-2.5 overflow-hidden">
          <div className="h-8 w-8 rounded-lg bg-violet-600 flex items-center justify-center shrink-0">
            <Sparkles className="h-4 w-4 text-white" />
          </div>
          {!collapsed && (
            <div className="leading-tight truncate">
              <div className="text-sm font-semibold tracking-tight text-zinc-50">STI Platform</div>
              <div className="text-[10px] text-zinc-500 uppercase tracking-wider">{user?.role} Portal</div>
            </div>
          )}
        </Link>
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="hidden lg:flex h-6 w-6 items-center justify-center rounded-md text-zinc-500 hover:text-zinc-200 hover:bg-elevated"
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronLeft className="h-3.5 w-3.5" />}
        </button>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden h-7 w-7 flex items-center justify-center rounded-md text-zinc-400 hover:text-zinc-100"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto px-2 py-3 space-y-0.5">
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = location.pathname === item.to;
          return (
            <Link
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              title={collapsed ? item.label : undefined}
              className={clsx(
                'flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-[13px] font-medium transition-colors',
                active
                  ? 'bg-violet-600/15 text-violet-300 border border-violet-500/25'
                  : 'text-zinc-400 hover:text-zinc-100 hover:bg-elevated border border-transparent'
              )}
            >
              <Icon className="h-4 w-4 shrink-0" />
              {!collapsed && <span className="truncate flex-1">{item.label}</span>}
            </Link>
          );
        })}
      </nav>

      {/* User Footer */}
      <div className="p-2.5 border-t border-border">
        {user?.role === 'STUDENT' ? (
          <Link
            to="/student/profile"
            onClick={() => setMobileOpen(false)}
            title="Open My Profile"
            className={clsx(
              'flex items-center gap-2.5 px-2 py-2 rounded-lg bg-elevated/60 hover:bg-violet-500/10 border border-transparent hover:border-violet-500/25 transition-colors cursor-pointer',
              collapsed && 'justify-center'
            )}
          >
            <div className="h-7 w-7 rounded-full bg-violet-600/25 border border-violet-500/30 flex items-center justify-center text-xs font-semibold text-violet-200 shrink-0">
              {(user?.full_name || 'U').charAt(0)}
            </div>
            {!collapsed && (
              <div className="min-w-0 flex-1">
                <div className="text-xs font-medium text-zinc-100 truncate">{user?.full_name}</div>
                <div className="text-[11px] text-zinc-500 truncate">{user?.email}</div>
              </div>
            )}
          </Link>
        ) : (
          <div className={clsx('flex items-center gap-2.5 px-2 py-2 rounded-lg bg-elevated/60', collapsed && 'justify-center')}>
            <div className="h-7 w-7 rounded-full bg-violet-600/25 border border-violet-500/30 flex items-center justify-center text-xs font-semibold text-violet-200 shrink-0">
              {(user?.full_name || 'U').charAt(0)}
            </div>
            {!collapsed && (
              <div className="min-w-0 flex-1">
                <div className="text-xs font-medium text-zinc-100 truncate">{user?.full_name}</div>
                <div className="text-[11px] text-zinc-500 truncate">{user?.email}</div>
              </div>
            )}
          </div>
        )}
        <button
          onClick={handleLogout}
          className={clsx(
            'mt-1.5 w-full flex items-center gap-2 px-2.5 py-1.5 rounded-lg text-xs text-zinc-400 hover:text-red-300 hover:bg-red-500/10 transition-colors',
            collapsed && 'justify-center'
          )}
        >
          <LogOut className="h-3.5 w-3.5" />
          {!collapsed && <span>Sign out</span>}
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-canvas text-zinc-100">
      {/* Desktop sidebar */}
      <aside className={clsx('hidden lg:block shrink-0 transition-all duration-200 sticky top-0 h-screen', collapsed ? 'w-16' : 'w-60')}>
        {sidebarContent}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/70" onClick={() => setMobileOpen(false)} />
          <div className="relative w-64 h-full z-10">{sidebarContent}</div>
        </div>
      )}

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Mobile-only header */}
        <header className="lg:hidden h-14 border-b border-border bg-sidebar sticky top-0 z-30 px-4 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <button
              onClick={() => setMobileOpen(true)}
              className="h-8 w-8 flex items-center justify-center rounded-lg border border-border text-zinc-700 hover:bg-elevated"
            >
              <Menu className="h-4 w-4" />
            </button>
            <span className="text-sm font-semibold text-zinc-900">STI Platform</span>
          </div>
          <Link
            to="/notifications"
            className="relative h-8 w-8 rounded-lg border border-border bg-elevated/60 hover:bg-elevated flex items-center justify-center text-zinc-700"
            title="Notifications"
          >
            <Bell className="h-4 w-4" />
            {unreadCount > 0 && (
              <span className="absolute -top-1 -right-1 h-4 min-w-[16px] rounded-full bg-violet-600 text-[10px] font-semibold text-white flex items-center justify-center px-1">
                {unreadCount}
              </span>
            )}
          </Link>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-[1440px] w-full mx-auto">
          {!isDashboardHome && (
            <button
              onClick={handleBack}
              className="mb-3 inline-flex items-center gap-1.5 text-xs font-medium text-zinc-500 hover:text-zinc-900 transition-colors"
              title="Go back"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back
            </button>
          )}
          {children}
        </main>
      </div>
    </div>
  );
}
