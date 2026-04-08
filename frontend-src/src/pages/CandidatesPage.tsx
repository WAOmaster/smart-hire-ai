import { useState, useEffect } from 'react'
import { api } from '../lib/api'
import { StagePill } from '../components/StagePill'
import { ScoreBadge } from '../components/ScoreBadge'
import type { Page } from '../App'

interface CandidatesPageProps {
  apiBase: string
  onNavigate: (page: Page, jobId?: string, candidateId?: string) => void
  selectedJobId: string | null
}

const SAMPLE_RESUMES = [
  {
    label: 'Alex Chen · Strong Match',
    name: 'Alex Chen',
    email: 'alex.chen@email.com',
    resume: `ALEX CHEN | Senior Software Engineer | alex.chen@email.com

EXPERIENCE:
Senior Backend Engineer — Google Cloud (2020–Present, 4 years)
• Built high-throughput APIs handling 1M+ requests/day using Python and FastAPI
• Designed microservice architecture on GCP (Cloud Run, Pub/Sub, Firestore)
• Led migration from monolith to microservices, reducing latency by 60%
• Implemented CI/CD pipelines using Docker and Kubernetes

Backend Developer — Stripe (2017–2020, 3 years)
• Developed payment processing APIs using Python and PostgreSQL
• Built real-time fraud detection pipeline processing 10K events/sec

SKILLS: Python, FastAPI, GCP, PostgreSQL, Docker, Kubernetes, Terraform, GraphQL, Redis
EDUCATION: BSc Computer Science, Stanford University (2017)`,
  },
  {
    label: 'Maria Santos · Mid Match',
    name: 'Maria Santos',
    email: 'maria.santos@email.com',
    resume: `MARIA SANTOS | Full Stack Developer | maria.santos@email.com

EXPERIENCE:
Full Stack Developer — Shopify (2021–Present, 3 years)
• Built e-commerce features using React and Node.js
• Managed PostgreSQL databases with complex analytical queries
• Deployed applications on AWS using Docker containers

Junior Developer — Local Startup (2019–2021)
• Developed web apps using Django and Python
• Built basic CRUD REST APIs

SKILLS: Python, JavaScript, React, Node.js, PostgreSQL, Docker, Django, REST APIs
EDUCATION: BSc Information Technology, University of Toronto (2019)`,
  },
  {
    label: 'Jordan Blake · Inconsistencies',
    name: 'Jordan Blake',
    email: 'jordan.blake@email.com',
    resume: `JORDAN BLAKE | 10x Engineer | jordan.blake@email.com

EXPERIENCE:
Lead Architect — Self-Employed (2023–Present)
• Architected systems handling billions of requests daily
• Expert in all major cloud platforms (AWS, GCP, Azure simultaneously)
• 15 years of experience with Kubernetes and cloud-native architectures

Intern — WordPress Agency (2022–2023)
• Helped update client websites

SKILLS: Python, Java, Go, Rust, C++, Kubernetes, Terraform, AWS, GCP, Azure, every database ever invented
EDUCATION: BSc Computer Science, MIT (2022)`,
  },
]

export function CandidatesPage({ apiBase, onNavigate, selectedJobId }: CandidatesPageProps) {
  const [jobs, setJobs] = useState<any[]>([])
  const [jobId, setJobId] = useState(selectedJobId || '')
  const [candidates, setCandidates] = useState<any[]>([])
  const [uploading, setUploading] = useState<string | null>(null)
  const [form, setForm] = useState({ name: '', email: '', resume: '' })
  const [showManual, setShowManual] = useState(false)

  useEffect(() => {
    api.get(apiBase, '/api/jobs').then(r => setJobs(r.jobs || [])).catch(() => {})
  }, [])

  useEffect(() => {
    if (jobId) fetchCandidates(jobId)
  }, [jobId])

  const fetchCandidates = async (jid: string) => {
    const res = await api.get(apiBase, `/api/jobs/${jid}/candidates`).catch(() => null)
    if (res) setCandidates(res.candidates || [])
  }

  const uploadSample = async (sample: typeof SAMPLE_RESUMES[0]) => {
    if (!jobId) { alert('Select a job first'); return }
    setUploading(sample.name)
    try {
      await api.post(apiBase, '/api/candidates', { name: sample.name, email: sample.email, resume_text: sample.resume, job_id: jobId })
      await fetchCandidates(jobId)
    } catch (e: any) { alert('Upload failed: ' + e.message) }
    setUploading(null)
  }

  const uploadManual = async () => {
    if (!jobId || !form.name || !form.email || !form.resume) return
    setUploading('manual')
    try {
      await api.post(apiBase, '/api/candidates', { name: form.name, email: form.email, resume_text: form.resume, job_id: jobId })
      setForm({ name: '', email: '', resume: '' })
      setShowManual(false)
      await fetchCandidates(jobId)
    } catch (e: any) { alert('Upload failed: ' + e.message) }
    setUploading(null)
  }

  return (
    <div className="p-8 max-w-5xl mx-auto">
      <div className="mb-8 animate-slide-up">
        <div className="mono text-xs mb-1 uppercase tracking-widest" style={{ color: 'var(--accent-green)' }}>Candidates</div>
        <h1 className="text-2xl font-bold" style={{ color: '#f0f4ff' }}>Upload Candidates</h1>
      </div>

      {/* Job selector */}
      <div className="mb-6">
        <label className="text-xs mb-1.5 block" style={{ color: 'rgba(255,255,255,0.4)' }}>Select Job</label>
        <select value={jobId} onChange={e => setJobId(e.target.value)}
          className="px-3 py-2 rounded-lg text-sm mono outline-none"
          style={{ backgroundColor: '#0d1220', border: '1px solid rgba(255,255,255,0.12)', color: '#f0f4ff', minWidth: 280 }}>
          <option value="">— Choose a job —</option>
          {jobs.map(j => <option key={j.id} value={j.id}>{j.title}</option>)}
        </select>
      </div>

      {/* Sample Resumes */}
      <div className="mb-6 rounded-xl border p-5" style={{
        backgroundColor: 'var(--bg-raised)', borderColor: 'rgba(255,255,255,0.07)' }}>
        <div className="mono text-[10px] uppercase tracking-widest mb-4" style={{ color: 'rgba(255,255,255,0.3)' }}>
          Quick Demo: Sample Resumes
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {SAMPLE_RESUMES.map(s => (
            <button key={s.name} onClick={() => uploadSample(s)} disabled={!!uploading || !jobId}
              className="p-4 rounded-lg text-left transition-all border"
              style={{
                backgroundColor: uploading === s.name ? 'rgba(0,255,136,0.1)' : 'rgba(255,255,255,0.03)',
                borderColor: uploading === s.name ? 'rgba(0,255,136,0.3)' : 'rgba(255,255,255,0.07)',
                opacity: !jobId ? 0.4 : 1,
              }}>
              <div className="text-sm font-semibold mb-1" style={{ color: '#f0f4ff', fontFamily: 'Syne, sans-serif' }}>
                {uploading === s.name ? '⟳ Uploading…' : s.label.split('·')[0].trim()}
              </div>
              <div className="text-[11px]" style={{ color: 'rgba(255,255,255,0.35)' }}>
                {s.label.split('·')[1]?.trim()}
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Manual Upload */}
      <div className="mb-6">
        <button onClick={() => setShowManual(v => !v)}
          className="text-sm font-medium"
          style={{ color: 'rgba(255,255,255,0.4)' }}>
          {showManual ? '↑ Hide' : '+ Manual upload'}
        </button>
        {showManual && (
          <div className="mt-3 rounded-xl border p-5 animate-slide-up" style={{
            backgroundColor: 'var(--bg-raised)', borderColor: 'rgba(255,255,255,0.07)' }}>
            <div className="grid grid-cols-2 gap-3 mb-3">
              {[{ k: 'name', l: 'Full Name' }, { k: 'email', l: 'Email' }].map(f => (
                <div key={f.k}>
                  <label className="text-xs mb-1 block" style={{ color: 'rgba(255,255,255,0.4)' }}>{f.l}</label>
                  <input value={(form as any)[f.k]} onChange={e => setForm(v => ({ ...v, [f.k]: e.target.value }))}
                    className="w-full px-3 py-2 rounded-lg text-sm outline-none"
                    style={{ backgroundColor: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', color: '#f0f4ff' }} />
                </div>
              ))}
            </div>
            <div className="mb-3">
              <label className="text-xs mb-1 block" style={{ color: 'rgba(255,255,255,0.4)' }}>Resume Text</label>
              <textarea rows={6} value={form.resume} onChange={e => setForm(v => ({ ...v, resume: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg text-sm outline-none resize-none mono"
                style={{ backgroundColor: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', color: '#f0f4ff' }} />
            </div>
            <button onClick={uploadManual} disabled={!!uploading}
              className="px-5 py-2 rounded-lg text-sm font-semibold"
              style={{ backgroundColor: 'var(--accent-green)', color: '#04050a' }}>
              {uploading === 'manual' ? 'Uploading…' : 'Upload'}
            </button>
          </div>
        )}
      </div>

      {/* Candidates Table */}
      {candidates.length > 0 && (
        <div className="rounded-xl border overflow-hidden" style={{ borderColor: 'rgba(255,255,255,0.07)' }}>
          <div className="px-5 py-3 border-b flex items-center justify-between"
            style={{ backgroundColor: 'var(--bg-raised)', borderColor: 'rgba(255,255,255,0.07)' }}>
            <span className="mono text-[10px] uppercase tracking-widest" style={{ color: 'rgba(255,255,255,0.3)' }}>
              {candidates.length} Candidates
            </span>
            <button onClick={() => onNavigate('pipeline', jobId)}
              className="text-xs font-medium" style={{ color: 'var(--accent-green)' }}>
              Run Pipeline →
            </button>
          </div>
          <div className="divide-y" >
            {candidates.map(c => (
              <div key={c.id} className="flex items-center gap-4 px-5 py-3"
                style={{ backgroundColor: 'var(--bg-raised)' }}>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium" style={{ color: '#f0f4ff' }}>{c.name}</div>
                  <div className="mono text-[11px]" style={{ color: 'rgba(255,255,255,0.3)' }}>{c.email}</div>
                </div>
                <StagePill stage={c.pipeline_stage} />
                <ScoreBadge score={c.scores?.overall ?? c.scores?.screening} />
                <button onClick={() => onNavigate('audit', undefined, c.id)}
                  className="mono text-[11px]" style={{ color: 'rgba(255,255,255,0.3)' }}>
                  audit →
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
