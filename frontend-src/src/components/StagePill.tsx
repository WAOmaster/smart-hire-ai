const STAGE_CONFIG: Record<string, { color: string; bg: string; label: string }> = {
  uploaded:   { color: '#8b9ab8', bg: 'rgba(139,154,184,0.1)', label: 'Uploaded' },
  screening:  { color: '#4d9fff', bg: 'rgba(77,159,255,0.1)',  label: 'Screening' },
  screened:   { color: '#4d9fff', bg: 'rgba(77,159,255,0.12)', label: 'Screened' },
  assessing:  { color: '#ffc947', bg: 'rgba(255,201,71,0.1)',  label: 'Assessing' },
  assessed:   { color: '#ffc947', bg: 'rgba(255,201,71,0.12)', label: 'Assessed' },
  bias_review:{ color: '#a78bfa', bg: 'rgba(167,139,250,0.1)', label: 'Bias Review' },
  scheduling: { color: '#00ff88', bg: 'rgba(0,255,136,0.08)',  label: 'Scheduling' },
  scheduled:  { color: '#00ff88', bg: 'rgba(0,255,136,0.12)',  label: 'Scheduled ✓' },
  rejected:   { color: '#ff4d6d', bg: 'rgba(255,77,109,0.1)',  label: 'Rejected' },
  offered:    { color: '#00ff88', bg: 'rgba(0,255,136,0.15)',  label: 'Offered 🎉' },
}

export function StagePill({ stage }: { stage: string }) {
  const cfg = STAGE_CONFIG[stage] || { color: '#8b9ab8', bg: 'rgba(139,154,184,0.1)', label: stage }
  return (
    <span className="mono text-[10px] font-medium px-2 py-0.5 rounded-full uppercase tracking-wider"
      style={{ color: cfg.color, backgroundColor: cfg.bg, border: `1px solid ${cfg.color}30` }}>
      {cfg.label}
    </span>
  )
}
