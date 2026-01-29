# Clonk - 24hr Autonomous Full-Stack App Builder

Inspired by the concept from @0xPaulius, Clonk is an autonomous coding loop that turns idea notes into full-stack applications using Kimi AI.

## Features

- 🔄 **24hr Autonomous Coding Loops** - Continuous development cycles
- 📝 **Idea-to-App Pipeline** - Parse idea notes and generate full-stack apps
- 🤖 **Kimi-Powered** - Uses Kimi CLI for intelligent code generation
- 📊 **Progress Tracking** - Tracks what's done and what's next
- 🔀 **Auto-Commit** - Git integration for continuous progress saving
- 🎯 **Smart Exit Detection** - Knows when the project is complete
- 📁 **Full-Stack Ready** - Generates both frontend and backend code

## Installation

```bash
# Clone and enter directory
cd /path/to/clonk

# Install dependencies
pip install -r requirements.txt

# Make executable
chmod +x clonk.py

# Link to PATH (optional)
ln -s $(pwd)/clonk.py ~/.local/bin/clonk
```

## Requirements

- Python 3.8+
- Kimi CLI installed (`pip install kimi-cli` or use the existing one)
- Git repository initialized in your project folder

## Usage

### Basic Usage

```bash
# Start Clonk with an idea file
./clonk.py --idea my-idea.md --project-dir ./my-app

# Or with a simple description
./clonk.py --description "Build a todo app with React and Node.js" --project-dir ./todo-app

# Run with specific iterations
./clonk.py --idea my-idea.md --max-iterations 10

# Continuous mode (runs until completion or interrupted)
./clonk.py --idea my-idea.md --continuous
```

### Idea File Format

Create a markdown file describing your app:

```markdown
# App Name: TaskMaster

## Overview
A task management app with teams and real-time collaboration.

## Features
- User authentication (JWT)
- Create/edit/delete tasks
- Team workspaces
- Real-time updates via WebSockets
- Email notifications

## Tech Stack
- Frontend: React + TypeScript + Tailwind CSS
- Backend: Node.js + Express + PostgreSQL
- Auth: JWT tokens
- Real-time: Socket.io

## Pages/Routes
- /login - Authentication
- /dashboard - Task overview
- /teams - Team management
- /settings - User preferences

## Database Schema
- users: id, email, name, password_hash
- tasks: id, title, description, status, user_id, team_id
- teams: id, name, owner_id
```

### Environment Variables

```bash
export KIMI_API_KEY="your-api-key"  # If needed
export CLONK_GIT_EMAIL="clonk@example.com"
export CLONK_GIT_NAME="Clonk Bot"
```

## How It Works

1. **Parse** - Reads your idea file and extracts structured requirements
2. **Plan** - Creates a development plan with milestones
3. **Loop** - Runs autonomous coding cycles:
   - Analyze current state
   - Decide next action
   - Generate code with Kimi
   - Test/validate changes
   - Commit progress
   - Check for completion
4. **Complete** - Delivers a working full-stack application

## Directory Structure

```
my-app/
├── .clonk/                 # Clonk internal state
│   ├── plan.json          # Development plan
│   ├── progress.json      # Current progress
│   ├── iterations/        # Iteration history
│   └── context.md         # Current context for AI
├── src/                   # Generated source code
├── docs/                  # Documentation
└── README.md             # Project README
```

## Configuration

Create `~/.config/clonk/config.json`:

```json
{
  "default_model": "kimi",
  "max_iterations": 50,
  "auto_commit": true,
  "commit_message_template": "Clonk iteration {iteration}: {summary}",
  "context_window": 256000,
  "safety_checks": true,
  "allowed_operations": ["read", "write", "edit", "exec"]
}
```

## Safety & Limitations

- Always review generated code before deployment
- Clonk respects `.gitignore` and won't commit secrets
- Set reasonable iteration limits for your use case
- Monitor API usage and costs

## License

MIT
