# Clonk - Project Summary

## What Was Built

**Clonk** is a 24-hour autonomous full-stack app builder inspired by the concept from @0xPaulius. It uses Kimi AI to turn idea notes into working applications through iterative coding loops.

### Features Implemented

- ✅ **Idea Parser** - Parses markdown idea files into structured project requirements
- ✅ **Development Plan Generator** - Creates a task list with dependencies using Kimi
- ✅ **Autonomous Coding Loop** - Runs iterations of code generation, testing, and committing
- ✅ **Kimi Integration** - Uses Kimi CLI for intelligent code generation
- ✅ **Git Auto-Commit** - Automatically commits progress after each iteration
- ✅ **Progress Tracking** - Tracks completed tasks and saves iteration history
- ✅ **File Change Detection** - Parses AI output and applies file changes
- ✅ **Smart Exit Detection** - Stops when all tasks are complete

### Project Structure

```
clonk-experiment/
├── clonk.py              # Main Clonk executable
├── README.md             # Documentation
├── requirements.txt      # Python dependencies (minimal!)
├── config.example.json   # Example configuration
├── .gitignore           # Git ignore file
└── examples/
    ├── taskflow-idea.md      # Full-stack task manager example
    └── simple-todo.md        # Simple todo app example
```

### How to Use

1. **Create an idea file** (see `examples/taskflow-idea.md` for format)

2. **Run Clonk:**
   ```bash
   ./clonk.py --idea my-idea.md --project-dir ./my-app --max-iterations 20
   ```

3. **Or use a quick description:**
   ```bash
   ./clonk.py --description "Build a React todo app" --project-dir ./todo-app
   ```

4. **Watch it build** - Clonk will:
   - Parse your idea
   - Generate a development plan
   - Run coding iterations
   - Commit progress to git
   - Stop when complete

### Example Output

```
🚀 Clonk initializing: TaskFlow
📁 Project directory: /path/to/project
📦 Initializing git repository...
📝 Generating development plan...
📋 Plan created with 15 tasks
   1. Project Setup (setup)
   2. Database Schema (database)
   3. Backend API Setup (backend)
   ...

🔄 Starting for 10 iterations

============================================================
🔄 Iteration 1
============================================================
📋 Current task: Project Setup
🤖 Running Kimi to implement: Project Setup
   ✏️  Wrote: package.json
   ✏️  Wrote: src/index.js
📦 Committed: Clonk iteration 1: Project Setup

============================================================
📊 CLONK SUMMARY
============================================================
Project: TaskFlow
Iterations: 2
Tasks completed: 2
Status: planning

Completed tasks:
  ✅ Project Setup
  ✅ Database Schema
```

## Research Findings

### Clonk by @0xPaulius
- The original "Clonk" tool mentioned in the tweet appears to be either:
  - A new project not yet publicly released
  - A different name (Paulius also built "Cluely")
  - Available through the @getkomand platform (couldn't access details)

### Related Projects Found
1. **Ralph / Ralph Loop** - The most popular autonomous coding loop pattern
   - GitHub: frankbria/ralph-claude-code
   - Works with Claude Code
   - Has intelligent exit detection
   
2. **Vercel's Ralph Loop Agent** - vercel-labs/ralph-loop-agent
   - Continuous Autonomy for AI SDK
   
3. **Clopus** - denislavgavrilov.com - A 24-hour Claude Code run with memory

### What Makes Clonk Different
- Uses **Kimi** instead of Claude/GPT
- **Full-stack focus** - Generates both frontend and backend
- **Idea-to-app pipeline** - Structured input format for consistent output
- **Git-native** - Built around git commits for safety and visibility

## How to Push to GitHub

Since GitHub authentication isn't available in this environment, here's how to push:

```bash
# 1. Create the repo on GitHub first
# Go to: https://github.com/gabubu-dev/clonk-experiment
# Or use: gh repo create gabubu-dev/clonk-experiment --public

# 2. Push from this directory
cd /home/Gabe/gabubu-repos/clonk-experiment
git push -u origin main

# If SSH key doesn't work, use HTTPS:
git remote remove origin
git remote add origin https://github.com/gabubu-dev/clonk-experiment.git
git push -u origin main
# (you'll be prompted for username/token)
```

## Testing the Tool

```bash
# Quick test with description
cd /home/Gabe/gabubu-repos/clonk-experiment
./clonk.py --description "Build an Express API with /hello endpoint" \
  --project-dir ./test-output --max-iterations 3

# Test with full idea file
./clonk.py --idea examples/taskflow-idea.md \
  --project-dir ./taskflow-app --max-iterations 10
```

## Known Limitations

1. **Kimi JSON Parsing** - The plan generation sometimes doesn't return valid JSON, so a fallback basic plan is used
2. **File Generation** - Kimi sometimes generates similar files regardless of task type - the prompts could be further refined
3. **No Live Testing** - Currently doesn't run tests or validate the generated code works
4. **No Preview** - Doesn't start a dev server to preview the app

## Future Improvements

- Add live testing after each iteration
- Implement dev server startup for preview
- Better JSON parsing with retry logic
- More sophisticated task decomposition
- Support for multiple AI models
- Docker integration for isolated builds
- Web UI for monitoring progress

## Credits

- Inspired by @0xPaulius and the concept of 24hr autonomous coding
- Built on the "Ralph" autonomous loop pattern
- Uses Kimi by Moonshot AI
