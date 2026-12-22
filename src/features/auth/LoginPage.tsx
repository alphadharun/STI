import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Eye, EyeOff, Lock, Mail, Sparkles, ArrowRight, CheckCircle2 } from 'lucide-react';
import { api } from '@/services/api';
import { useAuthStore } from '@/store/authStore';

export function LoginPage() {
  const navigate = useNavigate();
  const { setSession } = useAuthStore();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // Registration state (Information Technology portal)
  const [fullName, setFullName] = useState('');
  const [regNo, setRegNo] = useState('');
  const [year, setYear] = useState(1);
  const [section, setSection] = useState('A');

  const routeByRole = (role: string) => {
    if (role === 'STUDENT') navigate('/student/dashboard');
    else if (role === 'FACULTY') navigate('/faculty/dashboard');
    else navigate('/admin/dashboard');
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);
    setLoading(true);
    try {
      const res = await api.post('/auth/login', { email, password });
      setSession(res.access_token, res.user);
      routeByRole(res.user.role);
    } catch (err: any) {
      setError(err.message || 'Invalid credentials');
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);
    setLoading(true);
    try {
      const res = await api.post('/auth/register/student', {
        full_name: fullName,
        register_number: regNo,
        email,
        department_code: 'IT',
        academic_year: Number(year),
        section,
        password,
      });
      setSession(res.access_token, res.user);
      routeByRole(res.user.role);
    } catch (err: any) {
      setError(err.message || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-canvas flex flex-col lg:flex-row">
      {/* Left branding panel */}
      <div className="hidden lg:flex lg:w-1/2 bg-sidebar border-r border-border p-12 flex-col justify-between">
        <div className="flex items-center gap-3">
          <div className="h-9 w-9 rounded-lg bg-violet-600 flex items-center justify-center">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="text-base font-semibold text-zinc-50 tracking-tight">STI Platform</div>
            <div className="text-xs text-zinc-500">Student Talent Intelligence & Event Allocation</div>
          </div>
        </div>

        <div className="max-w-md space-y-6">
          <h1 className="text-3xl font-semibold tracking-tight text-zinc-50 leading-tight">
            Right Student. Right Opportunity. Better Outcomes.
          </h1>
          <p className="text-sm text-zinc-400 leading-relaxed">
            Document verified student skills and achievements, run explainable event-specific AI candidate matching,
            and allocate balanced teams across technical and non-technical competitions.
          </p>
          <div className="space-y-3 pt-2">
            {[
              '3 dedicated portals: Student, Faculty, and Admin',
              'Explainable AI matching weighted by relevant experience (40%)',
              'Human-in-the-loop verification — AI never auto-approves records',
              'Full team formation, allocations, analytics, and audit trails',
            ].map((item) => (
              <div key={item} className="flex items-start gap-2.5 text-sm text-zinc-300">
                <CheckCircle2 className="h-4 w-4 text-violet-400 shrink-0 mt-0.5" />
                <span>{item}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="text-xs text-zinc-500">
          STI College Talent Platform • Authorized roster access only
        </div>
      </div>

      {/* Right auth form */}
      <div className="flex-1 flex items-center justify-center p-6">
        <div className="w-full max-w-md space-y-6">
          <div className="lg:hidden flex items-center gap-2.5 mb-2">
            <div className="h-8 w-8 rounded-lg bg-violet-600 flex items-center justify-center">
              <Sparkles className="h-4 w-4 text-white" />
            </div>
            <span className="text-sm font-semibold text-zinc-50">STI Platform</span>
          </div>

          <div className="sti-card p-6 sm:p-7 space-y-5">
            <div className="flex items-center justify-between border-b border-border pb-4">
              <div>
                <h2 className="text-lg font-semibold text-zinc-50">
                  {mode === 'login' ? 'Sign in to STI' : 'Student Registration'}
                </h2>
                <p className="text-xs text-zinc-400 mt-0.5">
                  {mode === 'login'
                    ? 'Sign in with your authorized email or student ID'
                    : 'Only authorized roster emails and matching IDs are permitted'}
                </p>
              </div>
            </div>

            {error && (
              <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-300">
                {error}
              </div>
            )}
            {info && (
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-300">
                {info}
              </div>
            )}

            {mode === 'login' ? (
              <form onSubmit={handleLogin} className="space-y-4">
                <div>
                  <label className="block text-xs font-medium text-zinc-300 mb-1.5">Authorized Email or ID</label>
                  <div className="relative">
                    <Mail className="h-4 w-4 text-zinc-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      type="text"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="aarav.mehta@example.com or STU-2026-001"
                      className="sti-input !pl-10"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-zinc-300 mb-1.5">Password</label>
                  <div className="relative">
                    <Lock className="h-4 w-4 text-zinc-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      type={showPw ? 'text' : 'password'}
                      required
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="••••••••"
                      className="sti-input !pl-10 !pr-10"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPw(!showPw)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-zinc-400 hover:text-zinc-600"
                    >
                      {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                </div>
                <button type="submit" disabled={loading} className="sti-btn-primary w-full py-2.5">
                  {loading ? 'Signing in...' : 'Sign in'}
                  <ArrowRight className="h-4 w-4" />
                </button>
              </form>
            ) : (
              <form onSubmit={handleRegister} className="space-y-3">
                <div>
                  <label className="block text-xs font-medium text-zinc-300 mb-1">Full Name</label>
                  <input required value={fullName} onChange={(e) => setFullName(e.target.value)} className="sti-input" placeholder="e.g. Karthik Sharma" />
                </div>
                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-zinc-300 mb-1">Register No.</label>
                    <input required value={regNo} onChange={(e) => setRegNo(e.target.value)} className="sti-input" placeholder="STU-2026-001" />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-zinc-300 mb-1">Year</label>
                    <select value={year} onChange={(e) => setYear(Number(e.target.value))} className="sti-select">
                      {[1, 2, 3, 4].map((y) => <option key={y} value={y}>Year {y}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-zinc-300 mb-1">Section</label>
                    <input required value={section} onChange={(e) => setSection(e.target.value)} className="sti-input" placeholder="A" />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-zinc-300 mb-1">Authorized Email</label>
                  <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="sti-input" placeholder="name@example.com" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-zinc-300 mb-1">Password</label>
                  <input type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} className="sti-input" placeholder="Min. 8 characters" />
                </div>
                <button type="submit" disabled={loading} className="sti-btn-primary w-full py-2.5">
                  {loading ? 'Creating account...' : 'Create Student Account'}
                </button>
              </form>
            )}

            <div className="text-center text-xs text-zinc-400">
              {mode === 'login' ? (
                <>
                  New student?{' '}
                  <button onClick={() => { setMode('register'); setError(null); }} className="text-violet-400 hover:text-violet-300 font-medium">
                    Register account
                  </button>
                </>
              ) : (
                <>
                  Already have an account?{' '}
                  <button onClick={() => { setMode('login'); setError(null); }} className="text-violet-400 hover:text-violet-300 font-medium">
                    Back to sign in
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
