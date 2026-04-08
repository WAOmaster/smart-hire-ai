import { useState, useEffect } from 'react'
import { api } from '../lib/api'
import type { Page } from '../App'

interface JobsPageProps {
  apiBase: string
  onNavigate: (page: Page, jobId?: string) => void
  selectedJobId: string | null
}

const SAMPLE_JOB = {
  title: 'Senior Backend Engineer',
  description: 'We are looking for a Senior Backend Engineer to build scalable APIs and microservices on Google Cloud Platform. You will architect high-performance systems handling millions of requests and lead technical decisions for our platform team.',
  required_skills: 'Python, FastAPI, GCP, PostgreSQL, Docker',
  nice_to_have: 'Kubernetes, Terraform, GraphQL',
  experience_min: 3,
  assessment_type: 'coding_challenge',
  interviewer_email: 'hiring@company.com',
  interview_duration_minutes: 60,
}

export function JobsPage({ apiBase, onNavigate }: JobsPageProps) {
  const [jobs, setJobs] = useState<any[]>([])
  const [form, setForm] = useState(SAMPLE_JOB)
  const [creating, setCreating] = useState(false)
  const [showForm, setShowForm] = useState(false)
  const [success, setSuccess] = useState<string | null>(null)

  useEffect(() => {
    api.get(apiBase, '/api/jobs').then(r => setJobs(r.jobs || [])).catch(() => {})
  }, [])

  const handleCreate = async () => {
    setCreating(true)
    try {
      const res = await api.post(apiBase, '/api/jobs', {
        ...form,
        required_skills: form.required_skills.split(',').map(s => s.trim()).filter(Boolean),
        nice_to_have: form.nice_to_have.split(',').map(s => s.trim()).filter(Boolean),
      })
      setJobs(prev => [res.job, ...prev])
      setSuccess(res.job.id)
      setShowForm(false)
    } catch (e: any) {
      alert('Failed to create job: ' + e.message)
    }
    setCreating(false)
  }

  return (
    <div className="p-8 max-w-5xl mx-auto">
      <div className="flex items-start justify-between mb-8">
        <div className="animate-slide-up">
          <div className="mono text-xs mb-1 uppercase tracking-widest" style={{ color: 'var(--accent-green)' }}>
            Job Management
          </div>
          <h1 className="text-2xl font-bold" style={{ color: '#f0f4ff' }}>Job Postings</h1>
          <p className="text-sm mt-1" style={{ color: 'rgba(255,255,255,0.35)' }}>
            {jobs.length} active {jobs.length === 1 ? 'role' : 'roles'}
          </p>
        </div>
        <button onClick={() => setShowForm(v => !v)}
          className="px-5 py-2 rounded-lg text-sm font-semibold transition-all"
          style={{ backgroundColor: 'var(--accent-green)', color: '#04050a' }}>
          + New Job
        </button>
      </div>

      {success && (
        <div className="mb-5 p-3 rounded-lg border text-sm mono animate-slide-up"
          style={{ backgroundColor: 'rgba(0,255,136,0.06)', borderColor: 'rgba(0,255,136,0.2)', color: 'var(--accent-green)' }}>
          ✓ Job created · ID: {success}
          <button onClick={() => onNavigate('candidates', success)} className="ml-3 underline">
            Upload candidates →
          </button>
        </div>
      )}

      {/* Create Form */}
      {showForm && (
        <div className="mb-6 rounded-xl border p-6 animate-slide-up" style={{
          backgroundColor: 'var(--bg-raised)', borderColor: 'rgba(0,255,136,0.15)' }}>
          <h3 className="text-sm font-semibold mb-4" style={{ color: '#f0f4ff', fontFamily: 'Syne, sans-serif' }}>
            New Job Posting
          </h3>
          <div className="grid grid-cols-2 gap-4">
            {[
              { key: 'title', label: 'Job Title', placeholder: 'Senior Backend Engineer', full: true },
              { key: 'required_skills', label: 'Required Skills (comma-separated)', placeholder: 'Python, FastAPI, GCP', full: true },
              { key: 'nice_to_have', label: 'Nice-to-Have', placeholder: 'Kubernetes, Terraform' },
              { key: 'interviewer_email', label: 'Interviewer Email', placeholder: 'hiring@company.com' },
            ].map(f => (
              <div key={f.key} className={f.full ? 'col-span-2' : ''}>
                <label className="text-xs mb-1 block" style={{ color: 'rgba(255,255,255,0.4)' }}>{f.label}</label>
                <input value={(form as any)[f.key]} onChange={e => setForm(v => ({ ...v, [f.key]: e.target.value }))}
                  placeholder={f.placeholder}
                  className="w-full px-3 py-2 rounded-lg text-sm outline-none mono"
                  style={{
                    backgroundColor: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)',
                    color: '#f0f4ff', caretColor: 'var(--accent-green)'
                  }} />
              </div>
            ))}
            <div>
              <label className="text-xs mb-1 block" style={{ color: 'rgba(255,255,255,0.4)' }}>Min Experience (yrs)</label>
              <input type="number" value={form.experience_min} onChange={e => setForm(v => ({ ...v, experience_min: +e.target.value }))}
                className="w-full px-3 py-2 rounded-lg text-sm outline-none mono"
                style={{ backgroundColor: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', color: '#f0f4ff' }} />
            </div>
            <div>
              <label className="text-xs mb-1 block" style={{ color: 'rgba(255,255,255,0.4)' }}>Assessment Type</label>
              <select value={form.assessment_type} onChange={e => setForm(v => ({ ...v, assessment_type: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg text-sm outline-none mono"
                style={{ backgroundColor: '#0d1220', border: '1px solid rgba(255,255,255,0.1)', color: '#f0f4ff' }}>
                {['coding_challenge','system_design','case_study','problem_solving'].map(t => (
                  <option key={t} value={t}>{t.replace('_', ' ')}</option>
                ))}
              </select>
            </div>
            <div className="col-span-2">
              <label className="text-xs mb-1 block" style={{ color: 'rgba(255,255,255,0.4)' }}>Job Description</label>
              <textarea rows={3} value={form.description}
                onChange={e => setForm(v => ({ ...v, description: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg text-sm outline-none resize-none"
                style={{ backgroundColor: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', color: '#f0f4ff' }} />
            </div>
          </div>
          <div className="flex gap-3 mt-4">
            <button onClick={handleCreate} disabled={creating}
              className="px-5 py-2 rounded-lg text-sm font-semibold"
              style={{ backgroundColor: creating ? 'rgba(0,255,136,0.4)' : 'var(--accent-green)', color: '#04050a' }}>
              {creating ? 'Creating…' : 'Create Job'}
            </button>
            <button onClick={() => setShowForm(false)} className="px-5 py-2 rounded-lg text-sm"
              style={{ backgroundColor: 'rgba(255,255,255,0.05)', color: 'rgba(255,255,255,0.5)' }}>
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Jobs List */}
      <div className="space-y-3">
        {jobs.map(job => (
          <div key={job.id} className="rounded-xl border p-5 animate-slide-up"
            style={{ backgroundColor: 'var(--bg-raised)', borderColor: 'rgba(255,255,255,0.07)' }}>
            <div className="flex items-start justify-between gap-4">
              <div className="flex-1 min-w-0">
                <h3 className="text-base font-semibold mb-1" style={{ color: '#f0f4ff', fontFamily: 'Syne, sans-serif' }}>
                  {job.title}
                </h3>
                <div className="flex flex-wrap gap-1.5 mb-2">
                  {(job.required_skills || []).map((s: string) => (
                    <span key={s} className="mono text-[10px] px-2 py-0.5 rounded"
                      style={{ backgroundColor: 'rgba(77,159,255,0.1)', color: '#4d9fff', border: '1px solid rgba(77,159,255,0.2)' }}>
                      {s}
                    </span>
                  ))}
                </div>
                <div className="mono text-[11px]" style={{ color: 'rgba(255,255,255,0.3)' }}>
                  {job.experience_min}+ yrs · {job.assessment_type?.replace('_', ' ')} · ID: {job.id?.slice(0, 8)}…
                </div>
              </div>
              <div className="flex gap-2 shrink-0">
                <button onClick={() => onNavigate('candidates', job.id)}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium transition-all"
                  style={{ backgroundColor: 'rgba(0,255,136,0.08)', color: 'var(--accent-green)', border: '1px solid rgba(0,255,136,0.2)' }}>
                  Upload Candidates
                </button>
                <button onClick={() => onNavigate('pipeline', job.id)}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium transition-all"
                  style={{ backgroundColor: 'rgba(255,255,255,0.04)', color: 'rgba(255,255,255,0.5)', border: '1px solid rgba(255,255,255,0.08)' }}>
                  Pipeline →
                </button>
              </div>
            </div>
          </div>
        ))}
        {jobs.length === 0 && !showForm && (
          <div className="text-center py-16" style={{ color: 'rgba(255,255,255,0.25)' }}>
            <div className="text-3xl mb-3">💼</div>
            <div className="text-sm">No jobs yet. Create your first posting.</div>
          </div>
        )}
      </div>
    </div>
  )
}
