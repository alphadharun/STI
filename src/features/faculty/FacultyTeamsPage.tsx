import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Layers, Sparkles, Trash2 } from 'lucide-react';
import { api } from '@/services/api';
import { PageHeader, Badge, StatusBadge, LoadingState, EmptyState } from '@/components/common/UI';

export function FacultyTeamsPage() {
  const qc = useQueryClient();
  const [eventId, setEventId] = useState('');
  const [recs, setRecs] = useState<any[]>([]);
  const { data: eventsData } = useQuery({ queryKey: ['faculty-events'], queryFn: () => api.get<{ items: any[] }>('/events') });
  const { data: teamsData, isLoading } = useQuery({ queryKey: ['teams-list'], queryFn: () => api.get<{ items: any[] }>('/allocations/teams') });

  const recommend = useMutation({
    mutationFn: () => api.post('/matching/recommend-teams', { event_id: eventId, team_size: 4, num_teams: 1 }),
    onSuccess: (res) => setRecs(res.recommended_teams || []),
  });

  const saveTeam = useMutation({
    mutationFn: (t: any) =>
      api.post('/allocations/teams', {
        event_id: eventId,
        name: t.suggested_name,
        suitability_score: t.suitability_score,
        notes: 'Created from AI complementary role recommendation.',
        members: t.members.map((m: any) => ({ student_id: m.student_id, assigned_role: m.assigned_role, is_leader: m.is_leader })),
      }),
    onSuccess: () => {
      setRecs([]);
      qc.invalidateQueries({ queryKey: ['teams-list'] });
    },
  });

  const finalize = useMutation({
    mutationFn: (id: string) => api.post(`/allocations/teams/${id}/finalize`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['teams-list'] }),
  });

  if (isLoading) return <LoadingState label="Loading teams..." />;
  const events = eventsData?.items || [];
  const teams = teamsData?.items || [];

  return (
    <div className="space-y-6">
      <PageHeader title="Team Formation" description="Generate complementary role-based teams using AI and finalize assignments for faculty-approved events." />

      <div className="sti-card p-4 flex flex-col sm:flex-row gap-3 items-end">
        <div className="flex-1 w-full">
          <label className="block text-xs font-medium text-zinc-400 mb-1">Select Event</label>
          <select className="sti-select" value={eventId} onChange={(e) => setEventId(e.target.value)}>
            <option value="">Choose an event...</option>
            {events.map((ev) => <option key={ev.id} value={ev.id}>{ev.title} ({ev.subcategory})</option>)}
          </select>
        </div>
        <button disabled={!eventId || recommend.isPending} onClick={() => recommend.mutate()} className="sti-btn-primary">
          <Sparkles className="h-4 w-4" /> {recommend.isPending ? 'Generating...' : 'Recommend Team'}
        </button>
      </div>

      {recs.length > 0 && (
        <div className="space-y-3">
          {recs.map((t, idx) => (
            <div key={idx} className="sti-card border-violet-500/40 p-5 space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-semibold text-zinc-100 flex items-center gap-2">
                    <Layers className="h-4 w-4 text-violet-400" /> {t.suggested_name}
                  </h3>
                  <p className="text-xs text-zinc-500">Suitability score: {t.suitability_score}/100</p>
                </div>
                <button onClick={() => saveTeam.mutate(t)} className="sti-btn-primary text-xs">Save as Draft Team</button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {t.members.map((m: any) => (
                  <div key={m.student_id} className="sti-elevated p-3 space-y-1">
                    <div className="text-xs font-semibold text-zinc-100">{m.full_name}</div>
                    <Badge variant="violet">{m.assigned_role}</Badge>
                    <div className="text-[11px] text-zinc-500">Fit {m.role_fit_score}</div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="space-y-3">
        <h2 className="text-sm font-semibold text-zinc-200">Saved Teams ({teams.length})</h2>
        {teams.length === 0 ? (
          <EmptyState title="No teams saved yet" description="Use the AI recommender above to build balanced squads." />
        ) : (
          teams.map((t) => (
            <div key={t.id} className="sti-card p-5 space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-zinc-100">{t.name}</span>
                    <StatusBadge status={t.status} />
                  </div>
                  <div className="text-xs text-zinc-500 mt-0.5">{t.event_title} • Suitability: {t.suitability_score ?? '—'}</div>
                </div>
                {t.status !== 'Finalized' && (
                  <button onClick={() => finalize.mutate(t.id)} className="sti-btn-primary text-xs">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Finalize Team
                  </button>
                )}
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {t.members.map((m: any) => (
                  <div key={m.id} className="sti-elevated p-3">
                    <div className="text-xs font-medium text-zinc-100">{m.full_name}</div>
                    <div className="text-[11px] text-violet-300 mt-0.5">{m.assigned_role}{m.is_leader ? ' (Lead)' : ''}</div>
                    <div className="text-[11px] text-zinc-500">{m.is_leader ? 'Team Lead' : 'Member'}</div>
                  </div>
                ))}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export function FacultyAllocationsPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ['allocations-list'],
    queryFn: () => api.get<{ items: any[] }>('/allocations'),
  });
  const del = useMutation({
    mutationFn: (id: string) => api.delete(`/allocations/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['allocations-list'] }),
  });

  if (isLoading) return <LoadingState label="Loading allocations..." />;
  const items = data?.items || [];

  return (
    <div className="space-y-6">
      <PageHeader title="Event Allocation" description="Manage selected candidates, invitation responses, and confirmed allocations." />
      <div className="sti-card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-elevated/50 text-[11px] uppercase tracking-wider text-zinc-400">
            <tr>
              <th className="text-left px-4 py-2.5">Student</th>
              <th className="text-left px-4 py-2.5">Event</th>
              <th className="text-left px-4 py-2.5">Role</th>
              <th className="text-left px-4 py-2.5">Allocation</th>
              <th className="text-left px-4 py-2.5">Invitation</th>
              <th className="text-right px-4 py-2.5">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {items.map((a) => (
              <tr key={a.id} className="hover:bg-elevated/40">
                <td className="px-4 py-3">
                  <div className="font-medium text-zinc-100">{a.student_name}</div>
                  <div className="text-xs text-zinc-500">{a.register_number}</div>
                </td>
                <td className="px-4 py-3 text-zinc-200">{a.event_title}</td>
                <td className="px-4 py-3"><Badge variant="violet">{a.role_label}</Badge></td>
                <td className="px-4 py-3"><StatusBadge status={a.status} /></td>
                <td className="px-4 py-3"><StatusBadge status={a.invitation_status} /></td>
                <td className="px-4 py-3 text-right">
                  <button onClick={() => del.mutate(a.id)} className="text-zinc-500 hover:text-red-400 p-1"><Trash2 className="h-4 w-4" /></button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function FacultyEvaluationsPage() {
  const qc = useQueryClient();
  const [tab, setTab] = useState<'evaluations' | 'attendance'>('evaluations');
  const [evForm, setEvForm] = useState({ event_id: '', student_id: '', score: 85, outcome: 'Participant', winner_place: '1st Place', feedback: '' });
  const [attForm, setAttForm] = useState({ event_id: '', student_id: '', status: 'Present', notes: '' });

  const { data: eventsData } = useQuery({ queryKey: ['faculty-events'], queryFn: () => api.get<{ items: any[] }>('/events') });
  const { data: studentsData } = useQuery({ queryKey: ['faculty-students-simple'], queryFn: () => api.get<{ items: any[] }>('/students') });
  const { data, isLoading } = useQuery({
    queryKey: ['evaluations-list'],
    queryFn: () => api.get<{ items: any[] }>('/allocations/evaluations'),
  });
  const { data: attData } = useQuery({
    queryKey: ['attendance-list'],
    queryFn: () => api.get<{ items: any[] }>('/allocations/attendance'),
  });

  const [evalMsg, setEvalMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const saveEval = useMutation({
    mutationFn: () =>
      api.post('/allocations/evaluations', {
        event_id: evForm.event_id,
        student_id: evForm.student_id,
        score: Number(evForm.score),
        outcome:
          evForm.outcome === 'Winner'
            ? `${evForm.winner_place} Winner`
            : evForm.outcome,
        feedback: evForm.feedback,
      }),
    onSuccess: () => {
      setEvForm({ ...evForm, feedback: '' });
      setEvalMsg({ type: 'ok', text: 'Evaluation saved successfully.' });
      qc.invalidateQueries({ queryKey: ['evaluations-list'] });
      setTimeout(() => setEvalMsg(null), 3500);
    },
    onError: (e: any) => setEvalMsg({ type: 'err', text: e.message || 'Failed to save evaluation.' }),
  });

  const saveAtt = useMutation({
    mutationFn: () => api.post('/allocations/attendance', attForm),
    onSuccess: () => {
      setAttForm({ ...attForm, notes: '' });
      setEvalMsg({ type: 'ok', text: 'Attendance recorded.' });
      qc.invalidateQueries({ queryKey: ['attendance-list'] });
      setTimeout(() => setEvalMsg(null), 3500);
    },
    onError: (e: any) => setEvalMsg({ type: 'err', text: e.message || 'Failed to mark attendance.' }),
  });

  if (isLoading) return <LoadingState label="Loading evaluations..." />;
  const items = data?.items || [];
  const attItems = attData?.items || [];
  const events = eventsData?.items || [];
  const students = studentsData?.items || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Evaluations & Attendance"
        description="Record event attendance, performance scores, outcomes, and faculty feedback."
        actions={
          <div className="flex rounded-lg border border-border overflow-hidden text-xs">
            <button onClick={() => setTab('evaluations')} className={`px-3 py-1.5 ${tab === 'evaluations' ? 'bg-violet-600 text-white' : 'bg-elevated text-zinc-400'}`}>
              Evaluations
            </button>
            <button onClick={() => setTab('attendance')} className={`px-3 py-1.5 ${tab === 'attendance' ? 'bg-violet-600 text-white' : 'bg-elevated text-zinc-400'}`}>
              Attendance
            </button>
          </div>
        }
      />

      {evalMsg && (
        <div className={`rounded-lg border px-4 py-2 text-xs ${evalMsg.type === 'ok' ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700' : 'border-red-500/30 bg-red-500/10 text-red-700'}`}>
          {evalMsg.text}
        </div>
      )}

      {tab === 'evaluations' ? (
        <>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              saveEval.mutate();
            }}
            className={`sti-card p-4 grid grid-cols-1 gap-3 items-end ${evForm.outcome === 'Winner' ? 'md:grid-cols-6' : 'md:grid-cols-5'}`}
          >
            <div>
              <label className="block text-xs font-medium text-zinc-400 mb-1">Event</label>
              <select required className="sti-select" value={evForm.event_id} onChange={(e) => setEvForm({ ...evForm, event_id: e.target.value })}>
                <option value="">Select event...</option>
                {events.map((ev) => <option key={ev.id} value={ev.id}>{ev.title}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-zinc-400 mb-1">Student</label>
              <select required className="sti-select" value={evForm.student_id} onChange={(e) => setEvForm({ ...evForm, student_id: e.target.value })}>
                <option value="">Select student...</option>
                {students.map((st) => <option key={st.id} value={st.id}>{st.full_name} ({st.register_number})</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-zinc-400 mb-1">Score (0-100)</label>
              <input type="number" min="0" max="100" required className="sti-input" value={evForm.score} onChange={(e) => setEvForm({ ...evForm, score: Number(e.target.value) })} />
            </div>
            <div>
              <label className="block text-xs font-medium text-zinc-400 mb-1">Outcome</label>
              <select className="sti-select" value={evForm.outcome} onChange={(e) => setEvForm({ ...evForm, outcome: e.target.value })}>
                <option value="Winner">Winner</option>
                <option value="Runner">Runner</option>
                <option value="Finalist">Finalist</option>
                <option value="Participant">Participant</option>
                <option value="Best Prototype">Best Prototype</option>
                <option value="Special Mention">Special Mention</option>
              </select>
            </div>
            {evForm.outcome === 'Winner' && (
              <div>
                <label className="block text-xs font-medium text-zinc-400 mb-1">Place *</label>
                <select required className="sti-select" value={evForm.winner_place} onChange={(e) => setEvForm({ ...evForm, winner_place: e.target.value })}>
                  <option value="1st Place">1st Place</option>
                  <option value="2nd Place">2nd Place</option>
                  <option value="3rd Place">3rd Place</option>
                  <option value="4th Place">4th Place</option>
                  <option value="5th Place">5th Place</option>
                  <option value="Top 10">Top 10</option>
                </select>
              </div>
            )}
            <button type="submit" disabled={saveEval.isPending} className="sti-btn-primary">
              Save Evaluation
            </button>
            <div className={evForm.outcome === 'Winner' ? 'md:col-span-6' : 'md:col-span-5'}>
              <input className="sti-input" value={evForm.feedback} onChange={(e) => setEvForm({ ...evForm, feedback: e.target.value })} placeholder="Rubric feedback & strengths observed..." />
            </div>
          </form>

          <div className="sti-card overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-elevated/50 text-[11px] uppercase tracking-wider text-zinc-400">
                <tr>
                  <th className="text-left px-4 py-2.5">Student</th>
                  <th className="text-left px-4 py-2.5">Event</th>
                  <th className="text-left px-4 py-2.5">Score</th>
                  <th className="text-left px-4 py-2.5">Outcome</th>
                  <th className="text-left px-4 py-2.5">Feedback</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {items.map((r) => (
                  <tr key={r.id}>
                    <td className="px-4 py-3 font-medium text-zinc-100">{r.student_name}</td>
                    <td className="px-4 py-3 text-zinc-300">{r.event_title}</td>
                    <td className="px-4 py-3 font-semibold text-violet-300">{r.score} / 100</td>
                    <td className="px-4 py-3"><Badge variant="success">{r.outcome}</Badge></td>
                    <td className="px-4 py-3 text-xs text-zinc-400">{r.feedback || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      ) : (
        <>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              saveAtt.mutate();
            }}
            className="sti-card p-4 grid grid-cols-1 md:grid-cols-4 gap-3 items-end"
          >
            <div>
              <label className="block text-xs font-medium text-zinc-400 mb-1">Event</label>
              <select required className="sti-select" value={attForm.event_id} onChange={(e) => setAttForm({ ...attForm, event_id: e.target.value })}>
                <option value="">Select event...</option>
                {events.map((ev) => <option key={ev.id} value={ev.id}>{ev.title}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-zinc-400 mb-1">Student</label>
              <select required className="sti-select" value={attForm.student_id} onChange={(e) => setAttForm({ ...attForm, student_id: e.target.value })}>
                <option value="">Select student...</option>
                {students.map((st) => <option key={st.id} value={st.id}>{st.full_name}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-zinc-400 mb-1">Status</label>
              <select className="sti-select" value={attForm.status} onChange={(e) => setAttForm({ ...attForm, status: e.target.value })}>
                <option value="Present">Present</option>
                <option value="Absent">Absent</option>
                <option value="Excused">Excused</option>
              </select>
            </div>
            <button type="submit" disabled={saveAtt.isPending} className="sti-btn-primary">Mark Attendance</button>
          </form>

          <div className="sti-card overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-elevated/50 text-[11px] uppercase tracking-wider text-zinc-400">
                <tr>
                  <th className="text-left px-4 py-2.5">Student</th>
                  <th className="text-left px-4 py-2.5">Event</th>
                  <th className="text-left px-4 py-2.5">Status</th>
                  <th className="text-left px-4 py-2.5">Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {attItems.map((r) => (
                  <tr key={r.id}>
                    <td className="px-4 py-3 font-medium text-zinc-100">{r.student_name}</td>
                    <td className="px-4 py-3 text-zinc-300">{r.event_title}</td>
                    <td className="px-4 py-3"><StatusBadge status={r.status} /></td>
                    <td className="px-4 py-3 text-xs text-zinc-400">{r.notes || '—'}</td>
                  </tr>
                ))}
                {attItems.length === 0 && (
                  <tr>
                    <td colSpan={4} className="px-4 py-8 text-center text-xs text-zinc-500">No attendance marked yet.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
