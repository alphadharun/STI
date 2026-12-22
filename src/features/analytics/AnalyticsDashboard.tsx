import React from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  CartesianGrid,
} from 'recharts';
import { Activity, Award, Calendar, CheckCircle2, Clock, Download, UserCheck, Users } from 'lucide-react';
import { API_BASE, api, getStoredToken } from '@/services/api';
import { PageHeader, StatCard, LoadingState, ErrorState } from '@/components/common/UI';

const COLORS = ['#7C3AED', '#0EA5E9', '#10B981', '#F59E0B', '#EF4444'];

export function AnalyticsDashboard({
  title = 'Dashboard Overview',
  description = 'Real-time database statistics across students, verifications, events, and allocations.',
  isAdmin = false,
}: {
  title?: string;
  description?: string;
  isAdmin?: boolean;
}) {
  const { data, isLoading, error } = useQuery({
    queryKey: ['analytics-overview'],
    queryFn: () => api.get('/analytics/overview'),
  });

  if (isLoading) return <LoadingState label="Loading analytics from database..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  const { kpis, charts } = data;

  const handleExportCsv = async (kind: 'activities' | 'allocations' = 'activities') => {
    const token = getStoredToken();
    const res = await fetch(`${API_BASE}/analytics/export/${kind}.csv`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `sti_${kind}_report.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title={title}
        description={description}
        actions={
          <div className="flex items-center gap-2">
            <button onClick={() => handleExportCsv('activities')} className="sti-btn-secondary text-xs">
              <Download className="h-4 w-4" /> Activities CSV
            </button>
            <button onClick={() => handleExportCsv('allocations')} className="sti-btn-secondary text-xs">
              <Download className="h-4 w-4" /> Allocations CSV
            </button>
          </div>
        }
      />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Students" value={kpis.total_students} icon={Users} sub="Information Technology" />
        <StatCard label="Pending Verifications" value={kpis.pending_verifications} icon={Clock} sub="Awaiting review" />
        <StatCard label="Verified Activities" value={kpis.verified_activities} icon={CheckCircle2} accent sub={`of ${kpis.total_activities} total`} />
        <StatCard
          label={isAdmin ? 'Total Faculty' : 'Allocated Students'}
          value={isAdmin ? kpis.total_faculty : kpis.allocated_students}
          icon={isAdmin ? Award : UserCheck}
          sub={`${kpis.active_events} active events`}
        />
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Events" value={kpis.total_events} icon={Calendar} />
        <StatCard label="Active Events" value={kpis.active_events} icon={Activity} />
        <StatCard label="Rejected Submissions" value={kpis.rejected_activities} icon={Clock} />
        <StatCard label="Total Activities" value={kpis.total_activities} icon={CheckCircle2} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="sti-card p-5">
          <h3 className="text-sm font-semibold text-zinc-100 mb-4">Verification Status Breakdown</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.verification_breakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4E4E7" />
                <XAxis dataKey="status" stroke="#71717A" fontSize={11} interval={0} tickFormatter={(v: string) => v.length > 14 ? `${v.slice(0, 12)}…` : v} />
                <YAxis stroke="#71717A" fontSize={12} allowDecimals={false} />
                <Tooltip cursor={{ fill: 'rgba(124, 58, 237, 0.08)' }} contentStyle={{ backgroundColor: '#FFFFFF', border: '1px solid #E4E4E7', borderRadius: 8, color: '#09090B' }} />
                <Bar dataKey="count" name="Activities" fill="#7C3AED" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="sti-card p-5">
          <h3 className="text-sm font-semibold text-zinc-100 mb-4">Technical vs Non-Technical Activities</h3>
          <div className="h-64 flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={charts.category_split} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={55} outerRadius={85} paddingAngle={4}>
                  {charts.category_split.map((_: any, i: number) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', border: '1px solid #E4E4E7', borderRadius: 8, color: '#09090B' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="flex justify-center gap-6 text-xs text-zinc-400">
            {charts.category_split.map((entry: any, i: number) => (
              <div key={entry.name} className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: COLORS[i % COLORS.length] }} />
                <span>{entry.name}: {entry.value}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="sti-card p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-zinc-100 mb-4">Top Registered Skills Across Students</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.top_skills} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4E4E7" />
                <XAxis type="number" stroke="#71717A" fontSize={12} />
                <YAxis type="category" dataKey="skill" stroke="#52525B" fontSize={12} width={130} />
                <Tooltip cursor={{ fill: 'rgba(124, 58, 237, 0.08)' }} contentStyle={{ backgroundColor: '#FFFFFF', border: '1px solid #E4E4E7', borderRadius: 8, color: '#09090B' }} />
                <Bar dataKey="count" name="Students" fill="#7C3AED" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
