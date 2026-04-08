interface StatCardProps {
  label: string
  value: string | number
  sub?: string
  accent?: string
  icon?: React.ReactNode
}

export function StatCard({ label, value, sub, accent = 'var(--accent-green)', icon }: StatCardProps) {
  return (
    <div className="rounded-xl p-5 border animate-slide-up" style={{
      backgroundColor: 'var(--bg-raised)',
      borderColor: 'rgba(255,255,255,0.07)',
    }}>
      <div className="flex items-start justify-between mb-3">
        <span className="text-[11px] mono uppercase tracking-widest" style={{ color: 'rgba(255,255,255,0.3)' }}>
          {label}
        </span>
        {icon && <span style={{ color: 'rgba(255,255,255,0.2)' }}>{icon}</span>}
      </div>
      <div className="text-3xl font-bold mb-1" style={{ fontFamily: 'Syne, sans-serif', color: accent }}>
        {value}
      </div>
      {sub && <div className="text-[12px]" style={{ color: 'rgba(255,255,255,0.35)' }}>{sub}</div>}
    </div>
  )
}
