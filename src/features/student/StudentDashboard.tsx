import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Activity,
  Bell,
  Calendar,
  CheckCircle2,
  Clock,
  FilePlus2,
  Mail,
  Sparkles,
  UserCheck,
} from 'lucide-react';
import { api } from '@/services/api';
import { PageHeader, StatCard, StatusBadge, LoadingState, ErrorState, Badge } from '@/components/common/UI';

export function StudentDashboard() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['student-dashboard'],
    queryFn: () => api.get('/students/me/dashboard'),
  });

  const { data: notifData } = useQuery({
    queryKey: ['notifications-badge'],
    queryFn: () => api.get<{ unread_count: number }>('/notifications'),
    refetchInterval: 30000,
  });
  const unreadCount = notifData?.unread_count || 0;

  if (isLoading) return <LoadingState label="Loading your dashboard..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  const { profile, stats, upcoming_events } = data;
  const recentActivities = (profile.activities || []).slice(0, 5);

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${profile.full_name.split(' ')[0]}`}
        description={`${profile.register_number} • Year ${profile.academic_year}, Sec ${profile.section}`}
        actions={
          <div className="flex items-center gap-2 flex-nowrap">
            <Link
              to="/notifications"
              className="relative sti-btn-secondary"
              title="Notifications"
            >
              <Bell className="h-4 w-4 text-zinc-600" />
              <span>Notifications</span>
              {unreadCount > 0 && (
                <span className="rounded-full bg-violet-600 text-white text-[10px] font-semibold px-1.5 py-0.5 leading-none">
                  {unreadCount}
                </span>
              )}
            </Link>
            <Link to="/student/activities/new" className="sti-btn-primary whitespace-nowrap">
              <FilePlus2 className="h-4 w-4" /> Add Activity
            </Link>
          </div>
        }
      />

      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Activities" value={stats.total_activities} icon={Activity} sub="Submitted records" />
        <StatCard label="Verified Achievements" value={stats.verified_achievements} icon={CheckCircle2} accent sub="Faculty verified" />
        <StatCard label="Pending Verification" value={stats.pending_verification} icon={Clock} sub="Awaiting review" />
        <StatCard label="Registered Skills" value={stats.registered_skills} icon={Sparkles} sub={`${stats.verified_skills} verified`} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Activities */}
        <div className="lg:col-span-2 sti-card overflow-hidden">
          <div className="px-4 py-3.5 border-b border-border flex items-center justify-between">
            <h2 className="text-sm font-semibold text-zinc-100">Recent Activities</h2>
            <Link to="/student/activities" className="text-xs text-violet-400 hover:text-violet-300">
              View all
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-elevated/50 text-[11px] uppercase tracking-wider text-zinc-400">
                <tr>
                  <th className="text-left px-4 py-2.5">Activity</th>
                  <th className="text-left px-4 py-2.5">Category</th>
                  <th className="text-left px-4 py-2.5">Official Status</th>
                  <th className="text-left px-4 py-2.5">AI Check</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {recentActivities.map((a: any) => (
                  <tr key={a.id} className="hover:bg-elevated/40">
                    <td className="px-4 py-3">
                      <div className="font-medium text-zinc-100">{a.title}</div>
                      <div className="text-xs text-zinc-500">{a.achievement} • {a.event_date}</div>
                    </td>
                    <td className="px-4 py-3">
                      <Badge>{a.subcategory}</Badge>
                    </td>
                    <td className="px-4 py-3"><StatusBadge status={a.official_status} /></td>
                    <td className="px-4 py-3"><StatusBadge status={a.ai_status} /></td>
                  </tr>
                ))}
                {recentActivities.length === 0 && (
                  <tr>
                    <td colSpan={4} className="px-4 py-8 text-center text-xs text-zinc-500">
                      No activities submitted yet. Click "Add Activity" to get started.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Upcoming Events + Invitations */}
        <div className="space-y-4">
          <div className="sti-card p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-zinc-100 flex items-center gap-2">
                <Calendar className="h-4 w-4 text-violet-400" /> Upcoming Events
              </h2>
              <Link to="/student/events" className="text-xs text-violet-400 hover:text-violet-300">
                Browse
              </Link>
            </div>
            <div className="space-y-2.5">
              {(upcoming_events || []).map((ev: any) => (
                <div key={ev.id} className="rounded-lg border border-border bg-elevated/40 p-3">
                  <div className="text-xs font-medium text-zinc-100">{ev.title}</div>
                  <div className="flex items-center justify-between mt-1.5 text-[11px] text-zinc-500">
                    <span>{ev.subcategory}</span>
                    <span>{ev.event_date}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="sti-card p-4 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="h-9 w-9 rounded-lg bg-violet-500/15 border border-violet-500/30 flex items-center justify-center text-violet-300">
                <Mail className="h-4 w-4" />
              </div>
              <div>
                <div className="text-xs font-medium text-zinc-100">Pending Invitations</div>
                <div className="text-[11px] text-zinc-500">{stats.pending_invitations} waiting response</div>
              </div>
            </div>
            <Link to="/student/invitations" className="sti-btn-secondary text-xs py-1.5">
              Open
            </Link>
          </div>
          <div className="sti-card p-4 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="h-9 w-9 rounded-lg bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center text-emerald-300">
                <UserCheck className="h-4 w-4" />
              </div>
              <div>
                <div className="text-xs font-medium text-zinc-100">Allocated Events</div>
                <div className="text-[11px] text-zinc-500">{stats.allocated_events} confirmed selections</div>
              </div>
            </div>
            <Link to="/student/history" className="sti-btn-secondary text-xs py-1.5">
              History
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
