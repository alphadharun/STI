import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { FilePlus2, Search, Upload, CheckCircle2, Trash2, ExternalLink } from 'lucide-react';
import { API_BASE, api, getStoredToken } from '@/services/api';
import { PageHeader, StatusBadge, Badge, LoadingState, EmptyState } from '@/components/common/UI';

async function openProtectedFile(fileId: string) {
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}/files/${fileId}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) return;
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  window.open(url, '_blank', 'noopener,noreferrer');
}

export function StudentActivitiesPage({ mode = 'activities' }: { mode?: 'activities' | 'verification' }) {
  const qc = useQueryClient();
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [msg, setMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const { data, isLoading } = useQuery({
    queryKey: ['activities', statusFilter],
    queryFn: () =>
      api.get<{ items: any[] }>(
        `/activities${statusFilter ? `?official_status=${encodeURIComponent(statusFilter)}` : ''}`
      ),
  });

  const delCert = useMutation({
    mutationFn: ({ activityId, evidenceId }: { activityId: string; evidenceId: string }) =>
      api.delete(`/activities/${activityId}/evidence/${evidenceId}`),
    onSuccess: () => {
      setMsg({ type: 'ok', text: 'Certificate deleted.' });
      qc.invalidateQueries({ queryKey: ['activities'] });
      setTimeout(() => setMsg(null), 3000);
    },
    onError: (e: any) => setMsg({ type: 'err', text: e.message || 'Could not delete certificate.' }),
  });

  const delActivity = useMutation({
    mutationFn: (id: string) => api.delete(`/activities/${id}`),
    onSuccess: () => {
      setMsg({ type: 'ok', text: 'Activity deleted.' });
      qc.invalidateQueries({ queryKey: ['activities'] });
      qc.invalidateQueries({ queryKey: ['student-dashboard'] });
      setTimeout(() => setMsg(null), 3000);
    },
    onError: (e: any) => setMsg({ type: 'err', text: e.message || 'Could not delete activity.' }),
  });

  if (isLoading) return <LoadingState label="Loading activities..." />;
  const items = (data?.items || []).filter((a) =>
    `${a.title} ${a.subcategory} ${a.organizer}`.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title={mode === 'verification' ? 'Verification Status' : 'My Activities'}
        description={
          mode === 'verification'
            ? 'Official faculty verification status is tracked separately from advisory AI document analysis.'
            : 'Track all submitted technical and non-technical activities.'
        }
        actions={
          <Link to="/student/activities/new" className="sti-btn-primary">
            <FilePlus2 className="h-4 w-4" /> Add Activity
          </Link>
        }
      />

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-zinc-500 absolute left-3 top-2.5 pointer-events-none" />
          <input
            className="sti-input !pl-9"
            placeholder="Search by title, subcategory, or organizer..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="sti-select sm:w-56">
          <option value="">All Statuses</option>
          <option value="Submitted">Submitted</option>
          <option value="Under Review">Under Review</option>
          <option value="Faculty Verified">Faculty Verified</option>
          <option value="Resubmission Required">Resubmission Required</option>
          <option value="Rejected">Rejected</option>
        </select>
      </div>

      {msg && (
        <div className={`rounded-lg border px-4 py-2 text-xs ${msg.type === 'ok' ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700' : 'border-red-500/30 bg-red-500/10 text-red-700'}`}>
          {msg.text}
        </div>
      )}

      {items.length === 0 ? (
        <EmptyState
          title="No activities found"
          description="Submit your competitions, workshops, hackathons, or leadership events to build a verified talent profile."
          action={<Link to="/student/activities/new" className="sti-btn-primary text-xs">Add Activity</Link>}
        />
      ) : (
        <div className="sti-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-elevated/50 text-[11px] uppercase tracking-wider text-zinc-400">
                <tr>
                  <th className="text-left px-4 py-2.5">Activity</th>
                  <th className="text-left px-4 py-2.5">Category</th>
                  <th className="text-left px-4 py-2.5">Event Date</th>
                  <th className="text-left px-4 py-2.5">Official Status</th>
                  <th className="text-left px-4 py-2.5">AI Status (Advisory)</th>
                  <th className="text-left px-4 py-2.5">Certificate</th>
                  <th className="text-right px-4 py-2.5">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {items.map((a) => (
                  <tr key={a.id} className="hover:bg-elevated/40">
                    <td className="px-4 py-3">
                      <div className="font-medium text-zinc-100">{a.title}</div>
                      <div className="text-xs text-zinc-500">{a.organizer} • {a.achievement}</div>
                    </td>
                    <td className="px-4 py-3"><Badge>{a.subcategory}</Badge></td>
                    <td className="px-4 py-3 text-zinc-400 whitespace-nowrap">{a.event_date}</td>
                    <td className="px-4 py-3"><StatusBadge status={a.official_status} /></td>
                    <td className="px-4 py-3"><StatusBadge status={a.ai_status} /></td>
                    <td className="px-4 py-3">
                      {(a.evidence_items || []).length === 0 ? (
                        <span className="text-xs text-zinc-400">None</span>
                      ) : (
                        <div className="space-y-1">
                          {(a.evidence_items || []).map((ev: any) => (
                            <div key={ev.id} className="flex items-center gap-1.5 text-xs">
                              {ev.file_id ? (
                                <button
                                  type="button"
                                  onClick={() => openProtectedFile(ev.file_id)}
                                  className="inline-flex items-center gap-1 text-violet-600 hover:underline truncate max-w-[140px]"
                                  title={ev.label}
                                >
                                  {ev.label} <ExternalLink className="h-3 w-3 shrink-0" />
                                </button>
                              ) : ev.url ? (
                                <a href={ev.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-violet-600 hover:underline truncate max-w-[140px]">
                                  Link <ExternalLink className="h-3 w-3 shrink-0" />
                                </a>
                              ) : null}
                              {a.official_status !== 'Faculty Verified' && (
                                <button
                                  type="button"
                                  onClick={() => delCert.mutate({ activityId: a.id, evidenceId: ev.id })}
                                  className="text-zinc-400 hover:text-red-600 p-0.5"
                                  title="Delete certificate"
                                >
                                  <Trash2 className="h-3.5 w-3.5" />
                                </button>
                              )}
                            </div>
                          ))}
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right">
                      {a.official_status !== 'Faculty Verified' ? (
                        <button
                          type="button"
                          onClick={() => delActivity.mutate(a.id)}
                          className="text-zinc-400 hover:text-red-600 p-1 rounded"
                          title="Delete activity"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      ) : (
                        <span className="text-[11px] text-zinc-400">Verified</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

export function AddActivityPage() {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { data: cats } = useQuery({
    queryKey: ['activity-categories'],
    queryFn: () => api.get<{ items: any[] }>('/activities/categories'),
  });

  const [form, setForm] = useState({
    title: '',
    category_type: 'TECHNICAL',
    subcategory: 'Hackathons',
    organizer: '',
    event_date: new Date().toISOString().split('T')[0],
    description: '',
    participation_type: 'Individual',
    achievement: 'Participant',
    winner_place: '1st Place',
    skills_text: '',
    external_url: '',
  });
  const [fileId, setFileId] = useState<string | null>(null);
  const [fileName, setFileName] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setUploading(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append('file', f);
      const res = await api.post('/activities/upload-evidence', fd);
      setFileId(res.file_id);
      setFileName(res.original_filename);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  const submit = useMutation({
    mutationFn: () =>
      api.post('/activities', {
        title: form.title,
        category_type: form.category_type,
        subcategory: form.subcategory,
        organizer: form.organizer,
        event_date: form.event_date,
        description: form.description,
        participation_type: form.participation_type,
        achievement:
          form.achievement === 'Winner'
            ? `${form.winner_place} Winner`
            : form.achievement,
        skills_demonstrated: form.skills_text
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        external_url: form.external_url || null,
        file_id: fileId,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['activities'] });
      qc.invalidateQueries({ queryKey: ['student-dashboard'] });
      navigate('/student/verification');
    },
    onError: (err: any) => setError(err.message),
  });

  const filteredCats = (cats?.items || []).filter((c) => c.category_type === form.category_type);

  return (
    <div className="space-y-6 max-w-3xl">
      <PageHeader
        title="Add Activity"
        description="Submitted activities run through an advisory AI certificate check and then enter the faculty verification queue."
      />

      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit.mutate();
        }}
        className="sti-card p-6 space-y-4"
      >
        {error && (
          <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-300">{error}</div>
        )}

        <div>
          <label className="block text-xs font-medium text-zinc-300 mb-1">Activity Title *</label>
          <input required className="sti-input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g. National CyberShield CTF 2026" />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-medium text-zinc-300 mb-1">Category Type</label>
            <select
              className="sti-select"
              value={form.category_type}
              onChange={(e) => {
                const nt = e.target.value;
                const first = (cats?.items || []).find((c) => c.category_type === nt);
                setForm({ ...form, category_type: nt, subcategory: first?.name || form.subcategory });
              }}
            >
              <option value="TECHNICAL">Technical</option>
              <option value="NON_TECHNICAL">Non-Technical</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-zinc-300 mb-1">Subcategory</label>
            <select className="sti-select" value={form.subcategory} onChange={(e) => setForm({ ...form, subcategory: e.target.value })}>
              {filteredCats.map((c) => (
                <option key={c.id} value={c.name}>{c.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-zinc-300 mb-1">Event Date *</label>
            <input type="date" required className="sti-input" value={form.event_date} onChange={(e) => setForm({ ...form, event_date: e.target.value })} />
          </div>
        </div>

        <div className={`grid grid-cols-1 gap-3 ${form.achievement === 'Winner' ? 'sm:grid-cols-4' : 'sm:grid-cols-3'}`}>
          <div>
            <label className="block text-xs font-medium text-zinc-300 mb-1">Organizer *</label>
            <input required className="sti-input" value={form.organizer} onChange={(e) => setForm({ ...form, organizer: e.target.value })} placeholder="e.g. IIT Madras" />
          </div>
          <div>
            <label className="block text-xs font-medium text-zinc-300 mb-1">Participation</label>
            <select className="sti-select" value={form.participation_type} onChange={(e) => setForm({ ...form, participation_type: e.target.value })}>
              <option value="Individual">Individual</option>
              <option value="Team">Team</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-zinc-300 mb-1">Achievement</label>
            <select
              className="sti-select"
              value={form.achievement}
              onChange={(e) => setForm({ ...form, achievement: e.target.value })}
            >
              <option value="Winner">Winner</option>
              <option value="Runner">Runner</option>
              <option value="Participant">Participant</option>
            </select>
          </div>
          {form.achievement === 'Winner' && (
            <div>
              <label className="block text-xs font-medium text-zinc-300 mb-1">Place *</label>
              <select
                required
                className="sti-select"
                value={form.winner_place}
                onChange={(e) => setForm({ ...form, winner_place: e.target.value })}
              >
                <option value="1st Place">1st Place</option>
                <option value="2nd Place">2nd Place</option>
                <option value="3rd Place">3rd Place</option>
                <option value="4th Place">4th Place</option>
                <option value="5th Place">5th Place</option>
                <option value="Top 10">Top 10</option>
              </select>
            </div>
          )}
        </div>

        <div>
          <label className="block text-xs font-medium text-zinc-300 mb-1">Skills Demonstrated (comma separated)</label>
          <input className="sti-input" value={form.skills_text} onChange={(e) => setForm({ ...form, skills_text: e.target.value })} placeholder="Cybersecurity, Python, Web Exploitation" />
        </div>

        <div>
          <label className="block text-xs font-medium text-zinc-300 mb-1">Description *</label>
          <textarea required rows={3} className="sti-input" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Describe your role, contribution, and outcomes..." />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-zinc-300 mb-1">Certificate Upload (PDF/PNG/JPG)</label>
            <label className="sti-btn-secondary w-full cursor-pointer">
              <Upload className="h-4 w-4" />
              {uploading ? 'Uploading...' : fileName ? fileName : 'Choose certificate file'}
              <input type="file" className="hidden" accept=".pdf,.png,.jpg,.jpeg,.webp,.doc,.docx" onChange={handleFile} />
            </label>
            {fileName && (
              <div className="mt-1.5 text-[11px] text-emerald-400 flex items-center gap-1">
                <CheckCircle2 className="h-3.5 w-3.5" /> Uploaded securely
              </div>
            )}
          </div>
          <div>
            <label className="block text-xs font-medium text-zinc-300 mb-1">External Evidence URL (Optional)</label>
            <input className="sti-input" value={form.external_url} onChange={(e) => setForm({ ...form, external_url: e.target.value })} placeholder="https://devpost.com/..." />
          </div>
        </div>

        <div className="rounded-lg border border-amber-500/25 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
          Note: AI performs an assistive check for completeness and duplicates only. Official approval requires human faculty verification.
        </div>

        <div className="flex justify-end gap-2 pt-2">
          <Link to="/student/activities" className="sti-btn-secondary">Cancel</Link>
          <button type="submit" disabled={submit.isPending} className="sti-btn-primary">
            {submit.isPending ? 'Submitting...' : 'Submit Activity'}
          </button>
        </div>
      </form>
    </div>
  );
}
