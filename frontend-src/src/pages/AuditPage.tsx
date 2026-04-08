import { useState, useEffect } from 'react'
import { api } from '../lib/api'
import { StagePill } from '../components/StagePill'
import { ScoreBadge } from '../components/ScoreBadge'

interface AuditPageProps {
  apiBase: string
  candidateId: string | null
}

const AGENT_META: Record<string, { icon: string; color: string }> = {
  screener:     { icon: '📄', color: '#4d9fff' },
  assessor:     { icon: '🎯', color: '#ffc947' },
  bias_auditor: { icon: '⚖️', color: '#a78bfa' },
  scheduler:    { icon: '📅', color: '#00ff88' },
  communicator: { icon: '✉️', color: '#00ff88' },
}

export function AuditPage({ apiBase, candidateId }: AuditPageProps) {
  const [inputId, setInputId] = useState(candidateId || '')
  const [audit, setAudit] = useState<any | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (candidateId) { setInputId(candidateId); fetchAudit(candidateId) }
  }, [candidateId])

  const fetchAudit = async (id: string) => {
    if (!id) return
    setLoading(true)
    setError(null)
    try {
      const res = await api.get(apiBase, `/api/candidates/${id}/audit`)
      setAudit(res)
    } catch (e: any) {
      setError('Candidate not found')
      setAudit(null)
    }
    setLoading(false)
  }

  const allBiasFlags = audit?.bias_flags || []

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <div className="mb-8 animate-slide-up">
        <div className="mono text-xs mb-1 uppercase tracking-widest" style={{ color: 'var(--accent-green)' }}>
          Transparency
        </div>
        <h1 className="text-2xl font-bold" style={{ color: '#f0f4ff' }}>Audit Trail</h1>
        <p className="text-sm mt-1" style={{ color: 'rgba(255,255,255,0.35)' }}>
          Every decision. Every reason. Full transparency.
        </p>
      </div>

      {/* Search */}
      <div className="flex gap-3 mb-6">
        <input value={inputId} onChange={e => setInputId(e.target.value)}
          placeholder="Paste candidate ID…"
          onKeyDown={e => e.key === 'Enter' && fetchAudit(inputId)}
          className="flex-1 px-4 py-2.5 rounded-lg text-sm mono outline-none"
          style={{ backgroundColor: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', color: '#f0f4ff' }} />
        <button onClick={() => fetchAudit(inputId)} disabled={loading}
          className="px-5 py-2.5 rounded-lg text-sm font-semibold"
          style={{ backgroundColor: 'var(--accent-green)', color: '#04050a' }}>
          {loading ? '⟳' : 'Load Audit'}
        </button>
      </div>

      {error && <div className="mono text-sm mb-4" style={{ color: '#ff4d6d' }}>{error}</div>}

      {audit && (
        <div className="animate-slide-up">
          {/* Candidate Header */}
          <div className="rounded-xl border p-5 mb-5" style={{
            backgroundColor: 'var(--bg-raised)', borderColor: 'rgba(255,255,255,0.07)' }}>
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 className="text-xl font-bold mb-1" style={{ color: '#f0f4ff', fontFamily: 'Syne, sans-serif' }}>
                  {audit.name}
                </h2>
                <div className="flex items-center gap-3">
                  <StagePill stage={audit.pipeline_stage} />
                  <span className="mono text-xs" style={{ color: 'rgba(255,255,255,0.3)' }}>
                    {audit.total_decisions} decisions recorded
                  </span>
                </div>
              </div>
              <div className="text-right">
                <div className="mono text-xs mb-1" style={{ color: 'rgba(255,255,255,0.3)' }}>Overall Score</div>
                <ScoreBadge score={audit.scores?.overall ?? audit.scores?.screening} size="lg" />
              </div>
            </div>

            {/* Score breakdown */}
            <div className="grid grid-cols-3 gap-3 mt-4">
              {[
                { label: 'Screening', score: audit.scores?.screening, color: '#4d9fff' },
                { label: 'Assessment', score: audit.scores?.assessment, color: '#ffc947' },
                { label: 'Overall', score: audit.scores?.overall, color: '#00ff88' },
              ].map(s => (
                <div key={s.label} className="rounded-lg p-3 text-center"
                  style={{ backgroundColor: 'rgba(255,255,255,0.03)', border: `1px solid ${s.color}20` }}>
                  <div className="mono text-[10px] mb-1 uppercase tracking-wider" style={{ color: 'rgba(255,255,255,0.3)' }}>{s.label}</div>
                  <div className="text-2xl font-bold" style={{ fontFamily: 'Syne, sans-serif', color: s.color }}>
                    {s.score ?? '—'}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Bias Status */}
          <div className="rounded-xl border p-4 mb-5" style={{
            backgroundColor: allBiasFlags.length ? 'rgba(255,201,71,0.05)' : 'rgba(0,255,136,0.04)',
            borderColor: allBiasFlags.length ? 'rgba(255,201,71,0.2)' : 'rgba(0,255,136,0.15)' }}>
            <div className="flex items-center gap-2">
              <span className="text-lg">{allBiasFlags.length ? '⚠️' : '✅'}</span>
              <div>
                <div className="text-sm font-semibold" style={{
                  color: allBiasFlags.length ? '#ffc947' : '#00ff88', fontFamily: 'Syne, sans-serif' }}>
                  {allBiasFlags.length ? `${allBiasFlags.length} Bias Flag(s) Detected` : 'No Bias Detected'}
                </div>
                {allBiasFlags.length > 0 && (
                  <div className="mono text-xs mt-0.5" style={{ color: 'rgba(255,255,255,0.4)' }}>
                    {allBiasFlags.join(' · ')}
                  </div>
                )}
                {allBiasFlags.length === 0 && (
                  <div className="mono text-xs mt-0.5" style={{ color: 'rgba(255,255,255,0.3)' }}>
                    All decisions based on job-relevant criteria only
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Audit Timeline */}
          <div className="mono text-[10px] uppercase tracking-widest mb-4" style={{ color: 'rgba(255,255,255,0.3)' }}>
            Decision Timeline ({audit.audit_trail?.length || 0} entries)
          </div>

          <div className="relative">
            {/* Vertical line */}
            <div className="absolute left-5 top-0 bottom-0 w-px" style={{ backgroundColor: 'rgba(255,255,255,0.07)' }} />

            <div className="space-y-3">
              {(audit.audit_trail || []).map((entry: any, i: number) => {
                const meta = AGENT_META[entry.agent] || { icon: '🤖', color: '#8b9ab8' }
                return (
                  <div key={i} className="relative flex gap-4 animate-slide-up" style={{ animationDelay: `${i * 0.05}s` }}>
                    {/* Icon */}
                    <div className="w-10 h-10 rounded-full shrink-0 flex items-center justify-center text-base z-10"
                      style={{ backgroundColor: `${meta.color}15`, border: `1px solid ${meta.color}40` }}>
                      {meta.icon}
                    </div>

                    {/* Content */}
                    <div className="flex-1 rounded-xl border p-4 mb-1" style={{
                      backgroundColor: 'var(--bg-raised)', borderColor: 'rgba(255,255,255,0.06)' }}>
                      <div className="flex items-start justify-between gap-3 mb-2">
                        <div>
                          <span className="text-xs font-semibold capitalize" style={{ color: meta.color, fontFamily: 'Syne, sans-serif' }}>
                            {entry.agent?.replace('_', ' ')} Agent
                          </span>
                          <span className="mono text-[10px] ml-2 px-1.5 py-0.5 rounded"
                            style={{ backgroundColor: 'rgba(255,255,255,0.05)', color: 'rgba(255,255,255,0.4)' }}>
                            {entry.action}
                          </span>
                        </div>
                        <div className="flex items-center gap-2 shrink-0">
                          {entry.score !== null && entry.score !== undefined && (
                            <div className="mono text-xs px-2 py-0.5 rounded"
                              style={{ backgroundColor: `${meta.color}15`, color: meta.color }}>
                              {entry.score}/100
                            </div>
                          )}
                          {entry.bias_flags?.length > 0 && (
                            <div className="mono text-[10px] px-1.5 py-0.5 rounded"
                              style={{ backgroundColor: 'rgba(255,201,71,0.1)', color: '#ffc947' }}>
                              ⚠ {entry.bias_flags.join(', ')}
                            </div>
                          )}
                        </div>
                      </div>
                      <p className="text-sm leading-relaxed" style={{ color: 'rgba(255,255,255,0.6)' }}>
                        {entry.reasoning}
                      </p>
                      <div className="mono text-[10px] mt-2" style={{ color: 'rgba(255,255,255,0.2)' }}>
                        {entry.timestamp}
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        </div>
      )}

      {!audit && !loading && !error && (
        <div className="text-center py-20" style={{ color: 'rgba(255,255,255,0.2)' }}>
          <div className="text-4xl mb-3">🔍</div>
          <div className="text-sm">Enter a candidate ID to view their full audit trail</div>
          <div className="mono text-xs mt-2" style={{ color: 'rgba(255,255,255,0.15)' }}>
            Every AI decision explained. Full transparency.
          </div>
        </div>
      )}
    </div>
  )
}
