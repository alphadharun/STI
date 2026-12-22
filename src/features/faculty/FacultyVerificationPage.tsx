import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, XCircle, RotateCcw, ExternalLink, FileText, X } from 'lucide-react';
import { API_BASE, api, getStoredToken } from '@/services/api';
import { PageHeader, StatusBadge, Badge, LoadingState } from '@/components/common/UI';

async function openProtectedCertificate(fileId: string) {
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}/files/${fileId}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) return;
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  window.open(url, '_blank', 'noopener,noreferrer');
}

export function FacultyVerificationPage() {
  const qc = useQueryClient();
  const [tab, setTab] = useState<'activities' | 'skills'>('activities');
  const [statusFilter, setStatusFilter] = useState('');
  const [selected, setSelected] = useState<any>(null);
  const [remarks, setRemarks] = useState('');
  const [err, setErr] = useState<string | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ['verification-queue', statusFilter],
    queryFn: () =>
      api.get<{ items: any[] }>(
        `/verification/queue${statusFilter ? `?official_status=${encodeURIComponent(statusFilter)}` : ''}`
      ),
  });

  const decide = useMutation({
    mutationFn: ({ id, action }: { id: string; action: string }) =>
      api.post(`/verification/${id}/decision`, { action, remarks }),
    onSuccess: () => {
      setSelected(null);
      setRemarks('');
      setErr(null);
      qc.invalidateQueries({ queryKey: ['verification-queue'] });
      qc.invalidateQueries({ queryKey: ['analytics-overview'] });
    },
    onError: (e: any) => setErr(e.message),
  });

  if (isLoading) return <LoadingState label="Loading verification queue..." />;
  const items = data?.items || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Verification"
        description="Review submitted student activities, certificates, and skills in one workspace."
        actions={
          <div className="flex items-center gap-2 flex-wrap">
            <div className="flex rounded-lg border border-border overflow-hidden text-xs">
              <button
                onClick={() => setTab('activities')}
                className={`px-3 py-1.5 font-medium transition-colors ${tab === 'activities' ? 'bg-violet-600 text-white' : 'bg-elevated text-zinc-500'}`}
              >
                Activity Verification ({items.length})
              </button>
              <button
                onClick={() => setTab('skills')}
                className={`px-3 py-1.5 font-medium transition-colors ${tab === 'skills' ? 'bg-violet-600 text-white' : 'bg-elevated text-zinc-500'}`}
              >
                Skill Verification
              </button>
            </div>
            {tab === 'activities' && (
              <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="sti-select w-48">
                <option value="">All Submissions</option>
                <option value="Submitted">Submitted</option>
                <option value="Under Review">Under Review</option>
                <option value="Faculty Verified">Faculty Verified</option>
                <option value="Resubmission Required">Resubmission Required</option>
                <option value="Rejected">Rejected</option>
              </select>
            )}
          </div>
        }
      />

      {tab === 'skills' ? (
        <FacultySkillVerificationPage embedded />
      ) : (
      <>

      <div className="sti-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-elevated/50 text-[11px] uppercase tracking-wider text-zinc-400">
              <tr>
                <th className="text-left px-4 py-2.5">Student</th>
                <th className="text-left px-4 py-2.5">Activity</th>
                <th className="text-left px-4 py-2.5">Official Status</th>
                <th className="text-left px-4 py-2.5">AI Status (Advisory)</th>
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
                  <td className="px-4 py-3">
                    <div className="font-medium text-zinc-200">{a.title}</div>
                    <div className="text-xs text-zinc-500">{a.subcategory} • {a.achievement} • {a.event_date}</div>
                  </td>
                  <td className="px-4 py-3"><StatusBadge status={a.official_status} /></td>
                  <td className="px-4 py-3"><StatusBadge status={a.ai_status} /></td>
                  <td className="px-4 py-3 text-right">
                    <button onClick={() => { setSelected(a); setRemarks(a.official_remarks || ''); setErr(null); }} className="sti-btn-secondary text-xs py-1">
                      Review
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {selected && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
          <div className="w-full max-w-2xl sti-card bg-sidebar max-h-[90vh] overflow-y-auto p-6 space-y-4">
            <div className="flex items-start justify-between border-b border-border pb-3">
              <div>
                <h2 className="text-base font-semibold text-zinc-50">{selected.title}</h2>
                <p className="text-xs text-zinc-400">{selected.student_name} ({selected.register_number}) • {selected.organizer}</p>
              </div>
              <button onClick={() => setSelected(null)} className="text-zinc-400 hover:text-zinc-100"><X className="h-4 w-4" /></button>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="sti-elevated p-3 space-y-1">
                <div className="text-zinc-500">Official Status</div>
                <StatusBadge status={selected.official_status} />
              </div>
              <div className="sti-elevated p-3 space-y-1">
                <div className="text-zinc-500">AI Check (Advisory Only)</div>
                <StatusBadge status={selected.ai_status} />
              </div>
            </div>

            <div className="text-xs text-zinc-300 space-y-2">
              <div><span className="text-zinc-500">Achievement:</span> {selected.achievement}</div>
              <div><span className="text-zinc-500">Description:</span> {selected.description}</div>

              <div className="pt-1 space-y-1.5">
                <div className="font-medium text-zinc-600">Submitted Certificates / Evidence:</div>
                {(selected.evidence_items || []).length === 0 && !selected.external_url ? (
                  <div className="text-zinc-400">No certificate file or link attached.</div>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    {(selected.evidence_items || []).map((ev: any) =>
                      ev.file_id ? (
                        <button
                          key={ev.id}
                          type="button"
                          onClick={() => openProtectedCertificate(ev.file_id)}
                          className="sti-btn-secondary text-xs py-1.5 px-3"
                        >
                          <FileText className="h-3.5 w-3.5 text-violet-600" />
                          View Certificate: {ev.label}
                          <ExternalLink className="h-3 w-3" />
                        </button>
                      ) : ev.url ? (
                        <a
                          key={ev.id}
                          href={ev.url}
                          target="_blank"
                          rel="noreferrer"
                          className="sti-btn-secondary text-xs py-1.5 px-3"
                        >
                          <ExternalLink className="h-3.5 w-3.5 text-violet-600" />
                          {ev.label || 'Open Evidence Link'}
                        </a>
                      ) : null
                    )}
                    {selected.external_url && !(selected.evidence_items || []).some((ev: any) => ev.url === selected.external_url) && (
                      <a
                        href={selected.external_url}
                        target="_blank"
                        rel="noreferrer"
                        className="sti-btn-secondary text-xs py-1.5 px-3"
                      >
                        <ExternalLink className="h-3.5 w-3.5 text-violet-600" />
                        View External Link
                      </a>
                    )}
                  </div>
                )}
              </div>
            </div>

            {selected.ai_analysis?.flags?.length > 0 && (
              <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200 space-y-1">
                <div className="font-medium">AI Warnings:</div>
                {selected.ai_analysis.flags.map((f: string, idx: number) => <div key={idx}>• {f}</div>)}
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-zinc-300 mb-1">Reviewer Remarks (required for Reject / Resubmission)</label>
              <textarea rows={2} className="sti-input" value={remarks} onChange={(e) => setRemarks(e.target.value)} placeholder="Add verification notes..." />
            </div>

            {err && <div className="text-xs text-red-400">{err}</div>}

            <div className="flex flex-wrap gap-2 pt-1">
              <button onClick={() => decide.mutate({ id: selected.id, action: 'Faculty Verified' })} className="sti-btn-primary text-xs">
                <CheckCircle2 className="h-3.5 w-3.5" /> Approve (Faculty Verified)
              </button>
              <button onClick={() => decide.mutate({ id: selected.id, action: 'Resubmission Required' })} className="sti-btn-secondary text-xs text-amber-300">
                <RotateCcw className="h-3.5 w-3.5" /> Request Resubmission
              </button>
              <button onClick={() => decide.mutate({ id: selected.id, action: 'Rejected' })} className="sti-btn-secondary text-xs text-red-300">
                <XCircle className="h-3.5 w-3.5" /> Reject
              </button>
            </div>

            {selected.history?.length > 0 && (
              <div className="border-t border-border pt-3 space-y-2">
                <div className="text-xs font-semibold uppercase tracking-wider text-zinc-400">Verification History</div>
                {selected.history.map((h: any) => (
                  <div key={h.id} className="text-xs flex items-start justify-between gap-3 py-1 border-b border-border/50 last:border-0">
                    <div>
                      <span className="font-medium text-zinc-200">{h.action}</span> by {h.reviewer_name} ({h.reviewer_role})
                      {h.remarks && <div className="text-zinc-500 mt-0.5">{h.remarks}</div>}
                    </div>
                    <span className="text-[11px] text-zinc-500 whitespace-nowrap">{h.created_at ? new Date(h.created_at).toLocaleDateString() : ''}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
      </>
      )}
    </div>
  );
}

export function FacultySkillVerificationPage({ embedded = false }: { embedded?: boolean }) {
  const qc = useQueryClient();
  const [skillMsg, setSkillMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const { data, isLoading } = useQuery({
    queryKey: ['skill-verification-queue'],
    queryFn: () => api.get<{ items: any[] }>('/skills/verification-queue'),
  });

  const verify = useMutation({
    mutationFn: ({ id, action }: { id: string; action: string }) =>
      api.post(`/skills/${id}/verify`, { action, remarks: `Marked ${action} by faculty.` }),
    onSuccess: (_, vars) => {
      setSkillMsg({ type: 'ok', text: `Skill updated to ${vars.action}.` });
      qc.invalidateQueries({ queryKey: ['skill-verification-queue'] });
      setTimeout(() => setSkillMsg(null), 3000);
    },
    onError: (e: any) => setSkillMsg({ type: 'err', text: e.message || 'Failed to update skill status.' }),
  });

  if (isLoading) return <LoadingState label="Loading skill queue..." />;
  const items = data?.items || [];

  return (
    <div className="space-y-4">
      {!embedded && (
        <PageHeader title="Skill Verification" description="Verify self-declared student skills before they carry full AI matching weight." />
      )}
      {skillMsg && (
        <div className={`rounded-lg border px-4 py-2 text-xs ${skillMsg.type === 'ok' ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700' : 'border-red-500/30 bg-red-500/10 text-red-700'}`}>
          {skillMsg.text}
        </div>
      )}
      <div className="sti-card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-elevated/50 text-[11px] uppercase tracking-wider text-zinc-400">
            <tr>
              <th className="text-left px-4 py-2.5">Student</th>
              <th className="text-left px-4 py-2.5">Skill</th>
              <th className="text-left px-4 py-2.5">Proficiency</th>
              <th className="text-left px-4 py-2.5">Status</th>
              <th className="text-right px-4 py-2.5">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {items.map((r) => (
              <tr key={r.id} className="hover:bg-elevated/40">
                <td className="px-4 py-3">
                  <div className="font-medium text-zinc-100">{r.student_name}</div>
                  <div className="text-xs text-zinc-500">{r.register_number}</div>
                </td>
                <td className="px-4 py-3">
                  <span className="font-medium text-zinc-200">{r.skill_name}</span>{' '}
                  <Badge className="ml-1">{r.category_type === 'TECHNICAL' ? 'Tech' : 'Non-Tech'}</Badge>
                </td>
                <td className="px-4 py-3 text-zinc-300">{r.proficiency}</td>
                <td className="px-4 py-3"><StatusBadge status={r.verification_status} /></td>
                <td className="px-4 py-3 text-right space-x-1.5">
                  <button onClick={() => verify.mutate({ id: r.id, action: 'Verified' })} className="sti-btn-secondary text-xs py-1 text-emerald-300">Verify</button>
                  <button onClick={() => verify.mutate({ id: r.id, action: 'Evidence Required' })} className="sti-btn-secondary text-xs py-1 text-amber-300">Request Evidence</button>
                  <button onClick={() => verify.mutate({ id: r.id, action: 'Rejected' })} className="sti-btn-secondary text-xs py-1 text-red-300">Reject</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
