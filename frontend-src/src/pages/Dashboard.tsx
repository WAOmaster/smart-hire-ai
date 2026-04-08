import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { StatCard } from '../components/StatCard'
import { StagePill } from '../components/StagePill'
import { ScoreBadge } from '../components/ScoreBadge'
import type { Page } from '../App'

interface DashboardProps {
  apiBase: string
  onNavigate: (page: Page, jobId?: string, candidateId?: string) => void
}

export function Dashboard({ apiBase, onNavigate }: DashboardProps) {
  const [jobs, setJobs] = useState<any[]>([])
  const [selectedJob, setSelectedJob] = useState<any | null>(null)
  const [dashboard, setDashboard] = useState<any | null>(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    api.get(apiBase, '/api/jobs').then(r => {
      setJobs(r.jobs || [])
      if (r.jobs?.length) selectJob(r.jobs[0].id)
    }).catch(() => {})
  }, [])

  const selectJob = async (jobId: string) => {
    setLoading(true)
    try {
      const d = await api.get(apiBase, `/api/dashboard/${jobId}`)
      setSelectedJob(d.job)
      setDashboard(d)
    } catch { }
    setLoading(false)
  }

  const stats = dashboard?.stats
  const leaderboard = dashboard?.leaderboard || []

  return (
    <div className="p-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="mb-8 animate-slide-up">
        <div className="mono text-xs mb-2 uppercase tracking-widest" style={{ color: 'var(--accent-green)' }}>
          SmartHire AI · Dashboard
        </div>
        <h1 className="text-3xl font-bold mb-1" style={{ color: '#f0f4ff' }}>
          Recruitment Intelligence
        </h1>
        <p className="text-sm" style={{ color: 'rgba(255,255,255,0.4)' }}>
          Multi-agent pipeline · Skill-first · Transparent by design
        </p>
      </div>

      {/* Job selector */}
      {jobs.length > 0 && (
        <div className="flex gap-2 mb-8 flex-wrap">
          {jobs.map(j => (
            <button key={j.id} onClick={() => selectJob(j.id)}
              className="px-4 py-1.5 rounded-full text-xs font-medium mono transition-all"
              style={{
                backgroundColor: selectedJob?.id === j.id ? 'var(--accent-green)' : 'rgba(255,255,255,0.05)',
                color: selectedJob?.id === j.id ? '#04050a' : 'rgba(255,255,255,0.5)',
                border: '1px solid',
                borderColor: selectedJob?.id === j.id ? 'var(--accent-green)' : 'rgba(255,255,255,0.08)',
              }}>
              {j.title}
            </button>
          ))}
        </div>
      )}

      {!selectedJob && !loading && (
        <EmptyState onNavigate={onNavigate} />
      )}

      {loading && <LoadingGrid />}

      {selectedJob && !loading && (
        <>
          {/* KPI Row */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            <StatCard label="Total Candidates" value={stats?.total ?? 0}
              accent="var(--accent-blue)" />
            <StatCard label="Interviews Scheduled" value={stats?.stages?.scheduled ?? 0}
              accent="var(--accent-green)" />
            <StatCard label="Avg Screen Score" value={stats?.avg_screening_score ?? '—'}
              sub="out of 100" accent="var(--accent-amber)" />
            <StatCard label="Avg Assess Score" value={stats?.avg_assessment_score ?? '—'}
              sub="out of 100" accent="var(--accent-purple)" />
          </div>

          {/* Pipeline Funnel + Leaderboard */}
          <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
            {/* Funnel */}
            <div className="lg:col-span-2 rounded-xl border p-5" style={{
              backgroundColor: 'var(--bg-raised)', borderColor: 'rgba(255,255,255,0.07)' }}>
              <div className="mono text-[10px] uppercase tracking-widest mb-4"
                style={{ color: 'rgba(255,255,255,0.3)' }}>Pipeline Funnel</div>

              {[
                { stage: 'uploaded', color: '#8b9ab8' },
                { stage: 'screened', color: '#4d9fff' },
                { stage: 'assessed', color: '#ffc947' },
                { stage: 'scheduled', color: '#00ff88' },
                { stage: 'rejected', color: '#ff4d6d' },
              ].map(({ stage, color }) => {
                const count = stats?.stages?.[stage] ?? 0
                const maxCount = stats?.total || 1
                const pct = Math.round((count / maxCount) * 100)
                return (
                  <div key={stage} className="mb-3">
                    <div className="flex justify-between mb-1">
                      <span className="text-xs capitalize" style={{ color: 'rgba(255,255,255,0.5)' }}>{stage}</span>
                      <span className="mono text-xs font-semibold" style={{ color }}>{count}</span>
                    </div>
                    <div className="h-1.5 rounded-full" style={{ backgroundColor: 'rgba(255,255,255,0.06)' }}>
                      <div className="h-1.5 rounded-full transition-all duration-700"
                        style={{ width: `${pct}%`, backgroundColor: color, opacity: 0.8 }} />
                    </div>
                  </div>
                )
              })}
            </div>

            {/* Leaderboard */}
            <div className="lg:col-span-3 rounded-xl border p-5" style={{
              backgroundColor: 'var(--bg-raised)', borderColor: 'rgba(255,255,255,0.07)' }}>
              <div className="mono text-[10px] uppercase tracking-widest mb-4"
                style={{ color: 'rgba(255,255,255,0.3)' }}>Candidate Leaderboard</div>

              {leaderboard.length === 0 ? (
                <div className="text-center py-8" style={{ color: 'rgba(255,255,255,0.2)' }}>
                  <div className="text-2xl mb-2">📋</div>
                  <div className="text-sm">No candidates yet</div>
                </div>
              ) : (
                <div className="space-y-2">
                  {leaderboard.slice(0, 8).map((c: any, i: number) => (
                    <div key={c.id}
                      onClick={() => onNavigate('audit', undefined, c.id)}
                      className="flex items-center gap-3 px-3 py-2.5 rounded-lg cursor-pointer transition-all"
                      style={{ backgroundColor: i < 3 ? 'rgba(0,255,136,0.04)' : 'rgba(255,255,255,0.02)',
                        border: '1px solid rgba(255,255,255,0.05)' }}>
                      <span className="mono text-xs w-4 text-center" style={{
                        color: i === 0 ? '#ffc947' : i === 1 ? '#b0bec5' : i === 2 ? '#cd7f32' : 'rgba(255,255,255,0.25)'
                      }}>
                        {i < 3 ? ['🥇','🥈','🥉'][i] : `${i+1}`}
                      </span>
                      <div className="flex-1 min-w-0">
                        <div className="text-sm font-medium truncate" style={{ color: '#f0f4ff' }}>{c.name}</div>
                        <StagePill stage={c.stage} />
                      </div>
                      <div className="text-right">
                        <ScoreBadge score={c.overall_score ?? c.screening_score} size="md" />
                        {c.bias_flags?.length > 0 && (
                          <div className="mono text-[10px]" style={{ color: '#ffc947' }}>⚠ flags</div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Agent Activity */}
          <div className="mt-6 rounded-xl border p-5" style={{
            backgroundColor: 'var(--bg-raised)', borderColor: 'rgba(255,255,255,0.07)' }}>
            <div className="mono text-[10px] uppercase tracking-widest mb-4"
              style={{ color: 'rgba(255,255,255,0.3)' }}>Agent Architecture</div>
            <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
              {[
                { name: 'Coordinator', role: 'Orchestrator', color: '#00ff88', icon: '⚡' },
                { name: 'Screener', role: 'Resume Parser', color: '#4d9fff', icon: '📄' },
                { name: 'Assessor', role: 'Skill Tester', color: '#ffc947', icon: '🎯' },
                { name: 'Bias Auditor', role: 'Fairness Check', color: '#a78bfa', icon: '⚖️' },
                { name: 'Scheduler', role: 'Calendar API', color: '#00ff88', icon: '📅' },
              ].map(agent => (
                <div key={agent.name} className="rounded-lg p-3 text-center"
                  style={{ backgroundColor: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)' }}>
                  <div className="text-xl mb-1">{agent.icon}</div>
                  <div className="text-xs font-semibold mb-0.5" style={{ color: agent.color, fontFamily: 'Syne, sans-serif' }}>
                    {agent.name}
                  </div>
                  <div className="text-[10px]" style={{ color: 'rgba(255,255,255,0.3)' }}>{agent.role}</div>
                  <div className="mt-2 flex items-center justify-center gap-1">
                    <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: '#00ff88' }} />
                    <span className="mono text-[9px]" style={{ color: 'rgba(255,255,255,0.25)' }}>online</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  )
}

function EmptyState({ onNavigate }: { onNavigate: any }) {
  return (
    <div className="flex flex-col items-center justify-center py-24 animate-slide-up">
      <div className="text-5xl mb-4">🎯</div>
      <h2 className="text-xl font-bold mb-2" style={{ color: '#f0f4ff', fontFamily: 'Syne, sans-serif' }}>
        Welcome to SmartHire AI
      </h2>
      <p className="text-sm mb-6 text-center max-w-sm" style={{ color: 'rgba(255,255,255,0.4)' }}>
        Skill-first, transparent recruitment powered by Google ADK and Gemini 2.0 Flash.
        Start by creating a job posting.
      </p>
      <button onClick={() => onNavigate('jobs')}
        className="px-6 py-2.5 rounded-lg text-sm font-semibold transition-all"
        style={{ backgroundColor: 'var(--accent-green)', color: '#04050a' }}>
        Create First Job →
      </button>
    </div>
  )
}

function LoadingGrid() {
  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
      {[...Array(4)].map((_, i) => (
        <div key={i} className="h-28 rounded-xl shimmer-bg" />
      ))}
    </div>
  )
}
