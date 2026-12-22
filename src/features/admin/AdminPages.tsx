import React, { useEffect, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Plus, Save, CheckCircle2 } from 'lucide-react';
import { api } from '@/services/api';
import { PageHeader, Badge, StatusBadge, LoadingState } from '@/components/common/UI';

export function AdminUsersPage() {
  const qc = useQueryClient();
  const [roleFilter, setRoleFilter] = useState('');
  const [newUser, setNewUser] = useState({ full_name: '', email: '', role: 'FACULTY', password: 'Password123!' });
  const [err, setErr] = useState<string | null>(null);
  const { data, isLoading } = useQuery({
    queryKey: ['admin-users', roleFilter],
    queryFn: () => api.get<{ items: any[] }>(`/admin/users${roleFilter ? `?role=${roleFilter}` : ''}`),
  });

  const createUser = useMutation({
    mutationFn: () => api.post('/admin/users', newUser),
    onSuccess: () => {
      setNewUser({ full_name: '', email: '', role: 'FACULTY', password: 'Password123!' });
      setErr(null);
      qc.invalidateQueries({ queryKey: ['admin-users'] });
    },
    onError: (e: any) => setErr(e.message),
  });

  const toggleActive = useMutation({
    mutationFn: ({ id, is_active }: { id: string; is_active: boolean }) =>
      api.patch(`/admin/users/${id}`, { is_active }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin-users'] }),
  });

  if (isLoading) return <LoadingState label="Loading users..." />;
  const users = data?.items || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="User Management"
        description="Manage Student, Faculty, and Admin accounts. Only 3 primary roles exist on STI."
        actions={
          <select value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)} className="sti-select w-40">
            <option value="">All Roles</option>
            <option value="STUDENT">Student</option>
            <option value="FACULTY">Faculty</option>
            <option value="ADMIN">Admin</option>
          </select>
        }
      />

      <form
        onSubmit={(e) => {
          e.preventDefault();
          createUser.mutate();
        }}
        className="sti-card p-4 grid grid-cols-1 md:grid-cols-5 gap-3 items-end"
      >
        <div>
          <label className="block text-xs font-medium text-zinc-400 mb-1">Full Name</label>
          <input required className="sti-input" value={newUser.full_name} onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })} placeholder="Dr. Suresh Kumar" />
        </div>
        <div>
          <label className="block text-xs font-medium text-zinc-400 mb-1">Email</label>
          <input type="email" required className="sti-input" value={newUser.email} onChange={(e) => setNewUser({ ...newUser, email: e.target.value })} placeholder="suresh@sti.edu" />
        </div>
        <div>
          <label className="block text-xs font-medium text-zinc-400 mb-1">Role</label>
          <select className="sti-select" value={newUser.role} onChange={(e) => setNewUser({ ...newUser, role: e.target.value })}>
            <option value="STUDENT">Student</option>
            <option value="FACULTY">Faculty</option>
            <option value="ADMIN">Admin</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-zinc-400 mb-1">Temp Password</label>
          <input type="password" required minLength={8} className="sti-input" value={newUser.password} onChange={(e) => setNewUser({ ...newUser, password: e.target.value })} />
        </div>
        <button type="submit" disabled={createUser.isPending} className="sti-btn-primary">
          <Plus className="h-4 w-4" /> Provision User
        </button>
        {err && <div className="md:col-span-5 text-xs text-red-400">{err}</div>}
      </form>

      <div className="sti-card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-elevated/50 text-[11px] uppercase tracking-wider text-zinc-400">
            <tr>
              <th className="text-left px-4 py-2.5">Name</th>
              <th className="text-left px-4 py-2.5">Email</th>
              <th className="text-left px-4 py-2.5">Role</th>
              <th className="text-left px-4 py-2.5">Status</th>
              <th className="text-right px-4 py-2.5">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {users.map((u) => (
              <tr key={u.id} className="hover:bg-elevated/40">
                <td className="px-4 py-3 font-medium text-zinc-100">{u.full_name}</td>
                <td className="px-4 py-3 text-zinc-400">{u.email}</td>
                <td className="px-4 py-3"><Badge variant={u.role === 'ADMIN' ? 'violet' : u.role === 'FACULTY' ? 'info' : 'neutral'}>{u.role}</Badge></td>
                <td className="px-4 py-3"><StatusBadge status={u.is_active ? 'Active' : 'Inactive'} /></td>
                <td className="px-4 py-3 text-right">
                  <button
                    onClick={() => toggleActive.mutate({ id: u.id, is_active: !u.is_active })}
                    className="sti-btn-secondary text-xs py-1"
                  >
                    {u.is_active ? 'Deactivate' : 'Activate'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function AdminDepartmentsPage() {
  const qc = useQueryClient();
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const { data, isLoading } = useQuery({ queryKey: ['admin-depts'], queryFn: () => api.get<{ items: any[] }>('/admin/departments') });
  const { data: acConfig } = useQuery({ queryKey: ['academic-config'], queryFn: () => api.get('/admin/academic-config') });

  const create = useMutation({
    mutationFn: () => api.post('/admin/departments', { code, name }),
    onSuccess: () => {
      setCode('');
      setName('');
      qc.invalidateQueries({ queryKey: ['admin-depts'] });
    },
  });

  if (isLoading) return <LoadingState label="Loading departments..." />;

  return (
    <div className="space-y-6">
      <PageHeader title="Departments & Academic Configuration" description="Configure departments, academic batches, and semesters." />
      <form
        onSubmit={(e) => {
          e.preventDefault();
          create.mutate();
        }}
        className="sti-card p-4 grid grid-cols-1 sm:grid-cols-3 gap-3 items-end"
      >
        <div>
          <label className="block text-xs font-medium text-zinc-400 mb-1">Code</label>
          <input required className="sti-input" value={code} onChange={(e) => setCode(e.target.value)} placeholder="MECH" />
        </div>
        <div>
          <label className="block text-xs font-medium text-zinc-400 mb-1">Department Name</label>
          <input required className="sti-input" value={name} onChange={(e) => setName(e.target.value)} placeholder="Mechanical Engineering" />
        </div>
        <button type="submit" className="sti-btn-primary"><Plus className="h-4 w-4" /> Add Department</button>
      </form>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {(data?.items || []).map((d) => (
          <div key={d.id} className="sti-card p-4 space-y-1">
            <Badge variant="violet">{d.code}</Badge>
            <div className="text-sm font-semibold text-zinc-100 pt-1">{d.name}</div>
            <div className="text-xs text-zinc-500">{d.description || 'Active academic department'}</div>
          </div>
        ))}
      </div>

      {acConfig && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="sti-card p-4 space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">Academic Batches</h3>
            <div className="flex flex-wrap gap-2">
              {acConfig.batches.map((b: any) => <Badge key={b.id}>{b.name}</Badge>)}
            </div>
          </div>
          <div className="sti-card p-4 space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">Semesters</h3>
            <div className="flex flex-wrap gap-2">
              {acConfig.semesters.map((s: any) => <Badge key={s.id}>{s.name}</Badge>)}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export function AdminCategoriesPage() {
  const qc = useQueryClient();
  const [name, setName] = useState('');
  const [type, setType] = useState('TECHNICAL');
  const [kind, setKind] = useState('event');
  const { data: evCats } = useQuery({ queryKey: ['event-categories'], queryFn: () => api.get<{ items: any[] }>('/events/categories') });

  const create = useMutation({
    mutationFn: () => api.post('/admin/categories', { name, category_type: type, kind }),
    onSuccess: () => {
      setName('');
      qc.invalidateQueries({ queryKey: ['event-categories'] });
    },
  });

  const tech = (evCats?.items || []).filter((c) => c.category_type === 'TECHNICAL');
  const nonTech = (evCats?.items || []).filter((c) => c.category_type === 'NON_TECHNICAL');

  return (
    <div className="space-y-6">
      <PageHeader title="Categories Configuration" description="Manage technical and non-technical skill, activity, and event categories." />
      <form
        onSubmit={(e) => {
          e.preventDefault();
          create.mutate();
        }}
        className="sti-card p-4 grid grid-cols-1 sm:grid-cols-4 gap-3 items-end"
      >
        <div>
          <label className="block text-xs font-medium text-zinc-400 mb-1">Category Name</label>
          <input required className="sti-input" value={name} onChange={(e) => setName(e.target.value)} placeholder="Quantum Computing" />
        </div>
        <div>
          <label className="block text-xs font-medium text-zinc-400 mb-1">Type</label>
          <select className="sti-select" value={type} onChange={(e) => setType(e.target.value)}>
            <option value="TECHNICAL">Technical</option>
            <option value="NON_TECHNICAL">Non-Technical</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-zinc-400 mb-1">Apply To</label>
          <select className="sti-select" value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="event">Event Category</option>
            <option value="activity">Activity Category</option>
            <option value="skill">Skill Category</option>
          </select>
        </div>
        <button type="submit" className="sti-btn-primary"><Plus className="h-4 w-4" /> Add Category</button>
      </form>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="sti-card p-4 space-y-3">
          <h3 className="text-sm font-semibold text-zinc-100">Technical Categories ({tech.length})</h3>
          <div className="flex flex-wrap gap-1.5">
            {tech.map((c) => <Badge key={c.id} variant="violet">{c.name}</Badge>)}
          </div>
        </div>
        <div className="sti-card p-4 space-y-3">
          <h3 className="text-sm font-semibold text-zinc-100">Non-Technical Categories ({nonTech.length})</h3>
          <div className="flex flex-wrap gap-1.5">
            {nonTech.map((c) => <Badge key={c.id} variant="info">{c.name}</Badge>)}
          </div>
        </div>
      </div>
    </div>
  );
}

export function AdminAIConfigPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({ queryKey: ['ai-config'], queryFn: () => api.get('/admin/ai-config') });
  const [form, setForm] = useState({
    weight_experience: 0.4,
    weight_skills: 0.25,
    weight_achievements: 0.2,
    weight_recency: 0.1,
    weight_reliability: 0.05,
    model_name: 'sti-hybrid-semantic-v1',
  });
  const [saved, setSaved] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (data) {
      setForm({
        weight_experience: data.weight_experience,
        weight_skills: data.weight_skills,
        weight_achievements: data.weight_achievements,
        weight_recency: data.weight_recency,
        weight_reliability: data.weight_reliability,
        model_name: data.model_name,
      });
    }
  }, [data]);

  const update = useMutation({
    mutationFn: () => api.put('/admin/ai-config', form),
    onSuccess: () => {
      setErr(null);
      setSaved(true);
      qc.invalidateQueries({ queryKey: ['ai-config'] });
      setTimeout(() => setSaved(false), 3000);
    },
    onError: (e: any) => setErr(e.message),
  });

  if (isLoading) return <LoadingState label="Loading AI configuration..." />;
  const total =
    Number(form.weight_experience) +
    Number(form.weight_skills) +
    Number(form.weight_achievements) +
    Number(form.weight_recency) +
    Number(form.weight_reliability);

  return (
    <div className="space-y-6 max-w-3xl">
      <PageHeader title="AI Configuration" description="Configure explainable matching weights (must sum to 1.00) and verification status options." />

      <form
        onSubmit={(e) => {
          e.preventDefault();
          update.mutate();
        }}
        className="sti-card p-6 space-y-5"
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[
            ['weight_experience', 'Relevant Event Experience'],
            ['weight_skills', 'Required Skills'],
            ['weight_achievements', 'Verified Achievements'],
            ['weight_recency', 'Recency'],
            ['weight_reliability', 'Verification Reliability'],
          ].map(([key, label]) => (
            <div key={key}>
              <label className="block text-xs font-medium text-zinc-300 mb-1">
                {label} ({Math.round((form as any)[key] * 100)}%)
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                max="1"
                className="sti-input"
                value={(form as any)[key]}
                onChange={(e) => setForm({ ...form, [key]: Number(e.target.value) })}
              />
            </div>
          ))}
          <div>
            <label className="block text-xs font-medium text-zinc-300 mb-1">Model Profile</label>
            <input className="sti-input" value={form.model_name} onChange={(e) => setForm({ ...form, model_name: e.target.value })} />
          </div>
        </div>

        <div className="flex items-center justify-between text-xs">
          <span className={Math.abs(total - 1) > 0.02 ? 'text-red-400' : 'text-emerald-400'}>
            Total Weight Sum: {total.toFixed(2)} (target: 1.00)
          </span>
          {saved && <span className="text-emerald-400 flex items-center gap-1"><CheckCircle2 className="h-4 w-4" /> Saved</span>}
          {err && <span className="text-red-400">{err}</span>}
        </div>

        <button type="submit" disabled={update.isPending} className="sti-btn-primary">
          <Save className="h-4 w-4" /> Save AI Weights
        </button>
      </form>

      {data?.change_history?.length > 0 && (
        <div className="sti-card p-5 space-y-2">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">Configuration Change History</h3>
          {data.change_history.map((h: any, idx: number) => (
            <div key={idx} className="text-xs py-2 border-b border-border/50 last:border-0 flex justify-between gap-4">
              <span className="text-zinc-300">{h.summary}</span>
              <span className="text-zinc-500 whitespace-nowrap">{h.actor}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function AdminAuditLogsPage() {
  const { data, isLoading } = useQuery({ queryKey: ['audit-logs'], queryFn: () => api.get<{ items: any[] }>('/admin/audit-logs') });
  if (isLoading) return <LoadingState label="Loading audit logs..." />;
  const items = data?.items || [];

  return (
    <div className="space-y-6">
      <PageHeader title="Audit Logs" description="Immutable log of logins, submissions, verification decisions, matching runs, and config changes." />
      <div className="sti-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-elevated/50 text-[11px] uppercase tracking-wider text-zinc-400">
              <tr>
                <th className="text-left px-4 py-2.5">Action</th>
                <th className="text-left px-4 py-2.5">Actor</th>
                <th className="text-left px-4 py-2.5">Entity</th>
                <th className="text-left px-4 py-2.5">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {items.map((l) => (
                <tr key={l.id} className="hover:bg-elevated/40">
                  <td className="px-4 py-3"><Badge variant="violet">{l.action}</Badge></td>
                  <td className="px-4 py-3 text-xs text-zinc-300">{l.actor_email || 'system'} ({l.actor_role || 'SYSTEM'})</td>
                  <td className="px-4 py-3 text-xs text-zinc-400">{l.entity_type}</td>
                  <td className="px-4 py-3 text-xs text-zinc-500">{l.created_at ? new Date(l.created_at).toLocaleString() : ''}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
