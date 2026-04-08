

interface SidebarProps {
  currentPage: string
  onNavigate: (page: string) => void
}

const navItems = [
  { id: 'dashboard', label: 'Overview', icon: GridIcon },
  { id: 'jobs', label: 'Jobs', icon: BriefcaseIcon },
  { id: 'candidates', label: 'Candidates', icon: UsersIcon },
  { id: 'pipeline', label: 'Pipeline', icon: FlowIcon },
  { id: 'audit', label: 'Audit Trail', icon: ShieldIcon },
]

export function Sidebar({ currentPage, onNavigate }: SidebarProps) {
  return (
    <aside className="flex flex-col w-[220px] border-r shrink-0" style={{
      backgroundColor: 'var(--bg-surface)',
      borderColor: 'rgba(255,255,255,0.06)',
      height: '100vh',
    }}>
      {/* Logo */}
      <div className="px-5 py-6 border-b" style={{ borderColor: 'rgba(255,255,255,0.06)' }}>
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg flex items-center justify-center text-sm font-bold"
            style={{ background: 'linear-gradient(135deg, #00ff88, #00cc6a)', color: '#04050a' }}>
            S
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight" style={{ fontFamily: 'Syne, sans-serif', color: '#f0f4ff' }}>
              SmartHire
            </div>
            <div className="text-[10px] mono" style={{ color: 'var(--accent-green)', letterSpacing: '0.08em' }}>
              AI · v1.0
            </div>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-0.5">
        {navItems.map(({ id, label, icon: Icon }) => {
          const active = currentPage === id
          return (
            <button
              key={id}
              onClick={() => onNavigate(id)}
              className="w-full flex items-center gap-3 px-3 py-2.5 rounded-md text-left transition-all duration-150"
              style={{
                backgroundColor: active ? 'rgba(0,255,136,0.08)' : 'transparent',
                border: active ? '1px solid rgba(0,255,136,0.2)' : '1px solid transparent',
                color: active ? 'var(--accent-green)' : 'rgba(255,255,255,0.45)',
              }}
            >
              <Icon size={15} />
              <span className="text-[13px] font-medium">{label}</span>
              {active && (
                <div className="ml-auto w-1 h-1 rounded-full" style={{ backgroundColor: 'var(--accent-green)' }} />
              )}
            </button>
          )
        })}
      </nav>

      {/* Agent Status */}
      <div className="px-4 py-4 border-t mx-3 mb-4 rounded-lg" style={{
        borderColor: 'rgba(255,255,255,0.06)',
        backgroundColor: 'rgba(0,255,136,0.04)',
        border: '1px solid rgba(0,255,136,0.1)',
      }}>
        <div className="text-[10px] mono mb-2" style={{ color: 'rgba(255,255,255,0.3)', letterSpacing: '0.1em' }}>
          AGENTS ONLINE
        </div>
        {['Screener', 'Assessor', 'Bias Audit', 'Scheduler'].map(a => (
          <div key={a} className="flex items-center gap-2 mb-1">
            <span className="w-1.5 h-1.5 rounded-full animate-pulse-dot" style={{ backgroundColor: 'var(--accent-green)' }} />
            <span className="text-[11px]" style={{ color: 'rgba(255,255,255,0.45)' }}>{a}</span>
          </div>
        ))}
      </div>

      {/* Google Badge */}
      <div className="px-5 pb-5">
        <div className="text-[10px] mono" style={{ color: 'rgba(255,255,255,0.2)', letterSpacing: '0.08em' }}>
          POWERED BY
        </div>
        <div className="flex items-center gap-1 mt-1">
          {['#4285F4','#EA4335','#FBBC04','#34A853'].map((c, i) => (
            <div key={i} className="w-2 h-2 rounded-sm" style={{ backgroundColor: c }} />
          ))}
          <span className="text-[11px] ml-1" style={{ color: 'rgba(255,255,255,0.3)' }}>Google ADK</span>
        </div>
      </div>
    </aside>
  )
}

// Icons
function GridIcon({ size = 16 }: { size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 16 16" fill="none">
    <rect x="1" y="1" width="6" height="6" rx="1" fill="currentColor" opacity="0.8"/>
    <rect x="9" y="1" width="6" height="6" rx="1" fill="currentColor" opacity="0.8"/>
    <rect x="1" y="9" width="6" height="6" rx="1" fill="currentColor" opacity="0.8"/>
    <rect x="9" y="9" width="6" height="6" rx="1" fill="currentColor" opacity="0.8"/>
  </svg>
}
function BriefcaseIcon({ size = 16 }: { size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 16 16" fill="none">
    <rect x="1" y="5" width="14" height="9" rx="1.5" stroke="currentColor" strokeWidth="1.5"/>
    <path d="M5 5V4a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v1" stroke="currentColor" strokeWidth="1.5"/>
    <path d="M1 9h14" stroke="currentColor" strokeWidth="1.5" opacity="0.5"/>
  </svg>
}
function UsersIcon({ size = 16 }: { size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 16 16" fill="none">
    <circle cx="6" cy="5" r="2.5" stroke="currentColor" strokeWidth="1.5"/>
    <path d="M1 14c0-3 2-4 5-4s5 1 5 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
    <circle cx="12" cy="5" r="2" stroke="currentColor" strokeWidth="1.3" opacity="0.6"/>
    <path d="M14 13c0-2-1-3-2-3" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" opacity="0.6"/>
  </svg>
}
function FlowIcon({ size = 16 }: { size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 16 16" fill="none">
    <circle cx="2.5" cy="8" r="1.5" stroke="currentColor" strokeWidth="1.5"/>
    <circle cx="8" cy="3" r="1.5" stroke="currentColor" strokeWidth="1.5"/>
    <circle cx="8" cy="13" r="1.5" stroke="currentColor" strokeWidth="1.5"/>
    <circle cx="13.5" cy="8" r="1.5" stroke="currentColor" strokeWidth="1.5"/>
    <path d="M4 8h2.5M9.5 3.5l2.5 4M9.5 12.5l2.5-4" stroke="currentColor" strokeWidth="1.2" opacity="0.6"/>
  </svg>
}
function ShieldIcon({ size = 16 }: { size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 16 16" fill="none">
    <path d="M8 1.5L2 4v4c0 3.5 2.5 5.5 6 6.5 3.5-1 6-3 6-6.5V4L8 1.5z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round"/>
    <path d="M5.5 8l2 2 3-3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
  </svg>
}
