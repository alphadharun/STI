import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Cpu, GitCompare, UserCheck, Sparkles, CheckCircle2, AlertTriangle } from 'lucide-react';
import { api } from '@/services/api';
import { PageHeader, Badge, LoadingState, EmptyState } from '@/components/common/UI';

export function FacultyMatchingPage({ compareOnly = false }: { compareOnly?: boolean }) {
  const qc = useQueryClient();
  const [eventId, setEventId] = useState('');
  const [matchData, setMatchData] = useState<any>(null);
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [allocMsg, setAllocMsg] = useState<string | null>(null);

  const { data: eventsData, isLoading: loadingEvents } = useQuery({
    queryKey: ['faculty-events'],
    queryFn: () => api.get<{ items: any[] }>('/events'),
  });

  const runMatching = useMutation({
    mutationFn: (id: string) => api.post(`/matching/run/${id}`),
    onSuccess: (res) => {
      setMatchData(res);
      setCompareIds(res.results.slice(0, 2).map((r: any) => r.student_id));
    },
  });

  const allocate = useMutation({
    mutationFn: (cand: any) =>
      api.post('/allocations', {
        event_id: eventId,
        student_id: cand.student_id,
        role_label: 'Selected Candidate',
        remarks: `Selected after AI Match Score ${cand.overall_score}/100 (Rank #${cand.rank}).`,
        send_invitation: true,
      }),
    onSuccess: (_, cand) => {
      setAllocMsg(`Allocated ${cand.full_name} and sent event invitation.`);
      qc.invalidateQueries({ queryKey: ['allocations-list'] });
      setTimeout(() => setAllocMsg(null), 4000);
    },
  });

  if (loadingEvents) return <LoadingState label="Loading events..." />;
  const events = eventsData?.items || [];

  const toggleCompare = (sid: string) => {
    setCompareIds((prev) =>
      prev.includes(sid) ? prev.filter((x) => x !== sid) : prev.length < 3 ? [...prev, sid] : prev
    );
  };

  const comparedCandidates = (matchData?.results || []).filter((r: any) => compareIds.includes(r.student_id));

  return (
    <div className="space-y-6">
      <PageHeader
        title={compareOnly ? 'Candidate Comparison' : 'AI Student Matching'}
        description="Explainable event-specific ranking weighted by relevant experience, required skills, verified achievements, recency, and reliability."
      />

      <div className="sti-card p-4 flex flex-col sm:flex-row gap-3 items-end">
        <div className="flex-1 w-full">
          <label className="block text-xs font-medium text-zinc-400 mb-1">Select Event</label>
          <select
            className="sti-select"
            value={eventId}
            onChange={(e) => {
              setEventId(e.target.value);
              setMatchData(null);
            }}
          >
            <option value="">Choose an event to evaluate...</option>
            {events.map((ev) => (
              <option key={ev.id} value={ev.id}>
                {ev.title} ({ev.subcategory})
              </option>
            ))}
          </select>
        </div>
        <button
          disabled={!eventId || runMatching.isPending}
          onClick={() => runMatching.mutate(eventId)}
          className="sti-btn-primary w-full sm:w-auto"
        >
          <Cpu className="h-4 w-4" /> {runMatching.isPending ? 'Analyzing...' : 'Run AI Matching'}
        </button>
      </div>

      {allocMsg && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-300 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4" /> {allocMsg}
        </div>
      )}

      {!matchData ? (
        <EmptyState
          title="Select an event to run explainable AI matching"
          description="Try comparing rankings for 'National CyberShield CTF 2026' vs 'STI Grand AI & Full-Stack Hackathon 2026' to see event-specific experience prioritization."
        />
      ) : (
        <div className="space-y-6">
          {/* Weights bar */}
          <div className="sti-elevated p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
            <div className="flex items-center gap-2 text-violet-300 font-medium">
              <Sparkles className="h-4 w-4" /> Live Scoring Weights
            </div>
            <div className="flex flex-wrap gap-2">
              <Badge variant="violet">Experience {Math.round(matchData.weights.experience * 100)}%</Badge>
              <Badge variant="info">Skills {Math.round(matchData.weights.skills * 100)}%</Badge>
              <Badge variant="success">Achievements {Math.round(matchData.weights.achievements * 100)}%</Badge>
              <Badge>Recency {Math.round(matchData.weights.recency * 100)}%</Badge>
              <Badge>Reliability {Math.round(matchData.weights.reliability * 100)}%</Badge>
            </div>
          </div>

          {/* Side-by-side comparison */}
          {comparedCandidates.length >= 2 && (
            <div className="sti-card p-5 space-y-4">
              <div className="flex items-center gap-2 text-sm font-semibold text-zinc-100">
                <GitCompare className="h-4 w-4 text-violet-400" /> Side-by-Side Comparison ({comparedCandidates.length} candidates)
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {comparedCandidates.map((c: any) => (
                  <div key={c.student_id} className="sti-elevated p-4 space-y-3">
                    <div className="flex items-start justify-between">
                      <div>
                        <div className="text-sm font-semibold text-zinc-100">#{c.rank} {c.full_name}</div>
                        <div className="text-xs text-zinc-500">Year {c.academic_year}</div>
                      </div>
                      <span className="text-lg font-bold text-violet-300">{c.overall_score}</span>
                    </div>
                    <div className="space-y-1.5 text-xs">
                      {[
                        ['Relevant Exp', c.experience_score],
                        ['Required Skills', c.skills_score],
                        ['Verified Ach.', c.achievements_score],
                        ['Recency', c.recency_score],
                        ['Reliability', c.reliability_score],
                      ].map(([label, val]: any) => (
                        <div key={label}>
                          <div className="flex justify-between text-zinc-400 mb-0.5">
                            <span>{label}</span>
                            <span className="text-zinc-200 font-medium">{val}</span>
                          </div>
                          <div className="h-1.5 rounded-full bg-canvas overflow-hidden">
                            <div className="h-full bg-violet-600 rounded-full" style={{ width: `${val}%` }} />
                          </div>
                        </div>
                      ))}
                    </div>
                    <button onClick={() => allocate.mutate(c)} className="sti-btn-primary w-full text-xs py-1.5">
                      <UserCheck className="h-3.5 w-3.5" /> Select & Invite
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Ranked list */}
          {!compareOnly && (
            <div className="space-y-3">
              {matchData.results.map((r: any) => (
                <div key={r.student_id} className="sti-card p-5 space-y-3 hover:border-zinc-700 transition-colors">
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                    <div className="flex items-start gap-3">
                      <div className="h-10 w-10 rounded-lg bg-violet-600/15 border border-violet-500/30 flex items-center justify-center text-sm font-bold text-violet-300 shrink-0">
                        #{r.rank}
                      </div>
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <h3 className="text-sm font-semibold text-zinc-100">{r.full_name}</h3>
                          <Badge variant="neutral">{r.register_number}</Badge>
                          <Badge variant="violet">Year {r.academic_year}</Badge>
                          <Badge variant={r.is_eligible ? 'success' : 'danger'}>
                            {r.is_eligible ? 'Eligible' : 'Eligibility Warning'}
                          </Badge>
                        </div>
                        <p className="text-xs text-zinc-400 mt-1 leading-relaxed">{r.explanation}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3 shrink-0">
                      <div className="text-right">
                        <div className="text-xl font-bold text-zinc-50">{r.overall_score}</div>
                        <div className="text-[10px] text-zinc-500 uppercase">Match Score</div>
                      </div>
                      <button
                        onClick={() => toggleCompare(r.student_id)}
                        className={`sti-btn-secondary text-xs py-1.5 ${compareIds.includes(r.student_id) ? 'border-violet-500 text-violet-300' : ''}`}
                      >
                        <GitCompare className="h-3.5 w-3.5" /> {compareIds.includes(r.student_id) ? 'Comparing' : 'Compare'}
                      </button>
                      <button onClick={() => allocate.mutate(r)} className="sti-btn-primary text-xs py-1.5">
                        <UserCheck className="h-3.5 w-3.5" /> Select
                      </button>
                    </div>
                  </div>

                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {r.matched_skills.map((sk: string) => (
                      <Badge key={sk} variant={r.unverified_skills.includes(sk) ? 'warning' : 'success'}>
                        {sk} {r.unverified_skills.includes(sk) ? '(Unverified)' : '(Verified)'}
                      </Badge>
                    ))}
                    {r.missing_skills.map((sk: string) => (
                      <Badge key={sk} variant="danger">Missing: {sk}</Badge>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}

          <div className="rounded-lg border border-border bg-elevated/40 px-4 py-2.5 text-xs text-zinc-400 flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-amber-400 shrink-0" />
            {matchData.advisory_notice}
          </div>
        </div>
      )}
    </div>
  );
}
