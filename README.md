# Smart Hire AI

> Intelligent recruitment platform powered by multi-agent AI for bias-free hiring decisions and candidate assessment.

## 🎯 Overview

Smart Hire AI automates the recruitment process using collaborative AI agents that work together to screen candidates, assess skills, audit for bias, manage schedules, and communicate with stakeholders—all while maintaining fairness and transparency.

## ✨ Key Features

- **Multi-Agent Architecture**: Coordinator, Screener, Assessor, Bias Auditor, Communicator, and Scheduler agents
- **Bias Detection & Auditing**: Real-time bias checking across hiring decisions
- **Intelligent Resume Parsing**: Automated skill extraction and matching
- **Interview Scheduling**: Automatic calendar management and scheduling
- **Candidate Assessment**: Comprehensive skill evaluation against job requirements
- **Email Communications**: Automated candidate notifications and updates
- **Real-time Dashboard**: Monitor hiring pipeline and candidate progress
- **Firestore Integration**: Scalable backend with Google Cloud

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                  Smart Hire AI System                    │
├─────────────────────────────────────────────────────────┤
│                   Frontend (React/Vite)                  │
├─────────────────────────────────────────────────────────┤
│              Multi-Agent Backend (Python)                │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │
│  │Coordinator│ │Screener  │ │Assessor  │ │Auditor   │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘   │
│  ┌──────────────────┐ ┌──────────────────┐              │
│  │ Communicator     │ │ Scheduler        │              │
│  └──────────────────┘ └──────────────────┘              │
├─────────────────────────────────────────────────────────┤
│           Tools & Services Layer                         │
│  • Resume Parser    • Email Sender  • Skill Assessor    │
│  • Bias Checker     • Calendar Manager                  │
├─────────────────────────────────────────────────────────┤
│           Data Layer (Firestore + Firebase)             │
└─────────────────────────────────────────────────────────┘
```

For detailed architecture, see [ARCHITECTURE.md](./ARCHITECTURE.md).

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- Google Cloud Project with Firestore
- Firebase credentials

### Backend Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your Google Cloud credentials

# Run the backend
python main.py
```

### Frontend Setup

```bash
cd frontend-src

# Install dependencies
npm install
# or
pnpm install

# Start development server
npm run dev
```

Visit `http://localhost:5173` to access the dashboard.

## 📁 Project Structure

```
smart-hire-ai/
├── agents/              # Multi-agent system
│   ├── coordinator.py   # Orchestrates agent workflow
│   ├── screener.py      # Initial candidate screening
│   ├── assessor.py      # Skill assessment
│   ├── bias_auditor.py  # Bias detection & auditing
│   ├── communicator.py  # Candidate communications
│   └── scheduler.py     # Interview scheduling
├── frontend-src/        # React/Vite frontend
│   ├── src/
│   │   ├── pages/       # Dashboard, Candidates, Jobs, Pipeline
│   │   ├── components/  # UI components
│   │   └── lib/         # Utilities and API client
│   └── package.json
├── tools/               # Utility tools & services
│   ├── resume_parser.py
│   ├── skill_assessor.py
│   ├── bias_checker.py
│   ├── email_sender.py
│   └── calendar_manager.py
├── models/              # Data models
│   ├── candidate.py
│   └── job.py
├── config/              # Configuration
│   └── settings.py
├── db/                  # Database layer
│   └── firestore.py
├── frontend/            # Flask backend
│   └── app.py
├── main.py              # Entry point
├── requirements.txt     # Python dependencies
└── Dockerfile           # Container configuration
```

## 🤖 Agent System

### Coordinator
Central orchestrator that manages the workflow and communication between agents.

### Screener
Performs initial resume screening against job requirements and filters unsuitable candidates.

### Assessor
Conducts skill assessments and evaluates candidate qualifications.

### Bias Auditor
Audits hiring decisions for potential biases across demographics, geography, and other factors.

### Communicator
Manages all candidate communications via email, notifications, and updates.

### Scheduler
Handles interview scheduling, calendar availability, and meeting coordination.

## 🛠️ Tools Available

- **Resume Parser**: Extracts skills, experience, and education from resumes
- **Skill Assessor**: Evaluates candidates against job requirements
- **Bias Checker**: Detects and flags potential biases in hiring decisions
- **Email Sender**: Sends automated communications to candidates and stakeholders
- **Calendar Manager**: Integrates with Google Calendar for scheduling

## 🔒 Security & Compliance

- Environment variables for sensitive credentials
- Firestore security rules for data access control
- Bias auditing for fair hiring practices
- Data encryption in transit and at rest

## 📊 API Endpoints

Key endpoints available through the backend:

```
POST   /api/candidates           - Create candidate
GET    /api/candidates/:id       - Get candidate details
PUT    /api/candidates/:id       - Update candidate
GET    /api/jobs                 - List jobs
POST   /api/assessments          - Create assessment
GET    /api/pipeline             - Get hiring pipeline
POST   /api/schedule-interview   - Schedule interview
GET    /api/bias-audit/:id       - Get bias audit report
```

## 🚢 Deployment

### Docker
```bash
docker build -t smart-hire-ai .
docker run -p 5000:5000 -e GOOGLE_APPLICATION_CREDENTIALS=/creds.json smart-hire-ai
```

### Google Cloud Run
```bash
gcloud run deploy smart-hire-ai --source . --platform managed
```

See [deploy.sh](./deploy.sh) for detailed deployment instructions.

## 📝 License

MIT License - see LICENSE file for details

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📧 Contact & Support

For issues, questions, or suggestions, please open an issue on GitHub.

## 🎓 Built with

- **Frontend**: React 18, Vite, TypeScript, Tailwind CSS, shadcn/ui
- **Backend**: Python, Flask, Google Gemini AI
- **Database**: Firestore, Firebase
- **Infrastructure**: Google Cloud Platform, Docker
- **Agents**: Multi-agent orchestration with Gemini API

---

**Smart Hire AI** - Making hiring smarter, fairer, and more efficient.
