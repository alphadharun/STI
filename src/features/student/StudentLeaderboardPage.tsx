import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Medal, Trophy } from 'lucide-react';
import { api } from '@/services/api';
import { PageHeader, Badge, LoadingState, ErrorState } from '@/components/common/UI';

export function StudentLeaderboardPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['student-leaderboard'],
    queryFn: () => api.get<{ items: any[]; total: number }>('/students/leaderboard'),
  });

  if (isLoading) return <LoadingState label="Loading leaderboard..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  const items = data?.items || [];
  const top3 = items.slice(0, 3);

  const medalStyles = [
    'border-amber-300 bg-amber-50/70 text-amber-800',
    'border-zinc-300 bg-zinc-50 text-zinc-700',
    'border-orange-300 bg-orange-50/70 text-orange-800',
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Student Leaderboard"
        description="Rankings based on Faculty Verified activities, wins, and verified skills."
      />

      {/* Top 3 podium cards */}
      {top3.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {top3.map((row, idx) => (
            <div
              key={row.student_id}
              className={`sti-card p-5 space-y-3 border ${medalStyles[idx] || ''}`}
            >
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold">
                  {idx === 0 ? <Trophy className="h-4 w-4 text-amber-600" /> : <Medal className="h-4 w-4 text-zinc-600" />}
                  Rank #{row.rank}
                </span>
                {row.is_me && <Badge variant="violet">You</Badge>}
              </div>
              <div>
                <div className="text-base font-semibold text-zinc-900">{row.full_name}</div>
                <div className="text-xs text-zinc-500">{row.register_number} • Year {row.academic_year}-{row.section}</div>
              </div>
              <div className="flex items-baseline justify-between pt-2 border-t border-border/60">
                <span className="text-2xl font-bold text-violet-600">{row.points} <span className="text-xs font-medium text-zinc-500">pts</span></span>
                <span className="text-xs text-zinc-500">{row.verified_activities} verified</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Full leaderboard table */}
      <div className="sti-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-elevated/60 text-[11px] uppercase tracking-wider text-zinc-400">
              <tr>
                <th className="text-left px-4 py-2.5">Rank</th>
                <th className="text-left px-4 py-2.5">Student</th>
                <th className="text-left px-4 py-2.5">Year / Sec</th>
                <th className="text-left px-4 py-2.5">Verified Activities</th>
                <th className="text-left px-4 py-2.5">Verified Skills</th>
                <th className="text-left px-4 py-2.5">Wins</th>
                <th className="text-right px-4 py-2.5">Points</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {items.map((r) => (
                <tr key={r.student_id} className={r.is_me ? 'bg-violet-500/[0.06]' : 'hover:bg-elevated/40'}>
                  <td className="px-4 py-3 font-semibold text-zinc-900">#{r.rank}</td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-zinc-100">{r.full_name}</span>
                      {r.is_me && <Badge variant="violet">You</Badge>}
                    </div>
                    <div className="text-xs text-zinc-500">{r.register_number}</div>
                  </td>
                  <td className="px-4 py-3 text-zinc-400">Year {r.academic_year}-{r.section}</td>
                  <td className="px-4 py-3 text-zinc-200 font-medium">{r.verified_activities}</td>
                  <td className="px-4 py-3 text-zinc-300">{r.verified_skills}</td>
                  <td className="px-4 py-3 text-zinc-300">{r.wins}</td>
                  <td className="px-4 py-3 text-right font-bold text-violet-600">{r.points}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
