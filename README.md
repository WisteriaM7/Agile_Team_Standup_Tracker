# 🏃 Agile Team Standup Tracker

An AI-powered async standup system using **Streamlit + Ollama**.  
No paid APIs. Runs fully offline on your machine.

## 🤖 AI Agents

| Agent | Role |
|-------|------|
| **Summary Agent** | Summarizes all team updates into a concise digest |
| **Blocker Detector** | Identifies, categorizes, and suggests fixes for blockers |
| **Sprint Progress Estimator** | Forecasts sprint completion and team velocity |

## 📁 Project Structure

```
standup_tracker/
├── app.py              # Main Streamlit UI
├── agents.py           # 3 Ollama-powered AI agents
├── storage.py          # Sprint data persistence + export
├── requirements.txt    # Python dependencies
├── sprint_data/        # Auto-created: stores sprint JSON files
└── README.md
```

## ⚙️ Setup

### 1. Install Ollama
Download from [ollama.com](https://ollama.com)

### 2. Pull a Model
```bash
ollama pull llama3.2
```
> You can also use `mistral`, `gemma2`, `phi3`. Update `MODEL` in `agents.py`.

### 3. Start Ollama
```bash
ollama serve
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 5. Run the App
```bash
streamlit run app.py
```

## 🚀 How to Use

1. **Create a Sprint** — Set name, goal, and dates in the sidebar
2. **Submit Updates** — Each team member submits their daily standup
3. **Team Dashboard** — See today's updates and team health overview
4. **AI Analysis** — Run agents individually or all at once
5. **Export** — Download daily or weekly digests as `.txt` files

## 📤 Export Formats

- **Daily Digest** — All updates for today with summary stats
- **Weekly Digest** — Grouped by day for the past 7 days with weekly totals

## 💾 Data Storage

All data is stored locally in `sprint_data/` as JSON files:
- `{sprint-name}_meta.json` — sprint goal and dates
- `{sprint-name}_updates.json` — all standup entries

## 🔧 Customization

- **Change model**: Edit `MODEL = "llama3.2"` in `agents.py`
- **Add team members**: No config needed — just type your name when submitting
- **Multiple sprints**: Create as many sprints as needed via the sidebar
