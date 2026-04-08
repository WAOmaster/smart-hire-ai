interface ScoreBadgeProps {
  score: number | null | undefined
  size?: 'sm' | 'md' | 'lg'
}

export function ScoreBadge({ score, size = 'md' }: ScoreBadgeProps) {
  if (score === null || score === undefined) {
    return <span className="mono text-xs" style={{ color: 'rgba(255,255,255,0.2)' }}>—</span>
  }

  const color = score >= 75 ? '#00ff88' : score >= 50 ? '#ffc947' : '#ff4d6d'
  const sizes = { sm: 'text-xs', md: 'text-sm', lg: 'text-base' }

  return (
    <span className={`mono font-semibold ${sizes[size]}`} style={{ color }}>
      {score}
    </span>
  )
}
