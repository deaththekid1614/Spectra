# 🌌 Spectra

> **AI-Powered Startup Intelligence Platform**
> 
> *"Don't guess. Know before you build."*

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61DAFB.svg)](https://reactjs.org)
[![Vite](https://img.shields.io/badge/Vite-646CFF.svg)](https://vitejs.dev)
[![Tailwind](https://img.shields.io/badge/Tailwind-38B2AC.svg)](https://tailwindcss.com)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## 📸 What It Does

**Spectra** is an intelligent startup evaluation platform that takes your raw idea and transforms it into actionable market intelligence — in seconds.

Submit your startup concept and get:
- 🎯 **Viability Score** (0-100) — data-backed, not guesswork
- 🏢 **Competitor Landscape** — who else is in your space, how far ahead they are
- 📊 **Market Signals** — trends, sentiment, investment activity
- 💰 **5-Year Financial Projections** — revenue, burn rate, runway
- ⚠️ **Risk Analysis** — what could kill your startup, and how to survive it
- 🚀 **Go-to-Market Roadmap** — practical steps to launch
- ✅❌ **Investor Verdict** — why they might fund you or pass

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🤖 **AI-Powered Analysis** | Local LLM via Ollama — no API keys, no cloud costs |
| 🏎️ **Lightning Fast** | Sub-second report generation on modest hardware |
| 🎨 **Dark Theme Dashboard** | Clean, modern UI with interactive charts |
| 📈 **Interactive Charts** | Revenue projections, market trends, risk heatmaps |
| 💾 **Local Report History** | All analyses saved in your browser |
| 🔒 **Privacy First** | Your ideas never leave your machine |
| 🌍 **Domain-Aware** | AI, HealthTech, FinTech, EdTech, AgriTech, SpaceTech + more |

---

## 🛠️ Tech Stack

### Backend
- **FastAPI** — high-performance Python API framework
- **Pydantic** — data validation and settings management
- **Ollama** — local LLM inference (llama3.1:8b)
- **Uvicorn** — lightning-fast ASGI server

### Frontend
- **React 18** — modern UI library
- **Vite** — next-gen build tool
- **Tailwind CSS** — utility-first styling
- **Recharts** — composable charting library
- **Lucide React** — beautiful icons

---

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Node.js 18+
- Ollama (local LLM)

### 1. Clone the Repository
```bash
git clone https://github.com/prajwals-uk/Spectra.git
cd Spectra
```

### 2. Setup Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Start Ollama (in separate terminal)
ollama serve
ollama pull llama3.1:8b

# Start backend
python3 main.py
```
Backend runs at `http://localhost:8000`

### 3. Setup Frontend
```bash
cd frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:5173`

### 4. Open in Browser
Navigate to `http://localhost:5173` and start analyzing! 🎉

---

## 📡 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/domains` | GET | List supported domains |
| `/api/analyze` | POST | Full startup analysis |
| `/api/quick-score` | POST | Quick viability score |

### Example: Analyze a Startup
```bash
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "name": "NeuroFlow",
    "description": "AI-powered brain-computer interface for meditation",
    "domain": "AI",
    "stage": "idea",
    "team_size": 3,
    "funding_goal": 500000
  }'
```

---

## 📁 Project Structure

```
Spectra/
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── config.py               # App configuration
│   ├── requirements.txt          # Python dependencies
│   ├── models/
│   │   └── schemas.py          # Pydantic data models
│   ├── services/
│   │   ├── market_intel.py     # Market signal analysis
│   │   ├── competitor_analyzer.py  # Competitor discovery
│   │   ├── financial_model.py  # Financial projections
│   │   ├── risk_engine.py      # Risk assessment
│   │   └── report_generator.py # Report orchestration
│   └── utils/
│       ├── scrapers.py         # Web scraping utilities
│       └── vector_store.py     # Vector database wrapper
├── frontend/
│   ├── src/
│   │   ├── App.jsx             # Main application
│   │   ├── main.jsx            # Entry point
│   │   ├── services/
│   │   │   └── api.js          # API client
│   │   └── components/
│   │       ├── IdeaForm.jsx    # Idea submission form
│   │       ├── Dashboard.jsx   # Analysis dashboard
│   │       ├── CompetitorMap.jsx
│   │       ├── MarketSignals.jsx
│   │       ├── FinancialModel.jsx
│   │       ├── RiskAnalysis.jsx
│   │       └── ReportViewer.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
└── README.md
```

---

## 🎯 Sample Ideas to Test

| Startup | Domain | Expected Insight |
|---------|--------|------------------|
| **NeuroFlow** | AI | Brain-computer interface for meditation |
| **FarmSync** | AgriTech | IoT precision farming for smallholders |
| **MediChain** | HealthTech | Blockchain-based health records |
| **EduVR** | EdTech | VR classrooms for rural schools |
| **GreenPay** | FinTech | Carbon credit marketplace |

---

## 🔮 Future Roadmap

- [ ] Real-time competitor monitoring
- [ ] Patent landscape analysis
- [ ] Founder team strength scoring
- [ ] Investor matching engine
- [ ] Export to PDF/Notion
- [ ] Multi-language support
- [ ] Mobile app (React Native)
- [ ] Pitch deck generator

---

## 🤝 Contributing

Contributions are welcome! Feel free to open issues or submit PRs.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing`)
5. Open a Pull Request

---

## 📜 License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- Built with passion by **Prajwal S**
- Powered by [Ollama](https://ollama.ai) for local AI inference
- Inspired by every founder who dared to start

---

> *"The best time to validate your idea was yesterday. The second best time is now."*

**⭐ Star this repo if you found it useful!**
