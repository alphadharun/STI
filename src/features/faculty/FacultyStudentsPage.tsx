import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Search, X } from 'lucide-react';
import { api } from '@/services/api';
import { PageHeader, Badge, StatusBadge, LoadingState } from '@/components/common/UI';

export function FacultyStudentsPage() {
  const [search, setSearch] = useState('');
  const [year, setYear] = useState('');
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ['faculty-students', year, search],
    queryFn: () => {
      const params = new URLSearchParams();
      if (year) params.set('academic_year', year);
      if (search) params.set('search', search);
      return api.get<{ items: any[]; total: number }>(`/students?${params.toString()}`);
    },
  });

  const { data: detail } = useQuery({
    queryKey: ['student-detail', selectedId],
    queryFn: () => api.get(`/students/${selectedId}`),
    enabled: !!selectedId,
  });

  const items = data?.items || [];

  return (
    <div className="space-y-6">
      <PageHeader title="Student Directory" description="Search and inspect verified Information Technology student profiles, skills, and competition history." />

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-zinc-500 absolute left-3 top-2.5 pointer-events-none" />
          <input className="sti-input !pl-9" placeholder="Search name, register number, or email..." value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
        <select value={year} onChange={(e) => setYear(e.target.value)} className="sti-select sm:w-40">
          <option value="">All Years</option>
          {[1, 2, 3, 4].map((y) => <option key={y} value={y}>Year {y}</option>)}
        </select>
      </div>

      {isLoading ? (
        <LoadingState label="Loading students..." />
      ) : (
        <div className="sti-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-elevated/50 text-[11px] uppercase tracking-wider text-zinc-400">
                <tr>
                  <th className="text-left px-4 py-2.5">Student</th>
                  <th className="text-left px-4 py-2.5">Skills</th>
                  <th className="text-left px-4 py-2.5">Verified Acts</th>
                  <th className="text-left px-4 py-2.5">Availability</th>
                  <th className="text-right px-4 py-2.5">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {items.map((st) => (
                  <tr key={st.id} className="hover:bg-elevated/40">
                    <td className="px-4 py-3">
                      <div className="font-medium text-zinc-100">{st.full_name}</div>
                      <div className="text-xs text-zinc-500">{st.register_number} • Year {st.academic_year}-{st.section}</div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {(st.skills_summary || []).slice(0, 3).map((sk: any) => (
                          <Badge key={sk.id} variant={sk.verification_status === 'Verified' ? 'success' : 'neutral'}>
                            {sk.name}
                          </Badge>
                        ))}
                        {(st.skills_summary || []).length > 3 && (
                          <Badge>+{st.skills_summary.length - 3}</Badge>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3 font-medium text-zinc-200">{st.verified_activities} / {st.total_activities}</td>
                    <td className="px-4 py-3">
                      <Badge variant={st.is_available ? 'success' : 'warning'}>{st.is_available ? 'Available' : 'Busy'}</Badge>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button onClick={() => setSelectedId(st.id)} className="sti-btn-secondary text-xs py-1">View Profile</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Profile Drawer Modal */}
      {selectedId && detail && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/70">
          <div className="w-full max-w-xl bg-sidebar border-l border-border h-full overflow-y-auto p-6 space-y-5">
            <div className="flex items-start justify-between">
              <div>
                <h2 className="text-lg font-semibold text-zinc-50">{detail.full_name}</h2>
                <p className="text-xs text-zinc-400">{detail.register_number} • {detail.department_name} • Year {detail.academic_year}-{detail.section}</p>
              </div>
              <button onClick={() => setSelectedId(null)} className="p-1.5 rounded-lg hover:bg-elevated text-zinc-400">
                <X className="h-4 w-4" />
              </button>
            </div>
            {detail.bio && <p className="text-xs text-zinc-300 leading-relaxed">{detail.bio}</p>}
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-2">Skills ({detail.total_skills})</h3>
              <div className="flex flex-wrap gap-1.5">
                {(detail.skills_summary || []).map((sk: any) => (
                  <Badge key={sk.id} variant={sk.verification_status === 'Verified' ? 'success' : 'warning'}>
                    {sk.name} • {sk.proficiency} ({sk.verification_status})
                  </Badge>
                ))}
              </div>
            </div>
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-2">Activities ({detail.total_activities})</h3>
              <div className="space-y-2">
                {(detail.activities || []).map((a: any) => (
                  <div key={a.id} className="sti-card p-3 space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-medium text-zinc-100">{a.title}</span>
                      <StatusBadge status={a.official_status} />
                    </div>
                    <div className="text-[11px] text-zinc-500">{a.subcategory} • {a.achievement} • {a.event_date}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
