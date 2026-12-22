import React from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Bell, CheckCheck } from 'lucide-react';
import { api } from '@/services/api';
import { PageHeader, LoadingState, EmptyState, Badge } from '@/components/common/UI';

export function NotificationsPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ['notifications'],
    queryFn: () => api.get<{ unread_count: number; items: any[] }>('/notifications'),
  });

  const markRead = useMutation({
    mutationFn: (id: string) => api.post(`/notifications/${id}/read`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['notifications'] });
      qc.invalidateQueries({ queryKey: ['notifications-badge'] });
    },
  });

  const markAll = useMutation({
    mutationFn: () => api.post('/notifications/read-all'),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['notifications'] });
      qc.invalidateQueries({ queryKey: ['notifications-badge'] });
    },
  });

  if (isLoading) return <LoadingState label="Loading notifications..." />;
  const items = data?.items || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Notifications"
        description={`${data?.unread_count || 0} unread alerts across your STI account`}
        actions={
          items.length > 0 && (
            <button onClick={() => markAll.mutate()} className="sti-btn-secondary text-xs">
              <CheckCheck className="h-4 w-4" /> Mark all read
            </button>
          )
        }
      />

      {items.length === 0 ? (
        <EmptyState title="All caught up" description="You have no notifications right now." />
      ) : (
        <div className="space-y-2.5">
          {items.map((n) => (
            <div
              key={n.id}
              className={`sti-card p-4 flex items-start justify-between gap-4 ${
                n.is_read ? 'opacity-70' : 'border-violet-500/30 bg-violet-500/[0.04]'
              }`}
            >
              <div className="flex items-start gap-3">
                <div className="h-8 w-8 rounded-lg bg-elevated border border-border flex items-center justify-center shrink-0">
                  <Bell className={`h-4 w-4 ${n.is_read ? 'text-zinc-500' : 'text-violet-400'}`} />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium text-zinc-100">{n.title}</span>
                    {!n.is_read && <Badge variant="violet">New</Badge>}
                  </div>
                  <p className="text-xs text-zinc-400 mt-1">{n.message}</p>
                  <p className="text-[11px] text-zinc-500 mt-1.5">
                    {n.created_at ? new Date(n.created_at).toLocaleString() : ''}
                  </p>
                </div>
              </div>
              {!n.is_read && (
                <button onClick={() => markRead.mutate(n.id)} className="sti-btn-ghost text-xs shrink-0">
                  Mark read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
