import { useState } from 'react'
import './index.css'
import { Sidebar } from './components/Sidebar'
import { Dashboard } from './pages/Dashboard'
import { JobsPage } from './pages/JobsPage'
import { CandidatesPage } from './pages/CandidatesPage'
import { PipelinePage } from './pages/PipelinePage'
import { AuditPage } from './pages/AuditPage'

export type Page = 'dashboard' | 'jobs' | 'candidates' | 'pipeline' | 'audit'

const API_BASE = (import.meta as any).env?.VITE_API_BASE || 'http://localhost:8000'

function App() {
  const [currentPage, setCurrentPage] = useState<Page>('dashboard')
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null)
  const [selectedCandidateId, setSelectedCandidateId] = useState<string | null>(null)

  const navigate = (page: Page, jobId?: string, candidateId?: string) => {
    setCurrentPage(page)
    if (jobId !== undefined) setSelectedJobId(jobId)
    if (candidateId !== undefined) setSelectedCandidateId(candidateId)
  }

  return (
    <div className="flex h-screen overflow-hidden" style={{ backgroundColor: 'var(--bg-void)' }}>
      <Sidebar currentPage={currentPage} onNavigate={(p) => navigate(p as Page)} />
      <main className="flex-1 overflow-y-auto">
        {currentPage === 'dashboard' && <Dashboard apiBase={API_BASE} onNavigate={navigate} />}
        {currentPage === 'jobs' && <JobsPage apiBase={API_BASE} onNavigate={navigate} selectedJobId={selectedJobId} />}
        {currentPage === 'candidates' && <CandidatesPage apiBase={API_BASE} onNavigate={navigate} selectedJobId={selectedJobId} />}
        {currentPage === 'pipeline' && <PipelinePage apiBase={API_BASE} onNavigate={navigate} selectedJobId={selectedJobId} />}
        {currentPage === 'audit' && <AuditPage apiBase={API_BASE} candidateId={selectedCandidateId} />}
      </main>
    </div>
  )
}

export default App
