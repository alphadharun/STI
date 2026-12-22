import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { AlertCircle, Calendar, CheckCircle2, Image as ImageIcon, MapPin, Plus, Upload, Users, X } from 'lucide-react';
import { API_BASE, api } from '@/services/api';
import { PageHeader, Badge, StatusBadge, LoadingState } from '@/components/common/UI';

function resolvePosterSrc(posterUrl?: string | null): string | null {
  if (!posterUrl) return null;
  if (posterUrl.startsWith('http://') || posterUrl.startsWith('https://')) return posterUrl;
  if (posterUrl.startsWith('/api/v1/')) {
    return `${API_BASE}${posterUrl.replace(/^\/api\/v1/, '')}`;
  }
  return posterUrl;
}

export function FacultyEventsPage() {
  const qc = useQueryClient();
  const [showCreate, setShowCreate] = useState(false);
  const [selectedEvent, setSelectedEvent] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [uploadingPoster, setUploadingPoster] = useState(false);
  const [posterFileName, setPosterFileName] = useState<string | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ['faculty-events'],
    queryFn: () => api.get<{ items: any[] }>('/events'),
  });
  const { data: cats } = useQuery({
    queryKey: ['event-categories'],
    queryFn: () => api.get<{ items: any[] }>('/events/categories'),
  });

  const [form, setForm] = useState({
    title: '',
    description: '',
    category_type: 'TECHNICAL',
    subcategory: 'Hackathons',
    organizer: 'STI Innovation Cell',
    event_date: new Date(Date.now() + 20 * 86400000).toISOString().split('T')[0],
    application_deadline: new Date(Date.now() + 12 * 86400000).toISOString().split('T')[0],
    location: 'Main Auditorium',
    poster_url: '',
    required_skills: 'Python, React',
    participation_type: 'Team',
    min_team_size: 2,
    max_team_size: 4,
    available_positions: 16,
  });

  const handlePosterUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setUploadingPoster(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append('file', f);
      const res = await api.post('/activities/upload-evidence', fd);
      setForm((prev) => ({ ...prev, poster_url: `/api/v1/events/poster/${res.file_id}` }));
      setPosterFileName(res.original_filename);
    } catch (err: any) {
      setError(err.message || 'Could not upload poster image.');
    } finally {
      setUploadingPoster(false);
    }
  };

  const create = useMutation({
    mutationFn: () =>
      api.post('/events', {
        ...form,
        poster_url: form.poster_url || null,
        required_skills: form.required_skills.split(',').map((s) => s.trim()).filter(Boolean),
        min_team_size: Number(form.min_team_size),
        max_team_size: Math.max(Number(form.min_team_size), Number(form.max_team_size)),
        available_positions: Number(form.available_positions),
      }),
    onSuccess: (created: any) => {
      setShowCreate(false);
      setError(null);
      setPosterFileName(null);
      setSuccess(`Event "${created.title}" published successfully.`);
      setForm({
        ...form,
        title: '',
        description: '',
        poster_url: '',
      });
      qc.invalidateQueries({ queryKey: ['faculty-events'] });
      qc.invalidateQueries({ queryKey: ['events-list'] });
      qc.invalidateQueries({ queryKey: ['analytics-overview'] });
      setTimeout(() => setSuccess(null), 4000);
    },
    onError: (err: any) => {
      setError(err.message || 'Failed to create event. Please check all fields.');
    },
  });

  if (isLoading) return <LoadingState label="Loading events..." />;
  const events = data?.items || [];
  const filteredCats = (cats?.items || []).filter((c) => c.category_type === form.category_type);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Event Management"
        description="Create events with posters, venue, date, and description. Click any event card to view full details."
        actions={
          <button
            onClick={() => {
              setError(null);
              setPosterFileName(null);
              setShowCreate(true);
            }}
            className="sti-btn-primary"
          >
            <Plus className="h-4 w-4" /> Create Event
          </button>
        }
      />

      {success && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-700 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 shrink-0" /> {success}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {events.map((ev) => {
          const src = resolvePosterSrc(ev.poster_url);
          return (
            <button
              type="button"
              key={ev.id}
              onClick={() => setSelectedEvent(ev)}
              className="sti-card overflow-hidden text-left hover:border-violet-400 transition-colors flex flex-col"
            >
              {src && (
                <div className="h-36 w-full bg-elevated overflow-hidden border-b border-border">
                  <img src={src} alt={ev.title} className="w-full h-full object-cover" />
                </div>
              )}
              <div className="p-5 space-y-3 flex-1 flex flex-col justify-between w-full">
                <div className="space-y-2.5">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-base font-semibold text-zinc-100">{ev.title}</h3>
                      <div className="text-xs text-zinc-500">{ev.organizer} • {ev.event_date}</div>
                    </div>
                    <div className="flex items-center gap-1.5 shrink-0">
                      <Badge variant="violet">{ev.subcategory}</Badge>
                      <StatusBadge status={ev.status} />
                    </div>
                  </div>
                  <p className="text-xs text-zinc-400 line-clamp-2">{ev.description}</p>
                  <div className="flex flex-wrap gap-1">
                    {(ev.required_skills || []).map((sk: string) => <Badge key={sk}>{sk}</Badge>)}
                  </div>
                </div>
                <div className="flex items-center justify-end pt-2 border-t border-border text-xs">
                  <span className="text-violet-600 font-medium">View Details →</span>
                </div>
              </div>
            </button>
          );
        })}
      </div>

      {/* Event Details Modal */}
      {selectedEvent && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4" onClick={() => setSelectedEvent(null)}>
          <div
            className="w-full max-w-2xl sti-card bg-white overflow-hidden max-h-[90vh] overflow-y-auto shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            {resolvePosterSrc(selectedEvent.poster_url) ? (
              <div className="h-60 w-full bg-elevated overflow-hidden border-b border-border relative">
                <img src={resolvePosterSrc(selectedEvent.poster_url)!} alt={selectedEvent.title} className="w-full h-full object-cover" />
                <button
                  onClick={() => setSelectedEvent(null)}
                  className="absolute top-3 right-3 h-8 w-8 rounded-full bg-white/90 hover:bg-white border border-border flex items-center justify-center text-zinc-700"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            ) : (
              <div className="h-28 w-full bg-elevated border-b border-border flex items-center justify-between px-6">
                <div className="flex items-center gap-2 text-zinc-400 text-xs">
                  <ImageIcon className="h-5 w-5" /> No poster uploaded
                </div>
                <button onClick={() => setSelectedEvent(null)} className="text-zinc-500 hover:text-zinc-900">
                  <X className="h-4 w-4" />
                </button>
              </div>
            )}

            <div className="p-6 space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 className="text-xl font-semibold text-zinc-900">{selectedEvent.title}</h2>
                  <p className="text-xs text-zinc-500 mt-0.5">Organized by {selectedEvent.organizer}</p>
                </div>
                <div className="flex items-center gap-1.5 shrink-0">
                  <Badge variant="violet">{selectedEvent.subcategory}</Badge>
                  <StatusBadge status={selectedEvent.status} />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                <div className="sti-elevated p-3 flex items-center gap-2">
                  <MapPin className="h-4 w-4 text-violet-600 shrink-0" />
                  <div>
                    <div className="text-zinc-500">Venue Location</div>
                    <div className="font-medium text-zinc-900">{selectedEvent.location}</div>
                  </div>
                </div>
                <div className="sti-elevated p-3 flex items-center gap-2">
                  <Calendar className="h-4 w-4 text-violet-600 shrink-0" />
                  <div>
                    <div className="text-zinc-500">Event Date</div>
                    <div className="font-medium text-zinc-900">{selectedEvent.event_date}</div>
                  </div>
                </div>
                <div className="sti-elevated p-3 flex items-center gap-2">
                  <Users className="h-4 w-4 text-violet-600 shrink-0" />
                  <div>
                    <div className="text-zinc-500">Application Deadline</div>
                    <div className="font-medium text-zinc-900">{selectedEvent.application_deadline}</div>
                  </div>
                </div>
              </div>

              <div className="space-y-1.5">
                <div className="text-xs font-semibold uppercase tracking-wider text-zinc-500">Description</div>
                <p className="text-sm text-zinc-700 leading-relaxed">{selectedEvent.description}</p>
              </div>

              {(selectedEvent.required_skills || []).length > 0 && (
                <div className="space-y-1.5">
                  <div className="text-xs font-semibold uppercase tracking-wider text-zinc-500">Required Skills</div>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedEvent.required_skills.map((sk: string) => <Badge key={sk} variant="violet">{sk}</Badge>)}
                  </div>
                </div>
              )}

              <div className="flex justify-end pt-2 border-t border-border">
                <button onClick={() => setSelectedEvent(null)} className="sti-btn-secondary text-xs">Close</button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Create Event Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setError(null);
              if (form.application_deadline > form.event_date) {
                setError('Application deadline must be on or before the event date.');
                return;
              }
              create.mutate();
            }}
            className="w-full max-w-xl sti-card bg-white p-6 space-y-4 max-h-[90vh] overflow-y-auto"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-zinc-900">Create New Event</h2>
              <button type="button" onClick={() => setShowCreate(false)} className="text-zinc-400 hover:text-zinc-900"><X className="h-4 w-4" /></button>
            </div>

            {error && (
              <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-700 flex items-center gap-2">
                <AlertCircle className="h-4 w-4 shrink-0" /> {error}
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-zinc-600 mb-1">Event Name *</label>
              <input required minLength={2} className="sti-input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g. Campus Code Sprint 2027" />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-zinc-600 mb-1">Event Poster (Image Upload)</label>
                <label className="sti-btn-secondary w-full cursor-pointer text-xs truncate">
                  <Upload className="h-3.5 w-3.5 shrink-0" />
                  <span className="truncate">{uploadingPoster ? 'Uploading...' : posterFileName || 'Upload poster image'}</span>
                  <input type="file" className="hidden" accept="image/png,image/jpeg,image/webp" onChange={handlePosterUpload} />
                </label>
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-600 mb-1">Or Poster Image URL</label>
                <input className="sti-input" value={form.poster_url} onChange={(e) => setForm({ ...form, poster_url: e.target.value })} placeholder="https://.../poster.png" />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-zinc-600 mb-1">Type</label>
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
                <label className="block text-xs font-medium text-zinc-600 mb-1">Subcategory</label>
                <select className="sti-select" value={form.subcategory} onChange={(e) => setForm({ ...form, subcategory: e.target.value })}>
                  {filteredCats.map((c) => (
                    <option key={c.id} value={c.name}>{c.name}</option>
                  ))}
                </select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-zinc-600 mb-1">Organizer *</label>
                <input required className="sti-input" value={form.organizer} onChange={(e) => setForm({ ...form, organizer: e.target.value })} />
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-600 mb-1">Venue Location *</label>
                <input required className="sti-input" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} placeholder="e.g. Main Auditorium, Block A" />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-zinc-600 mb-1">Description *</label>
              <textarea required minLength={3} rows={3} className="sti-input" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Describe the competition format, rules, and highlights..." />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-zinc-600 mb-1">Event Date *</label>
                <input type="date" required className="sti-input" value={form.event_date} onChange={(e) => setForm({ ...form, event_date: e.target.value })} />
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-600 mb-1">Application Deadline *</label>
                <input type="date" required className="sti-input" value={form.application_deadline} onChange={(e) => setForm({ ...form, application_deadline: e.target.value })} />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-zinc-600 mb-1">Required Skills (comma separated)</label>
              <input className="sti-input" value={form.required_skills} onChange={(e) => setForm({ ...form, required_skills: e.target.value })} />
            </div>

            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowCreate(false)} className="sti-btn-secondary">Cancel</button>
              <button type="submit" disabled={create.isPending || uploadingPoster} className="sti-btn-primary">
                {create.isPending ? 'Publishing...' : 'Publish Event'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
