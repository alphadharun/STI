import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Calendar, Check, Image as ImageIcon, MapPin, Users, X } from 'lucide-react';
import { API_BASE, api } from '@/services/api';
import { PageHeader, Badge, StatusBadge, LoadingState, EmptyState } from '@/components/common/UI';

function resolvePosterSrc(posterUrl?: string | null): string | null {
  if (!posterUrl) return null;
  if (posterUrl.startsWith('http://') || posterUrl.startsWith('https://')) return posterUrl;
  if (posterUrl.startsWith('/api/v1/')) {
    return `${API_BASE}${posterUrl.replace(/^\/api\/v1/, '')}`;
  }
  return posterUrl;
}

export function StudentEventsPage() {
  const [selectedEvent, setSelectedEvent] = useState<any>(null);
  const { data, isLoading } = useQuery({
    queryKey: ['events-list'],
    queryFn: () => api.get<{ items: any[] }>('/events'),
  });

  if (isLoading) return <LoadingState label="Loading event opportunities..." />;
  const events = data?.items || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Event Opportunities"
        description="Upcoming technical and non-technical events open for IT students. Click any event to view full details."
      />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {events.map((ev) => {
          const src = resolvePosterSrc(ev.poster_url);
          return (
            <div
              key={ev.id}
              onClick={() => setSelectedEvent(ev)}
              className="sti-card overflow-hidden flex flex-col justify-between cursor-pointer hover:border-violet-400 transition-colors"
            >
              {src && (
                <div className="h-36 w-full bg-elevated overflow-hidden border-b border-border">
                  <img src={src} alt={ev.title} className="w-full h-full object-cover" />
                </div>
              )}
              <div className="p-5 flex-1 flex flex-col justify-between gap-4">
                <div className="space-y-2.5">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-base font-semibold text-zinc-100">{ev.title}</h3>
                      <div className="text-xs text-zinc-500 mt-0.5">{ev.organizer}</div>
                    </div>
                    <Badge variant={ev.category_type === 'TECHNICAL' ? 'violet' : 'info'}>{ev.subcategory}</Badge>
                  </div>
                  <p className="text-xs text-zinc-400 leading-relaxed line-clamp-2">{ev.description}</p>
                  <div className="flex flex-wrap gap-1.5">
                    {(ev.required_skills || []).map((sk: string) => (
                      <Badge key={sk} variant="neutral">{sk}</Badge>
                    ))}
                  </div>
                  <div className="grid grid-cols-2 gap-2 pt-2 text-[11px] text-zinc-400">
                    <div className="flex items-center gap-1"><Calendar className="h-3.5 w-3.5" /> {ev.event_date}</div>
                    <div className="flex items-center gap-1"><MapPin className="h-3.5 w-3.5" /> <span className="truncate">{ev.location}</span></div>
                  </div>
                </div>
                <div className="flex items-center justify-between pt-3 border-t border-border">
                  <span className="text-[11px] text-zinc-500">Deadline: {ev.application_deadline}</span>
                  <span className="text-xs font-medium text-violet-600">View Details →</span>
                </div>
              </div>
            </div>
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
              <div className="h-24 w-full bg-elevated border-b border-border flex items-center justify-between px-6">
                <div className="flex items-center gap-2 text-zinc-400 text-xs">
                  <ImageIcon className="h-5 w-5" /> Event Details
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
                <Badge variant={selectedEvent.category_type === 'TECHNICAL' ? 'violet' : 'info'}>{selectedEvent.subcategory}</Badge>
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

              <div className="flex items-center justify-end gap-2 pt-3 border-t border-border">
                <button onClick={() => setSelectedEvent(null)} className="sti-btn-secondary text-xs">Close</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export function StudentApplicationsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['my-applications'],
    queryFn: () => api.get<{ items: any[] }>('/events/my/applications'),
  });
  if (isLoading) return <LoadingState label="Loading applications..." />;
  const items = data?.items || [];

  return (
    <div className="space-y-6">
      <PageHeader title="My Applications" description="Track events you have applied for." />
      {items.length === 0 ? (
        <EmptyState title="No applications yet" description="Browse Event Opportunities to apply for upcoming competitions." />
      ) : (
        <div className="sti-card overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-elevated/50 text-[11px] uppercase tracking-wider text-zinc-400">
              <tr>
                <th className="text-left px-4 py-2.5">Event</th>
                <th className="text-left px-4 py-2.5">Category</th>
                <th className="text-left px-4 py-2.5">Event Date</th>
                <th className="text-left px-4 py-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {items.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-3 font-medium text-zinc-100">{r.event_title}</td>
                  <td className="px-4 py-3"><Badge>{r.subcategory}</Badge></td>
                  <td className="px-4 py-3 text-zinc-400">{r.event_date}</td>
                  <td className="px-4 py-3"><StatusBadge status={r.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export function StudentInvitationsPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ['my-invitations'],
    queryFn: () => api.get<{ items: any[] }>('/events/my/invitations'),
  });
  const respond = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      api.post(`/events/invitations/${id}/respond`, { status }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['my-invitations'] });
      qc.invalidateQueries({ queryKey: ['student-dashboard'] });
    },
  });

  if (isLoading) return <LoadingState label="Loading invitations..." />;
  const items = data?.items || [];

  return (
    <div className="space-y-6">
      <PageHeader title="Event Invitations" description="Respond to invitations sent by faculty based on your verified profile." />
      {items.length === 0 ? (
        <EmptyState title="No invitations yet" description="Faculty invitations will appear here when you are selected for an event." />
      ) : (
        <div className="space-y-3">
          {items.map((inv) => (
            <div key={inv.id} className="sti-card p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-semibold text-zinc-100">{inv.event_title}</h3>
                  <Badge variant="violet">{inv.role_label || 'Participant'}</Badge>
                </div>
                <p className="text-xs text-zinc-400 mt-1">{inv.message}</p>
                <div className="text-[11px] text-zinc-500 mt-1.5">{inv.event_date} • {inv.location}</div>
              </div>
              <div className="flex items-center gap-2">
                {inv.status === 'Pending' ? (
                  <>
                    <button onClick={() => respond.mutate({ id: inv.id, status: 'Accepted' })} className="sti-btn-primary text-xs py-1.5">
                      <Check className="h-3.5 w-3.5" /> Accept
                    </button>
                    <button onClick={() => respond.mutate({ id: inv.id, status: 'Declined' })} className="sti-btn-secondary text-xs py-1.5">
                      <X className="h-3.5 w-3.5" /> Decline
                    </button>
                  </>
                ) : (
                  <StatusBadge status={inv.status} />
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function StudentHistoryPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['my-history'],
    queryFn: () => api.get<{ items: any[] }>('/events/my/participation-history'),
  });
  if (isLoading) return <LoadingState label="Loading history..." />;
  const items = data?.items || [];

  return (
    <div className="space-y-6">
      <PageHeader title="History" description="All Faculty Verified activities, completed event allocations, and evaluations." />
      {items.length === 0 ? (
        <EmptyState title="No history records yet" description="Once your submitted activities are Faculty Verified or you complete events, they will appear here." />
      ) : (
        <div className="sti-card overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-elevated/50 text-[11px] uppercase tracking-wider text-zinc-400">
              <tr>
                <th className="text-left px-4 py-2.5">Activity / Event</th>
                <th className="text-left px-4 py-2.5">Type</th>
                <th className="text-left px-4 py-2.5">Date</th>
                <th className="text-left px-4 py-2.5">Outcome</th>
                <th className="text-left px-4 py-2.5">Remarks / Feedback</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {items.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-3">
                    <div className="font-medium text-zinc-100">{r.event_title}</div>
                    <div className="text-xs text-zinc-500">{r.subcategory} • {r.role_label || 'Participant'}</div>
                  </td>
                  <td className="px-4 py-3"><Badge variant={r.source === 'Activity' ? 'violet' : 'info'}>{r.source || 'Event'}</Badge></td>
                  <td className="px-4 py-3 text-zinc-400 whitespace-nowrap">{r.event_date}</td>
                  <td className="px-4 py-3"><StatusBadge status={r.outcome || r.status} /></td>
                  <td className="px-4 py-3 text-xs text-zinc-400">{r.feedback || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
