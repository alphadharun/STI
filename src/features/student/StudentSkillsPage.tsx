import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Check, ExternalLink, Github, Plus, Trash2, Upload, X } from 'lucide-react';
import { api } from '@/services/api';
import { PageHeader, StatusBadge, Badge, LoadingState, EmptyState } from '@/components/common/UI';

interface ResultPopup {
  status: 'success' | 'error' | 'pending';
  title: string;
  message: string;
  link?: string | null;
}

export function StudentSkillsPage() {
  const qc = useQueryClient();
  const { data: mySkills, isLoading } = useQuery({
    queryKey: ['my-skills'],
    queryFn: () => api.get<{ items: any[] }>('/skills/my'),
  });
  const { data: catalog } = useQuery({
    queryKey: ['skill-catalog'],
    queryFn: () => api.get<{ items: any[] }>('/skills/catalog'),
  });
  const { data: profile } = useQuery({
    queryKey: ['student-profile'],
    queryFn: () => api.get('/students/me/profile'),
  });

  const [showAdd, setShowAdd] = useState(false);
  const [skillId, setSkillId] = useState('');
  const [proficiency, setProficiency] = useState('Intermediate');
  const [techProofMode, setTechProofMode] = useState<'github' | 'certificate'>('github');
  const [evidenceUrl, setEvidenceUrl] = useState('');
  const [proofFileId, setProofFileId] = useState<string | null>(null);
  const [proofFileName, setProofFileName] = useState<string | null>(null);
  const [modalError, setModalError] = useState<string | null>(null);
  const [popup, setPopup] = useState<ResultPopup | null>(null);
  const [verifyingId, setVerifyingId] = useState<string | null>(null);
  const [uploadingId, setUploadingId] = useState<string | null>(null);

  const selectedCatalogSkill = (catalog?.items || []).find((s) => s.id === skillId);
  const hasSelectedSkill = Boolean(selectedCatalogSkill);
  const isSelectedTech = selectedCatalogSkill?.category_type === 'TECHNICAL';
  const useCertificateUpload = hasSelectedSkill && (!isSelectedTech || techProofMode === 'certificate');

  const resetModal = () => {
    setSkillId('');
    setProficiency('Intermediate');
    setTechProofMode('github');
    setEvidenceUrl('');
    setProofFileId(null);
    setProofFileName(null);
    setModalError(null);
    setShowAdd(false);
  };

  const handleUploadNewProof = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setModalError(null);
    try {
      const fd = new FormData();
      fd.append('file', f);
      const res = await api.post('/activities/upload-evidence', fd);
      setProofFileId(res.file_id);
      setProofFileName(res.original_filename);
      setEvidenceUrl(`/api/v1/files/${res.file_id}`);
    } catch (err: any) {
      setModalError(err.message);
    }
  };

  const addSkill = useMutation({
    mutationFn: () =>
      api.post('/skills/my', {
        skill_id: skillId,
        proficiency,
        evidence_url: useCertificateUpload ? null : evidenceUrl || null,
      }),
    onSuccess: async (created: any) => {
      if (useCertificateUpload && proofFileId) {
        await api.post(`/skills/my/${created.id}/attach-proof`, { file_id: proofFileId });
        resetModal();
        qc.invalidateQueries({ queryKey: ['my-skills'] });
        setPopup({
          status: 'pending',
          title: 'Proof Uploaded Successfully',
          message: `Your certificate for "${created.name}" has been submitted for faculty verification.`,
        });
        return;
      }

      const verified = created.verification_status === 'Verified';
      resetModal();
      qc.invalidateQueries({ queryKey: ['my-skills'] });
      if (verified) {
        setPopup({
          status: 'success',
          title: 'Verified Successfully!',
          message: created.remarks || `"${created.name}" was automatically verified via GitHub.`,
          link: created.evidence_url,
        });
      } else {
        setPopup({
          status: 'error',
          title: 'Verification Failed',
          message:
            created.remarks ||
            `No matching project found for "${created.name}". Try uploading a certificate or a matching repo.`,
        });
      }
    },
    onError: (e: any) => {
      setModalError(null);
      setShowAdd(false);
      setPopup({
        status: 'error',
        title: 'Could Not Verify Skill',
        message: e.message || 'Please check the selected skill and proof details.',
      });
    },
  });

  const verifyGithub = async (sk: any) => {
    setVerifyingId(sk.id);
    try {
      const res = await api.post(`/skills/my/${sk.id}/verify-github`, {
        github_url: sk.evidence_url || profile?.github_url || undefined,
      });
      qc.invalidateQueries({ queryKey: ['my-skills'] });
      if (res.verified) {
        setPopup({
          status: 'success',
          title: 'Verified Successfully!',
          message: res.remarks,
          link: res.evidence_url,
        });
      } else {
        setPopup({
          status: 'error',
          title: 'Verification Failed',
          message: res.remarks,
        });
      }
    } catch (e: any) {
      setPopup({
        status: 'error',
        title: 'Verification Failed',
        message: e.message,
      });
    } finally {
      setVerifyingId(null);
    }
  };

  const uploadRowProof = async (skId: string, skName: string, e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setUploadingId(skId);
    try {
      const fd = new FormData();
      fd.append('file', f);
      const up = await api.post('/activities/upload-evidence', fd);
      const res = await api.post(`/skills/my/${skId}/attach-proof`, { file_id: up.file_id });
      qc.invalidateQueries({ queryKey: ['my-skills'] });
      setPopup({
        status: 'pending',
        title: 'Certificate Uploaded',
        message: res.remarks || `Proof uploaded for "${skName}". Awaiting faculty verification.`,
      });
    } catch (err: any) {
      setPopup({
        status: 'error',
        title: 'Upload Failed',
        message: err.message,
      });
    } finally {
      setUploadingId(null);
    }
  };

  const delSkill = useMutation({
    mutationFn: (id: string) => api.delete(`/skills/my/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['my-skills'] }),
  });

  if (isLoading) return <LoadingState label="Loading your skills..." />;
  const items = mySkills?.items || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Skills"
        description="Technical skills verify via GitHub auto-inspection or certificate upload; non-technical skills verify via certificate/proof."
        actions={
          <button
            onClick={() => {
              setModalError(null);
              setShowAdd(true);
            }}
            className="sti-btn-primary"
          >
            <Plus className="h-4 w-4" /> Add Skill
          </button>
        }
      />

      {/* Animated Verification Result Popup */}
      {popup && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center bg-black/75 p-4">
          <div
            className={`w-full max-w-sm sti-card bg-white p-7 text-center space-y-4 shadow-xl ${
              popup.status === 'error' ? 'animate-sti-shake' : 'animate-sti-pop'
            }`}
          >
            <div className="flex justify-center">
              {popup.status === 'success' ? (
                <div className="h-16 w-16 rounded-full bg-emerald-500 flex items-center justify-center shadow-md shadow-emerald-500/30 animate-sti-pop">
                  <Check className="h-9 w-9 text-black stroke-[3]" />
                </div>
              ) : popup.status === 'pending' ? (
                <div className="h-16 w-16 rounded-full bg-emerald-500 flex items-center justify-center shadow-md shadow-emerald-500/30 animate-sti-pop">
                  <Check className="h-9 w-9 text-black stroke-[3]" />
                </div>
              ) : (
                <div className="h-16 w-16 rounded-full bg-red-500 flex items-center justify-center shadow-md shadow-red-500/30">
                  <X className="h-9 w-9 text-black stroke-[3]" />
                </div>
              )}
            </div>

            <div className="space-y-1.5">
              <h3 className="text-lg font-semibold text-zinc-900">{popup.title}</h3>
              <p className="text-xs text-zinc-500 leading-relaxed">{popup.message}</p>
            </div>

            {popup.link && (
              <a
                href={popup.link}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 text-xs font-medium text-violet-600 hover:underline"
              >
                View matched repository <ExternalLink className="h-3.5 w-3.5" />
              </a>
            )}

            <button
              onClick={() => setPopup(null)}
              className="sti-btn-primary w-full"
            >
              {popup.status === 'error' ? 'Try Again' : 'Done'}
            </button>
          </div>
        </div>
      )}

      {/* Add Skill Modal */}
      {showAdd && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!skillId) return;
              if (useCertificateUpload && !proofFileId) {
                setModalError('Please upload a certificate or proof file.');
                return;
              }
              addSkill.mutate();
            }}
            className="w-full max-w-md sti-card bg-white p-6 space-y-4 animate-sti-pop"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-zinc-900">Add Skill</h2>
              <button type="button" onClick={resetModal} className="text-zinc-400 hover:text-zinc-900">
                <X className="h-4 w-4" />
              </button>
            </div>

            {modalError && (
              <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-700">
                {modalError}
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-zinc-600 mb-1">Skill *</label>
              <select
                required
                value={skillId}
                onChange={(e) => {
                  setSkillId(e.target.value);
                  setModalError(null);
                  setEvidenceUrl('');
                  setProofFileId(null);
                  setProofFileName(null);
                }}
                className="sti-select"
              >
                <option value="">Select skill...</option>
                {(catalog?.items || []).map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name} ({s.category_type === 'TECHNICAL' ? 'Technical' : 'Non-Technical'})
                  </option>
                ))}
              </select>
            </div>

            {hasSelectedSkill && (
              <>
                <div>
                  <label className="block text-xs font-medium text-zinc-600 mb-1">Proficiency *</label>
                  <select value={proficiency} onChange={(e) => setProficiency(e.target.value)} className="sti-select">
                    {['Beginner', 'Intermediate', 'Advanced', 'Expert'].map((p) => (
                      <option key={p} value={p}>{p}</option>
                    ))}
                  </select>
                </div>

                {isSelectedTech && (
                  <div className="flex rounded-lg border border-border overflow-hidden text-xs">
                    <button
                      type="button"
                      onClick={() => {
                        setTechProofMode('github');
                        setModalError(null);
                      }}
                      className={`flex-1 py-2 font-medium transition-colors inline-flex items-center justify-center gap-1.5 ${
                        techProofMode === 'github' ? 'bg-violet-600 text-white' : 'bg-elevated text-zinc-600 hover:bg-zinc-200/70'
                      }`}
                    >
                      <Github className="h-3.5 w-3.5" /> GitHub URL
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setTechProofMode('certificate');
                        setModalError(null);
                      }}
                      className={`flex-1 py-2 font-medium transition-colors inline-flex items-center justify-center gap-1.5 ${
                        techProofMode === 'certificate' ? 'bg-violet-600 text-white' : 'bg-elevated text-zinc-600 hover:bg-zinc-200/70'
                      }`}
                    >
                      <Upload className="h-3.5 w-3.5" /> Certificate / Proof
                    </button>
                  </div>
                )}

                <div>
                  {useCertificateUpload ? (
                    <>
                      <label className="block text-xs font-medium text-zinc-600 mb-1">Certificate / Proof *</label>
                      <label className="sti-btn-secondary w-full cursor-pointer text-xs truncate">
                        <Upload className="h-3.5 w-3.5 shrink-0" />
                        <span className="truncate">{proofFileName || 'Upload certificate / proof'}</span>
                        <input type="file" className="hidden" accept=".pdf,.png,.jpg,.jpeg,.webp,.doc,.docx" onChange={handleUploadNewProof} />
                      </label>
                    </>
                  ) : (
                    <>
                      <label className="block text-xs font-medium text-zinc-600 mb-1">GitHub URL *</label>
                      <input
                        required
                        className="sti-input"
                        value={evidenceUrl}
                        onChange={(e) => setEvidenceUrl(e.target.value)}
                        placeholder={profile?.github_url || 'https://github.com/username'}
                      />
                      <p className="text-[11px] text-zinc-500 mt-1">
                        We automatically inspect your GitHub repository to verify this skill.
                      </p>
                    </>
                  )}
                </div>
              </>
            )}

            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={resetModal} className="sti-btn-secondary">Cancel</button>
              <button type="submit" disabled={!hasSelectedSkill || addSkill.isPending} className="sti-btn-primary">
                <Plus className="h-4 w-4" />
                {addSkill.isPending
                  ? useCertificateUpload
                    ? 'Uploading...'
                    : 'Inspecting GitHub...'
                  : 'Add Skill'}
              </button>
            </div>
          </form>
        </div>
      )}

      {items.length === 0 ? (
        <EmptyState
          title="No skills added yet"
          description="Click '+ Add Skill' at the top right to add and verify your skills."
          action={
            <button onClick={() => setShowAdd(true)} className="sti-btn-primary text-xs">
              <Plus className="h-3.5 w-3.5" /> Add Skill
            </button>
          }
        />
      ) : (
        <div className="sti-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-elevated/50 text-[11px] uppercase tracking-wider text-zinc-400">
                <tr>
                  <th className="text-left px-4 py-2.5">Skill</th>
                  <th className="text-left px-4 py-2.5">Category</th>
                  <th className="text-left px-4 py-2.5">Proficiency</th>
                  <th className="text-left px-4 py-2.5">Status</th>
                  <th className="text-right px-4 py-2.5">Verification / Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {items.map((sk) => (
                  <tr key={sk.id} className="hover:bg-elevated/40">
                    <td className="px-4 py-3">
                      <div className="font-medium text-zinc-100">{sk.name}</div>
                      {sk.remarks && <div className="text-[11px] text-zinc-500 mt-0.5 max-w-sm truncate" title={sk.remarks}>{sk.remarks}</div>}
                      {sk.evidence_url && (
                        <a
                          href={sk.evidence_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-[11px] text-violet-600 hover:underline mt-0.5"
                        >
                          View evidence <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </td>
                    <td className="px-4 py-3"><Badge variant={sk.category_type === 'TECHNICAL' ? 'violet' : 'info'}>{sk.category_type === 'TECHNICAL' ? 'Technical' : 'Non-Technical'}</Badge></td>
                    <td className="px-4 py-3 text-zinc-300">{sk.proficiency}</td>
                    <td className="px-4 py-3"><StatusBadge status={sk.verification_status} /></td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-2">
                        {sk.verification_status !== 'Verified' && (
                          <>
                            {sk.category_type === 'TECHNICAL' && (
                              <button
                                onClick={() => verifyGithub(sk)}
                                disabled={verifyingId === sk.id}
                                className="sti-btn-secondary text-xs py-1 px-2.5"
                              >
                                <Github className="h-3.5 w-3.5" />
                                {verifyingId === sk.id ? 'Checking...' : 'Verify via GitHub'}
                              </button>
                            )}
                            <label className="sti-btn-secondary text-xs py-1 px-2.5 cursor-pointer">
                              <Upload className="h-3.5 w-3.5" />
                              {uploadingId === sk.id ? 'Uploading...' : 'Proof'}
                              <input type="file" className="hidden" accept=".pdf,.png,.jpg,.jpeg,.webp,.doc,.docx" onChange={(e) => uploadRowProof(sk.id, sk.name, e)} />
                            </label>
                          </>
                        )}
                        <button
                          onClick={() => delSkill.mutate(sk.id)}
                          className="text-zinc-500 hover:text-red-400 p-1 rounded"
                          title="Remove skill"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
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
