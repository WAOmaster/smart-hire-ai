import { useState, useEffect } from 'react'
import { api } from '../lib/api'
import { StagePill } from '../components/StagePill'
import { ScoreBadge } from '../components/ScoreBadge'
import type { Page } from '../App'

interface PipelinePageProps {
  apiBase: string
  onNavigate: (page: Page, jobId?: string, candidateId?: string) => void
  selectedJobId: string | null
}

export function PipelinePage({ apiBase, onNavigate, selectedJobId }: PipelinePageProps) {
  const [jobs, setJobs] = useState<any[]>([])
  const [jobId, setJobId] = useState(selectedJobId || '')
  const [candidates, setCandidates] = useState<any[]>([])
  const [running, setRunning] = useState<string | null>(null)
  const [batchRunning, setBatchRunning] = useState(false)
  const [batchResult, setBatchResult] = useState<any | null>(null)
  const [log, setLog] = useState<string[]>([])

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

  const addLog = (msg: string) => setLog(prev => [`[${new Date().toLocaleTimeString()}] ${msg}`, ...prev].slice(0, 20))

  const runSingle = async (candidateId: string, name: string) => {
    setRunning(candidateId)
    addLog(`Starting pipeline for ${name}…`)
    try {
      const res = await api.post(apiBase, `/api/pipeline/run/${candidateId}`)
      addLog(`✓ ${name} → ${res.final_status || 'done'}`)
      await fetchCandidates(jobId)
    } catch (e: any) {
      addLog(`✗ ${name} failed: ${e.message}`)
    }
    setRunning(null)
  }

  const runBatch = async () => {
    if (!jobId) return
    setBatchRunning(true)
    setBatchResult(null)
    setLog([])
    addLog('Starting batch pipeline for all candidates…')
    try {
      const res = await api.post(apiBase, `/api/pipeline/run-batch/${jobId}`)
      setBatchResult(res)
      addLog(`✓ Batch complete: ${res.total_processed} processed`)
      addLog(`Pipeline health: ${res.pipeline_bias_audit?.pipeline_health || 'unknown'}`)
      await fetchCandidates(jobId)
    } catch (e: any) {
      addLog(`✗ Batch failed: ${e.message}`)
    }
    setBatchRunning(false)
  }

  const PIPELINE_STEPS = [
    { icon: '📄', label: 'Screen', action: 'screen', color: '#4d9fff' },
    { icon: '🎯', label: 'Assess', action: 'assess', color: '#ffc947' },
    { icon: '⚖️', label: 'Bias Audit', action: 'bias-audit', color: '#a78bfa' },
    { icon: '📅', label: 'Schedule', action: 'schedule', color: '#00ff88' },
    { icon: '✉️', label: 'Notify', action: 'notify', color: '#00ff88' },
  ]

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <div className="mb-8 animate-slide-up">
        <div className="mono text-xs mb-1 uppercase tracking-widest" style={{ color: 'var(--accent-green)' }}>Pipeline</div>
        <h1 className="text-2xl font-bold" style={{ color: '#f0f4ff' }}>Run Recruitment Pipeline</h1>
        <p className="text-sm mt-1" style={{ color: 'rgba(255,255,255,0.35)' }}>
          5-agent workflow: Screen → Assess → Bias Audit → Schedule → Notify
        </p>
      </div>

      {/* Pipeline Visual */}
      <div className="flex items-center gap-0 mb-8 overflow-x-auto pb-2">
        {PIPELINE_STEPS.map((step, i) => (
          <div key={step.action} className="flex items-center">
            <div className="flex flex-col items-center min-w-[80px]">
              <div className="w-10 h-10 rounded-full flex items-center justify-center text-lg mb-1.5"
                style={{ backgroundColor: `${step.color}15`, border: `1px solid ${step.color}40` }}>
                {step.icon}
              </div>
              <div className="text-[10px] text-center" style={{ color: step.color }}>{step.label}</div>
            </div>
            {i < PIPELINE_STEPS.length - 1 && (
              <div className="flex-1 h-px mx-1 min-w-[20px]" style={{ backgroundColor: 'rgba(255,255,255,0.08)' }} />
            )}
          </div>
        ))}
      </div>

      {/* Controls */}
      <div className="flex gap-3 items-center mb-6">
        <select value={jobId} onChange={e => setJobId(e.target.value)}
          className="px-3 py-2 rounded-lg text-sm mono outline-none"
          style={{ backgroundColor: '#0d1220', border: '1px solid rgba(255,255,255,0.12)', color: '#f0f4ff', minWidth: 240 }}>
          <option value="">— Select a job —</option>
          {jobs.map(j => <option key={j.id} value={j.id}>{j.title}</option>)}
        </select>
        <button onClick={runBatch} disabled={!jobId || batchRunning}
          className="px-5 py-2 rounded-lg text-sm font-semibold transition-all"
          style={{ backgroundColor: batchRunning ? 'rgba(0,255,136,0.4)' : 'var(--accent-green)', color: '#04050a', opacity: !jobId ? 0.4 : 1 }}>
          {batchRunning ? '⟳ Running All…' : '▶ Run All Candidates'}
        </button>
        {jobId && (
          <button onClick={() => fetchCandidates(jobId)}
            className="px-3 py-2 rounded-lg text-sm"
            style={{ backgroundColor: 'rgba(255,255,255,0.05)', color: 'rgba(255,255,255,0.4)', border: '1px solid rgba(255,255,255,0.08)' }}>
            ↻ Refresh
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Candidates */}
        <div className="lg:col-span-2 space-y-2">
          {candidates.length === 0 && (
            <div className="text-center py-16" style={{ color: 'rgba(255,255,255,0.25)' }}>
              <div className="text-3xl mb-2">👥</div>
              <div className="text-sm">Select a job to see candidates</div>
            </div>
          )}
          {candidates.map(c => (
            <div key={c.id} className="rounded-xl border p-4 flex items-center gap-4 animate-slide-up"
              style={{ backgroundColor: 'var(--bg-raised)', borderColor: 'rgba(255,255,255,0.07)' }}>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-sm font-semibold" style={{ color: '#f0f4ff' }}>{c.name}</span>
                  {c.audit_trail?.some((a: any) => a.bias_flags?.length) && (
                    <span className="mono text-[10px] px-1.5 py-0.5 rounded" style={{ backgroundColor: 'rgba(255,201,71,0.1)', color: '#ffc947' }}>
                      ⚠ bias flag
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-3">
                  <StagePill stage={c.pipeline_stage} />
                  <span className="mono text-xs" style={{ color: 'rgba(255,255,255,0.3)' }}>
                    Screen: <ScoreBadge score={c.scores?.screening} size="sm" /> · Overall: <ScoreBadge score={c.scores?.overall} size="sm" />
                  </span>
                </div>
              </div>
              <div className="flex gap-2">
                <button onClick={() => runSingle(c.id, c.name)}
                  disabled={running === c.id || batchRunning}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium transition-all"
                  style={{
                    backgroundColor: running === c.id ? 'rgba(0,255,136,0.15)' : 'rgba(0,255,136,0.08)',
                    color: 'var(--accent-green)', border: '1px solid rgba(0,255,136,0.2)'
                  }}>
                  {running === c.id ? '⟳ Running' : '▶ Run'}
                </button>
                <button onClick={() => onNavigate('audit', undefined, c.id)}
                  className="px-3 py-1.5 rounded-lg text-xs"
                  style={{ backgroundColor: 'rgba(255,255,255,0.04)', color: 'rgba(255,255,255,0.4)', border: '1px solid rgba(255,255,255,0.07)' }}>
                  Audit
                </button>
              </div>
            </div>
          ))}
        </div>

        {/* Live Log */}
        <div className="rounded-xl border p-4" style={{
          backgroundColor: 'var(--bg-raised)', borderColor: 'rgba(255,255,255,0.07)', height: 'fit-content' }}>
          <div className="mono text-[10px] uppercase tracking-widest mb-3 flex items-center gap-2"
            style={{ color: 'rgba(255,255,255,0.3)' }}>
            <span className="w-1.5 h-1.5 rounded-full animate-pulse-dot"
              style={{ backgroundColor: batchRunning || running ? '#00ff88' : 'rgba(255,255,255,0.2)' }} />
            Agent Log
          </div>
          {log.length === 0 ? (
            <div className="mono text-xs" style={{ color: 'rgba(255,255,255,0.15)' }}>
              Waiting for pipeline…
            </div>
          ) : (
            <div className="space-y-1.5">
              {log.map((line, i) => (
                <div key={i} className="mono text-[11px]"
                  style={{ color: line.includes('✓') ? '#00ff88' : line.includes('✗') ? '#ff4d6d' : 'rgba(255,255,255,0.45)' }}>
                  {line}
                </div>
              ))}
            </div>
          )}

          {batchResult && (
            <div className="mt-4 pt-4 border-t" style={{ borderColor: 'rgba(255,255,255,0.07)' }}>
              <div className="mono text-[10px] uppercase tracking-widest mb-2" style={{ color: 'rgba(255,255,255,0.3)' }}>
                Bias Audit Summary
              </div>
              <div className="mono text-xs" style={{
                color: batchResult.pipeline_bias_audit?.systemic_bias ? '#ffc947' : '#00ff88'
              }}>
                {batchResult.pipeline_bias_audit?.systemic_bias ? '⚠ Patterns detected' : '✓ Pipeline clean'}
              </div>
              <div className="mono text-[11px] mt-1" style={{ color: 'rgba(255,255,255,0.35)' }}>
                Health: {batchResult.pipeline_bias_audit?.pipeline_health}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
