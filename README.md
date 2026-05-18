# 🃏 GitHub Dev Card Generator

An AI-powered GitHub profile card generator built with **Google ADK**, **FastMCP**, **Gemini 2.5 Flash**, **FastAPI**, and a static HTML frontend that completely automates generating personalized developer cards.

With a powerful backend designed to smartly aggregate and analyze data, this tool provides a lightning-fast experience for summarizing a developer's GitHub profile, creating an aesthetic HTML card, and deploying seamlessly to **Google Cloud Run**.

## 🌟 Key Features

- **🧠 AI-Powered Analysis**: Utilizes Gemini 2.5 Flash through the Google ADK to deeply analyze GitHub profiles.
- **🏗️ FastMCP Integration**: Robust tools for scraping GitHub REST APIs and generating precise HTML structures.
- **⚡ Fast Backend**: Built on FastAPI for rapid response generation and scalable agent executions.
- **☁️ Cloud Ready**: Easy deployment configurations to get your app live on Google Cloud Run.
- **💾 Persistent Memory (Optional)**: Remember user preferences (theme, dark/light, preferred languages) across sessions using Vertex AI.

## 🚀 Setup & Installation

### 1. Prerequisites
- Python 3.12+
- `uv` (`pip install uv`) (optional but recommended)
- A Gemini API key (https://aistudio.google.com)

### 2. Setup Configuration
```bash
cp .env.example .env
# Fill in GEMINI_API_KEY and GOOGLE_CLOUD_PROJECT in .env
```

### 3. Local Development
Everything (frontend and backend) runs on a single server!

```bash
cd app

# Create virtual environment
python -m venv .venv

# Windows
.\.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the server
uvicorn main:app --reload --port 8080
```

> **Note:** The entire app runs at `http://localhost:8080`.
> - UI: `http://localhost:8080`
> - Health check: `http://localhost:8080/health`

### 4. Docker Deployment
You can also easily spin up the application using Docker.

```bash
# Build the Docker image
docker build -t github-card-generator ./app

# Run the container
docker run -d -p 8080:8080 --env-file .env github-card-generator
```

> **Note:** The app will be available at `http://localhost:8080`.

## ☁️ Deploy to Google Cloud Run

Want to make your application live on the web?

### 1. Authenticate
```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
```

### 2. Deploy the App
```bash
gcloud run deploy github-card-generator \
  --source ./app \
  --port 8080 \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 512Mi \
  --set-env-vars GEMINI_API_KEY=YOUR_KEY,GOOGLE_CLOUD_PROJECT=YOUR_PROJECT
```

### 3. Verify
Copy the printed Service URL (e.g. `https://github-card-generator-xyz-uc.a.run.app`) and open it in your browser!

```bash
curl https://YOUR_APP_URL/health
# → {"status":"ok"}
```

## 🏛️ Architecture & Project Structure

**System Architecture:**
```
browser
    │  GET / (Static HTML UI)
    │  POST /generate { username }
    ▼
app (FastAPI on Port 8080)
    │  ADK Runner
    ▼
github_card_agent (Gemini 2.5 Flash)
    │  McpToolset (stdio)
    ▼
mcp_server.py (FastMCP)
    ├── scrape_github       → GitHub REST API
    ├── analyze_profile     → Gemini 2.5 Flash
    ├── generate_card_html  → HTML string
    └── save_card           → static/cards/{username}.html
```

**Folder Layout:**
```
github-card-generator/
  app/
    mcp_server.py       MCP tools (scrape, analyze, generate, save)
    agent.py            ADK agent using Gemini 2.5 Flash
    main.py             FastAPI app + Runner
    deploy_memory.py    Vertex AI memory bank setup (optional)
    requirements.txt
    Dockerfile
    static/
      index.html        Single-page UI
      cards/            Generated HTML cards saved here
  .env.example
  README.md
```

## 📸 App Gallery

Here are some screenshots of the application in action:

### Generating a Card
![Generating a Card](docs/images/generating.png)

### Developer Card Preview
![Developer Card Preview](docs/images/card_preview.png)


## 📡 API Reference

| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/health` | Health check |
| `POST` | `/generate` | `{"username":"torvalds"}` → runs ADK agent |
| `GET`  | `/card/{username}` | Serves saved HTML card |

## 👨‍💻 Credits
Built following the [Campus prompt guide](https://github.com/HarshvardhanSingh-13/Campus) by HarshvardhanSingh-13.

## 💡 Feedback & Support
If you encounter any major bugs or have awesome ideas to improve the GitHub Dev Card Generator, please feel free to open an issue or reach out!
