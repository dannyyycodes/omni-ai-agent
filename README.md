# 🌐 OMNI - The Ultimate AI Agent

**One chat. Infinite capabilities. Always evolving.**

OMNI is an all-in-one autonomous AI assistant that can do almost anything through natural conversation.

## ✨ Features

### 💬 Chat Interface
- Natural language conversation
- Voice input (Whisper)
- File & image uploads
- Code syntax highlighting

### 📂 Project Organization
- Separate workspaces for different projects
- Per-project memory and context
- Inherited API connections

### 🧠 Lifetime Memory
- Remembers everything forever
- Semantic search across conversations
- Context-aware responses

### 🔄 Self-Upgrading
- Add features through chat
- Automatic code updates
- Zero-downtime deployments

### 🔌 Dynamic API Hub
- Connect any API with just a key
- Pre-built integrations for popular services
- Custom API support

### ⚡ Workflow Automation
- n8n-style automations via natural language
- Cron scheduling
- Event triggers
- Multi-step workflows

### 🌐 Web Agent
- Web scraping
- Data extraction
- Page monitoring
- Browser automation

### 🎨 Content Generation
- Video generation (Kie.ai, Runway)
- Image generation (DALL-E, Midjourney)
- Text content (Claude, GPT-4)

### 🛠️ App Building
- Generate full websites
- Build web applications
- Auto-deploy to hosting

## 🚀 Quick Deploy

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new)

### Environment Variables

Required:
```
OPENROUTER_API_KEY=your_key_here
```

Optional:
```
DATABASE_URL=postgresql://...
GITHUB_TOKEN=ghp_...
RAILWAY_TOKEN=...
KIEAI_API_KEY=...
BLOTATO_API_KEY=...
```

## 📖 Usage

### Create a Project
> "Create a project called Video Empire"

### Build a Workflow
> "Every day at 9am, generate an AI video about motivation and post it to TikTok"

### Connect an API
> "Connect my OpenAI account, key: sk-..."

### Generate Content
> "Create a video about cute puppies playing"

### Build an App
> "Build me a landing page for my AI course with email signup"

### Search Memory
> "What did we discuss about the video schedule last week?"

## 🏗️ Architecture

```
omni/
├── app.py              # Main Flask application
├── core/
│   ├── brain.py        # Central AI processing
│   ├── memory.py       # Persistent memory
│   ├── projects.py     # Project management
│   └── self_update.py  # Self-modification
├── api/
│   ├── hub.py          # API connections
│   └── model_router.py # AI model selection
├── workflows/
│   └── engine.py       # Workflow automation
├── web_agent/
│   └── browser.py      # Web scraping
└── storage/
    └── files.py        # File handling
```

## 🔐 Privacy

- Runs on YOUR server
- YOUR database stores memories
- YOUR API keys, encrypted
- Data never shared

## 📄 License

MIT License
