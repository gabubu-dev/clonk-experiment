#!/usr/bin/env python3
"""
Clonk - 24hr Autonomous Full-Stack App Builder
Inspired by @0xPaulius concept

Turns idea notes into full-stack apps using Kimi AI in autonomous loops.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import hashlib

class ClonkError(Exception):
    """Custom Clonk error"""
    pass

class IdeaParser:
    """Parse idea markdown files into structured data"""
    
    def __init__(self, content: str):
        self.content = content
        
    def parse(self) -> Dict[str, Any]:
        """Parse markdown content into structured idea"""
        result = {
            "name": self._extract_name(),
            "overview": self._extract_overview(),
            "features": self._extract_features(),
            "tech_stack": self._extract_tech_stack(),
            "pages": self._extract_pages(),
            "database": self._extract_database(),
            "api": self._extract_api(),
            "raw": self.content
        }
        return result
    
    def _extract_name(self) -> str:
        match = re.search(r'#\s*App Name:\s*(.+)', self.content, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        # Try first h1
        match = re.search(r'^#\s*(.+)', self.content, re.MULTILINE)
        if match:
            return match.group(1).strip()
        return "Untitled Project"
    
    def _extract_overview(self) -> str:
        match = re.search(r'##\s*Overview\s*\n(.+?)(?=\n##|$)', self.content, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return ""
    
    def _extract_features(self) -> List[str]:
        features = []
        match = re.search(r'##\s*Features\s*\n(.+?)(?=\n##|$)', self.content, re.DOTALL | re.IGNORECASE)
        if match:
            content = match.group(1)
            # Extract bullet points
            for line in content.split('\n'):
                line = line.strip()
                if line.startswith('- ') or line.startswith('* '):
                    features.append(line[2:].strip())
                elif re.match(r'^\d+\.\s', line):
                    features.append(re.sub(r'^\d+\.\s*', '', line))
        return features
    
    def _extract_tech_stack(self) -> Dict[str, str]:
        stack = {}
        match = re.search(r'##\s*Tech Stack\s*\n(.+?)(?=\n##|$)', self.content, re.DOTALL | re.IGNORECASE)
        if match:
            content = match.group(1)
            for line in content.split('\n'):
                line = line.strip()
                if ':' in line and (line.startswith('- ') or line.startswith('* ')):
                    line = line[2:]
                if ':' in line:
                    key, value = line.split(':', 1)
                    stack[key.strip().lower()] = value.strip()
        return stack
    
    def _extract_pages(self) -> List[Dict[str, str]]:
        pages = []
        match = re.search(r'##\s*Pages/Routes\s*\n(.+?)(?=\n##|$)', self.content, re.DOTALL | re.IGNORECASE)
        if match:
            content = match.group(1)
            for line in content.split('\n'):
                line = line.strip()
                if line.startswith('- ') or line.startswith('* '):
                    line = line[2:]
                if '-' in line:
                    parts = line.split('-', 1)
                    pages.append({
                        "route": parts[0].strip(),
                        "description": parts[1].strip()
                    })
        return pages
    
    def _extract_database(self) -> List[Dict[str, Any]]:
        tables = []
        match = re.search(r'##\s*Database Schema\s*\n(.+?)(?=\n##|$)', self.content, re.DOTALL | re.IGNORECASE)
        if match:
            content = match.group(1)
            current_table = None
            for line in content.split('\n'):
                line = line.strip()
                if line.startswith('- ') and ':' in line:
                    # New table
                    if current_table:
                        tables.append(current_table)
                    table_name = line[2:].split(':')[0].strip()
                    current_table = {"name": table_name, "columns": []}
                elif current_table and (line.startswith('- ') or line.startswith('  - ')):
                    col_line = line.strip('- ')
                    current_table["columns"].append(col_line)
            if current_table:
                tables.append(current_table)
        return tables
    
    def _extract_api(self) -> List[Dict[str, str]]:
        endpoints = []
        match = re.search(r'##\s*API Endpoints\s*\n(.+?)(?=\n##|$)', self.content, re.DOTALL | re.IGNORECASE)
        if match:
            content = match.group(1)
            for line in content.split('\n'):
                line = line.strip()
                if line.startswith('- ') or line.startswith('* '):
                    line = line[2:]
                if ' ' in line:
                    parts = line.split(' ', 1)
                    endpoints.append({
                        "method_path": parts[0].strip(),
                        "description": parts[1].strip()
                    })
        return endpoints


class KimiRunner:
    """Run Kimi CLI for code generation"""
    
    def __init__(self, working_dir: Path):
        self.working_dir = working_dir
        self.kimi_path = self._find_kimi()
        
    def _find_kimi(self) -> str:
        """Find kimi executable"""
        # Check common locations
        paths = [
            "/home/Gabe/.local/bin/kimi",
            "kimi",
            os.path.expanduser("~/.local/bin/kimi"),
        ]
        for path in paths:
            result = subprocess.run(["which", path], capture_output=True, text=True)
            if result.returncode == 0 or Path(path).exists():
                return path if Path(path).exists() else path
        return "kimi"  # Default to PATH
    
    def run(self, prompt: str, context: Optional[str] = None, verbose: bool = False) -> str:
        """Run Kimi with a prompt and optional context"""
        full_prompt = prompt
        if context:
            full_prompt = f"{context}\n\n---\n\n{prompt}"
        
        # Use kimi in print mode with prompt flag
        cmd = [
            self.kimi_path,
            "--print",
            "--no-thinking",
            "--prompt", full_prompt
        ]
        
        if verbose:
            print(f"   [Kimi] Running with {len(full_prompt)} chars prompt")
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.working_dir,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode != 0:
                error_msg = result.stderr or "Unknown error"
                if verbose:
                    print(f"   [Kimi] Error: {error_msg}")
                raise ClonkError(f"Kimi failed: {error_msg}")
            
            output = result.stdout
            
            # Clean up kimi output - remove any TurnBegin/StepBegin debug output
            if "TurnBegin(" in output:
                # Find the actual content after the debug lines
                lines = output.split('\n')
                content_lines = []
                capture = False
                for line in lines:
                    if capture and not line.startswith('Step') and not line.startswith('Turn'):
                        content_lines.append(line)
                    elif 'Generate' in line or 'OUTPUT' in line or 'TASK' in line:
                        capture = True
                        content_lines.append(line)
                if content_lines:
                    output = '\n'.join(content_lines)
            
            return output
        except subprocess.TimeoutExpired:
            raise ClonkError("Kimi command timed out after 5 minutes")
        except FileNotFoundError:
            raise ClonkError(f"Kimi not found at {self.kimi_path}. Please install Kimi CLI.")


class GitManager:
    """Manage git operations for Clonk"""
    
    def __init__(self, working_dir: Path):
        self.working_dir = working_dir
        
    def is_git_repo(self) -> bool:
        """Check if directory is a git repo"""
        return (self.working_dir / ".git").exists()
    
    def init(self) -> None:
        """Initialize git repo"""
        self._run_git(["init"])
        
    def configure(self, name: str, email: str) -> None:
        """Configure git user"""
        self._run_git(["config", "user.name", name])
        self._run_git(["config", "user.email", email])
        
    def add_all(self) -> None:
        """Add all changes"""
        self._run_git(["add", "."])
        
    def commit(self, message: str) -> bool:
        """Commit changes, return True if committed"""
        # Check if there are changes
        result = self._run_git(["status", "--porcelain"], capture_output=True)
        if not result.stdout.strip():
            return False  # Nothing to commit
        
        self._run_git(["commit", "-m", message])
        return True
    
    def get_diff_stats(self) -> str:
        """Get diff stats for context"""
        result = self._run_git(["diff", "--stat"], capture_output=True)
        return result.stdout
    
    def get_last_commit_message(self) -> str:
        """Get last commit message"""
        result = self._run_git(["log", "-1", "--pretty=%B"], capture_output=True)
        return result.stdout.strip()
    
    def _run_git(self, args: List[str], capture_output: bool = True) -> subprocess.CompletedProcess:
        """Run git command"""
        cmd = ["git"] + args
        result = subprocess.run(
            cmd,
            cwd=self.working_dir,
            capture_output=capture_output,
            text=True
        )
        if result.returncode != 0 and not capture_output:
            raise ClonkError(f"Git command failed: {result.stderr}")
        return result


class ProgressTracker:
    """Track Clonk progress across iterations"""
    
    def __init__(self, clonk_dir: Path):
        self.clonk_dir = clonk_dir
        self.state_file = clonk_dir / "progress.json"
        self.iterations_dir = clonk_dir / "iterations"
        self.iterations_dir.mkdir(parents=True, exist_ok=True)
        
    def load(self) -> Dict[str, Any]:
        """Load progress state"""
        if self.state_file.exists():
            with open(self.state_file) as f:
                return json.load(f)
        return {
            "iteration": 0,
            "completed_tasks": [],
            "current_task": None,
            "plan": None,
            "status": "initialized"
        }
    
    def save(self, state: Dict[str, Any]) -> None:
        """Save progress state"""
        with open(self.state_file, 'w') as f:
            json.dump(state, f, indent=2)
    
    def log_iteration(self, iteration: int, data: Dict[str, Any]) -> None:
        """Log iteration details"""
        iter_file = self.iterations_dir / f"iter_{iteration:04d}.json"
        data["timestamp"] = datetime.now().isoformat()
        with open(iter_file, 'w') as f:
            json.dump(data, f, indent=2)


class Clonk:
    """Main Clonk autonomous coding system"""
    
    def __init__(self, project_dir: Path, idea: Dict[str, Any], config: Dict[str, Any]):
        self.project_dir = project_dir
        self.idea = idea
        self.config = config
        self.clonk_dir = project_dir / ".clonk"
        self.clonk_dir.mkdir(exist_ok=True)
        
        self.kimi = KimiRunner(project_dir)
        self.git = GitManager(project_dir)
        self.progress = ProgressTracker(self.clonk_dir)
        
    def initialize(self) -> None:
        """Initialize the project"""
        print(f"🚀 Clonk initializing: {self.idea['name']}")
        print(f"📁 Project directory: {self.project_dir}")
        
        # Initialize git if needed
        if not self.git.is_git_repo():
            print("📦 Initializing git repository...")
            self.git.init()
            self.git.configure(
                self.config.get("git_name", "Clonk Bot"),
                self.config.get("git_email", "clonk@localhost")
            )
        
        # Save idea
        idea_file = self.clonk_dir / "idea.json"
        with open(idea_file, 'w') as f:
            json.dump(self.idea, f, indent=2)
        
        # Generate initial plan
        print("📝 Generating development plan...")
        self.plan = self._generate_plan()
        
        plan_file = self.clonk_dir / "plan.json"
        with open(plan_file, 'w') as f:
            json.dump(self.plan, f, indent=2)
        
        # Initialize progress
        state = self.progress.load()
        state["plan"] = self.plan
        state["status"] = "planning"
        self.progress.save(state)
        
        print(f"📋 Plan created with {len(self.plan['tasks'])} tasks")
        for i, task in enumerate(self.plan['tasks'], 1):
            print(f"   {i}. {task['name']} ({task['type']})")
    
    def _generate_plan(self) -> Dict[str, Any]:
        """Generate development plan using Kimi - FIXED VERSION"""
        # Build features list
        features_text = "\n".join([f"- {f}" for f in self.idea.get('features', [])]) or "- Basic functionality"
        
        # Build tech stack text
        stack = self.idea.get('tech_stack', {})
        stack_text = "\n".join([f"- {k}: {v}" for k, v in stack.items()]) or "- Frontend: React"
        
        # Build pages text
        pages = self.idea.get('pages', [])
        pages_text = "\n".join([f"- {p.get('route', '/')} - {p.get('description', 'Page')}" for p in pages]) or "- / - Main page"
        
        prompt = f"""You are an expert software architect. Create a detailed development plan as a JSON object.

APP SPECIFICATION:
Name: {self.idea['name']}
Overview: {self.idea['overview']}

FEATURES:
{features_text}

TECH STACK:
{stack_text}

PAGES:
{pages_text}

YOUR TASK:
Create a realistic development plan with 6-12 tasks. Each task must have:
- name: A specific, descriptive task name (e.g., "Initialize React Project", "Create TodoList Component")
- type: One of: setup, frontend, backend, database, integration, testing
- description: Detailed explanation of what to implement
- files: Array of realistic file paths that will be created
- dependencies: Array of task names that must be completed first (can be empty)

IMPORTANT RULES:
1. First task MUST be "Initialize React Project" with type "setup"
2. Use realistic file paths like "src/components/TodoList.jsx", "src/App.jsx"
3. Tasks should build on each other logically
4. Include all features mentioned above
5. Return ONLY valid JSON, no markdown, no explanations outside the JSON

Generate the development plan JSON now:"""

        print("   [Plan] Calling Kimi...")
        try:
            response = self.kimi.run(prompt, verbose=True)
            
            if not response or len(response) < 50:
                print("   [Plan] Warning: Empty or very short response, using fallback")
                return self._create_basic_plan()
            
            # Extract JSON from response
            plan = self._extract_json_from_response(response)
            
            if not plan or "tasks" not in plan:
                print("   [Plan] Warning: Could not parse plan JSON, using fallback")
                plan = self._create_basic_plan()
            elif len(plan.get("tasks", [])) == 0:
                print("   [Plan] Warning: Empty task list, using fallback")
                plan = self._create_basic_plan()
            else:
                # Validate tasks
                valid_tasks = []
                for task in plan["tasks"]:
                    if isinstance(task, dict) and "name" in task and task["name"] not in ["Task name", "task name"]:
                        valid_tasks.append(task)
                
                if len(valid_tasks) == 0:
                    print("   [Plan] Warning: All tasks appear to be placeholders, using fallback")
                    plan = self._create_basic_plan()
                else:
                    plan["tasks"] = valid_tasks
                    print(f"   [Plan] Successfully generated {len(valid_tasks)} tasks")
            
            return plan
            
        except Exception as e:
            print(f"   [Plan] Error generating plan: {e}")
            return self._create_basic_plan()
    
    def _extract_json_from_response(self, response: str) -> Optional[Dict[str, Any]]:
        """Extract JSON object from text response - IMPROVED"""
        if not response:
            return None
        
        # Remove common prefixes that might appear before JSON
        response = response.strip()
        
        # Look for JSON between curly braces
        # Try to find the outermost JSON object
        depth = 0
        start = -1
        for i, char in enumerate(response):
            if char == '{':
                if depth == 0:
                    start = i
                depth += 1
            elif char == '}':
                depth -= 1
                if depth == 0 and start != -1:
                    try:
                        json_str = response[start:i+1]
                        return json.loads(json_str)
                    except json.JSONDecodeError:
                        continue
        
        # Try parsing the whole response
        try:
            return json.loads(response.strip())
        except json.JSONDecodeError:
            pass
        
        # Try to find JSON in markdown code blocks
        json_pattern = r'```(?:json)?\s*\n?(\{[\s\S]*?\})\n?```'
        matches = re.findall(json_pattern, response, re.DOTALL)
        for match in matches:
            try:
                return json.loads(match.strip())
            except json.JSONDecodeError:
                continue
        
        return None
    
    def _create_basic_plan(self) -> Dict[str, Any]:
        """Create a basic plan if AI fails - IMPROVED for React apps"""
        is_react = 'react' in str(self.idea.get('tech_stack', {})).lower()
        
        tasks = [
            {
                "name": "Initialize React Project",
                "type": "setup",
                "description": "Create package.json with React, Vite, and Tailwind CSS dependencies",
                "files": ["package.json", "vite.config.js", "tailwind.config.js", "index.html"],
                "dependencies": []
            },
            {
                "name": "Setup Tailwind Configuration",
                "type": "setup", 
                "description": "Configure Tailwind CSS with proper content paths and create CSS entry file",
                "files": ["src/index.css", "postcss.config.js"],
                "dependencies": ["Initialize React Project"]
            },
            {
                "name": "Create Main App Structure",
                "type": "frontend",
                "description": "Create main App.jsx with overall layout and state management",
                "files": ["src/App.jsx"],
                "dependencies": ["Setup Tailwind Configuration"]
            },
            {
                "name": "Build TodoList Component",
                "type": "frontend",
                "description": "Create TodoList component to display all todos with filtering",
                "files": ["src/components/TodoList.jsx"],
                "dependencies": ["Create Main App Structure"]
            },
            {
                "name": "Build TodoItem Component",
                "type": "frontend",
                "description": "Create TodoItem component for individual todo display with complete/delete",
                "files": ["src/components/TodoItem.jsx"],
                "dependencies": ["Build TodoList Component"]
            },
            {
                "name": "Build TodoForm Component",
                "type": "frontend",
                "description": "Create TodoForm component for adding new todos",
                "files": ["src/components/TodoForm.jsx"],
                "dependencies": ["Build TodoList Component"]
            },
                {
                "name": "Implement localStorage Persistence",
                "type": "frontend",
                "description": "Add localStorage hooks for saving and loading todos",
                "files": ["src/hooks/useLocalStorage.js"],
                "dependencies": ["Build TodoForm Component"]
            },
            {
                "name": "Create Filter Component",
                "type": "frontend",
                "description": "Build filter buttons for All/Active/Completed views",
                "files": ["src/components/FilterButtons.jsx"],
                "dependencies": ["Build TodoItem Component"]
            },
            {
                "name": "Main Entry Point",
                "type": "frontend",
                "description": "Create main.jsx entry point and wire up App component",
                "files": ["src/main.jsx"],
                "dependencies": ["Implement localStorage Persistence", "Create Filter Component"]
            }
        ]
        
        return {"tasks": tasks}
    
    def run_iteration(self) -> bool:
        """Run one iteration of the coding loop. Returns True if should continue."""
        state = self.progress.load()
        iteration = state["iteration"] + 1
        
        print(f"\n{'='*60}")
        print(f"🔄 Iteration {iteration}")
        print(f"{'='*60}")
        
        # Find next task
        task = self._get_next_task(state)
        if not task:
            print("✅ All tasks completed!")
            state["status"] = "completed"
            self.progress.save(state)
            return False
        
        print(f"📋 Current task: {task['name']}")
        state["current_task"] = task['name']
        
        # Generate context
        context = self._build_context(state, task)
        
        # Run Kimi to generate code
        print(f"🤖 Running Kimi to implement: {task['name']}")
        try:
            prompt = self._create_task_prompt(task)
            response = self.kimi.run(prompt, context, verbose=True)
            
            if not response or len(response) < 50:
                print("⚠️  Warning: Empty or very short response from Kimi")
                state["last_error"] = "Empty response from Kimi"
                self.progress.save(state)
                return False
            
            # Parse and apply changes
            changes = self._parse_changes(response)
            if changes:
                self._apply_changes(changes)
                print(f"✏️  Applied {len(changes)} file changes")
            else:
                print("⚠️  No changes detected in response, trying generic implementation...")
                changes = self._generate_fallback_changes(task)
                if changes:
                    self._apply_changes(changes)
                    print(f"✏️  Applied {len(changes)} fallback file changes")
            
            # Commit changes
            if self.config.get("auto_commit", True):
                commit_msg = f"Clonk iteration {iteration}: {task['name']}"
                self.git.add_all()
                if self.git.commit(commit_msg):
                    print(f"📦 Committed: {commit_msg}")
            
            # Update state
            state["iteration"] = iteration
            state["completed_tasks"].append(task['name'])
            state["current_task"] = None
            self.progress.save(state)
            
            # Log iteration
            self.progress.log_iteration(iteration, {
                "task": task,
                "changes": len(changes),
                "commit": commit_msg if self.config.get("auto_commit") else None
            })
            
        except Exception as e:
            print(f"❌ Error in iteration: {e}")
            state["last_error"] = str(e)
            self.progress.save(state)
            return False
        
        # Check completion
        if self._is_complete(state):
            print("✅ Project appears complete!")
            state["status"] = "completed"
            self.progress.save(state)
            return False
        
        return True
    
    def _generate_fallback_changes(self, task: Dict[str, Any]) -> List[Dict[str, str]]:
        """Generate fallback implementation when Kimi returns empty/invalid response"""
        changes = []
        task_name = task.get('name', '').lower()
        task_type = task.get('type', '')
        
        for file_path in task.get('files', []):
            ext = Path(file_path).suffix
            content = ""
            
            if ext == '.json':
                content = self._generate_package_json()
            elif ext == '.js' or ext == '.jsx':
                if 'todo' in task_name and 'form' in task_name:
                    content = self._generate_todo_form()
                elif 'todo' in task_name and 'item' in task_name:
                    content = self._generate_todo_item()
                elif 'todo' in task_name and 'list' in task_name:
                    content = self._generate_todo_list()
                elif 'app' in task_name.lower():
                    content = self._generate_app_component()
                elif 'main' in file_path:
                    content = self._generate_main_jsx()
                elif 'hook' in task_name or 'localstorage' in task_name:
                    content = self._generate_localstorage_hook()
                elif 'filter' in task_name:
                    content = self._generate_filter_component()
                elif task_type == 'setup':
                    content = self._generate_vite_config()
                else:
                    content = self._generate_placeholder_js(file_path)
            elif ext == '.css':
                content = self._generate_css_file()
            elif ext == '.html':
                content = self._generate_html_file()
            elif ext == '.config.js' or file_path.endswith('config.js'):
                if 'tailwind' in file_path:
                    content = self._generate_tailwind_config()
                elif 'vite' in file_path:
                    content = self._generate_vite_config()
                elif 'postcss' in file_path:
                    content = self._generate_postcss_config()
            
            if content:
                changes.append({"path": file_path, "content": content})
        
        return changes
    
    def _generate_package_json(self) -> str:
        return '''{\n  "name": "todo-app",\n  "private": true,\n  "version": "1.0.0",\n  "type": "module",\n  "scripts": {\n    "dev": "vite",\n    "build": "vite build",\n    "preview": "vite preview"\n  },\n  "dependencies": {\n    "react": "^18.2.0",\n    "react-dom": "^18.2.0"\n  },\n  "devDependencies": {\n    "@types/react": "^18.2.43",\n    "@types/react-dom": "^18.2.17",\n    "@vitejs/plugin-react": "^4.2.1",\n    "autoprefixer": "^10.4.16",\n    "postcss": "^8.4.32",\n    "tailwindcss": "^3.4.0",\n    "vite": "^5.0.8"\n  }\n}'''
    
    def _generate_app_component(self) -> str:
        return '''import { useState, useEffect } from 'react'\nimport TodoForm from './components/TodoForm'\nimport TodoList from './components/TodoList'\nimport FilterButtons from './components/FilterButtons'\nimport { useLocalStorage } from './hooks/useLocalStorage'\n\nfunction App() {\n  const [todos, setTodos] = useLocalStorage('todos', [])\n  const [filter, setFilter] = useState('all')\n\n  const addTodo = (text) => {\n    const newTodo = {\n      id: Date.now(),\n      text,\n      completed: false,\n      createdAt: new Date().toISOString()\n    }\n    setTodos([...todos, newTodo])\n  }\n\n  const toggleTodo = (id) => {\n    setTodos(todos.map(todo =>\n      todo.id === id ? { ...todo, completed: !todo.completed } : todo\n    ))\n  }\n\n  const deleteTodo = (id) => {\n    setTodos(todos.filter(todo => todo.id !== id))\n  }\n\n  const filteredTodos = todos.filter(todo => {\n    if (filter === 'active') return !todo.completed\n    if (filter === 'completed') return todo.completed\n    return true\n  })\n\n  const activeCount = todos.filter(t => !t.completed).length\n  const completedCount = todos.filter(t => t.completed).length\n\n  return (\n    <div className="min-h-screen bg-gray-100 py-8">\n      <div className="max-w-2xl mx-auto px-4">\n        <h1 className="text-4xl font-bold text-center text-gray-800 mb-8">\n          Todo App\n        </h1>\n        <div className="bg-white rounded-lg shadow-md p-6">\n          <TodoForm onAdd={addTodo} />\n          <FilterButtons\n            currentFilter={filter}\n            onFilterChange={setFilter}\n            activeCount={activeCount}\n            completedCount={completedCount}\n          />\n          <TodoList\n            todos={filteredTodos}\n            onToggle={toggleTodo}\n            onDelete={deleteTodo}\n          />\n          {todos.length > 0 && (\n            <div className="mt-4 text-sm text-gray-600 text-center">\n              {activeCount} active, {completedCount} completed\n            </div>\n          )}\n        </div>\n      </div>\n    </div>\n  )\n}\n\nexport default App'''
    
    def _generate_todo_form(self) -> str:
        return '''import { useState } from 'react'\n\nfunction TodoForm({ onAdd }) {\n  const [text, setText] = useState('')\n\n  const handleSubmit = (e) => {\n    e.preventDefault()\n    if (text.trim()) {\n      onAdd(text.trim())\n      setText('')\n    }\n  }\n\n  return (\n    <form onSubmit={handleSubmit} className="mb-6">\n      <div className="flex gap-2">\n        <input\n          type="text"\n          value={text}\n          onChange={(e) => setText(e.target.value)}\n          placeholder="Add a new todo..."\n          className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"\n        />\n        <button\n          type="submit"\n          className="px-6 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors"\n        >\n          Add\n        </button>\n      </div>\n    </form>\n  )\n}\n\nexport default TodoForm'''
    
    def _generate_todo_list(self) -> str:
        return '''import TodoItem from './TodoItem'\n\nfunction TodoList({ todos, onToggle, onDelete }) {\n  if (todos.length === 0) {\n    return (\n      <div className="text-center py-8 text-gray-500">\n        No todos yet. Add one above!\n      </div>\n    )\n  }\n\n  return (\n    <ul className="space-y-2">\n      {todos.map(todo => (\n        <TodoItem\n          key={todo.id}\n          todo={todo}\n          onToggle={() => onToggle(todo.id)}\n          onDelete={() => onDelete(todo.id)}\n        />\n      ))}\n    </ul>\n  )\n}\n\nexport default TodoList'''
    
    def _generate_todo_item(self) -> str:
        return '''function TodoItem({ todo, onToggle, onDelete }) {\n  return (\n    <li className="flex items-center gap-3 p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors">\n      <input\n        type="checkbox"\n        checked={todo.completed}\n        onChange={onToggle}\n        className="w-5 h-5 text-blue-500 rounded focus:ring-blue-500"\n      />\n      <span\n        className={`flex-1 ${\n          todo.completed ? 'line-through text-gray-500' : 'text-gray-800'\n        }`}\n      >\n        {todo.text}\n      </span>\n      <button\n        onClick={onDelete}\n        className="px-3 py-1 text-red-500 hover:bg-red-100 rounded transition-colors"\n      >\n        Delete\n      </button>\n    </li>\n  )\n}\n\nexport default TodoItem'''
    
    def _generate_filter_component(self) -> str:
        return '''function FilterButtons({ currentFilter, onFilterChange, activeCount, completedCount }) {\n  const filters = [\n    { key: 'all', label: 'All' },\n    { key: 'active', label: `Active (${activeCount})` },\n    { key: 'completed', label: `Completed (${completedCount})` }\n  ]\n\n  return (\n    <div className="flex gap-2 mb-4 justify-center">\n      {filters.map(({ key, label }) => (\n        <button\n          key={key}\n          onClick={() => onFilterChange(key)}\n          className={`px-4 py-2 rounded-lg transition-colors ${\n            currentFilter === key\n              ? 'bg-blue-500 text-white'\n              : 'bg-gray-200 text-gray-700 hover:bg-gray-300'\n          }`}\n        >\n          {label}\n        </button>\n      ))}\n    </div>\n  )\n}\n\nexport default FilterButtons'''
    
    def _generate_localstorage_hook(self) -> str:
        return '''import { useState, useEffect } from 'react'\n\nexport function useLocalStorage(key, initialValue) {\n  const [storedValue, setStoredValue] = useState(() => {\n    try {\n      const item = window.localStorage.getItem(key)\n      return item ? JSON.parse(item) : initialValue\n    } catch (error) {\n      console.error(`Error reading localStorage key "${key}":`, error)\n      return initialValue\n    }\n  })\n\n  const setValue = (value) => {\n    try {\n      const valueToStore = value instanceof Function ? value(storedValue) : value\n      setStoredValue(valueToStore)\n      window.localStorage.setItem(key, JSON.stringify(valueToStore))\n    } catch (error) {\n      console.error(`Error setting localStorage key "${key}":`, error)\n    }\n  }\n\n  return [storedValue, setValue]\n}'''
    
    def _generate_main_jsx(self) -> str:
        return '''import React from 'react'\nimport ReactDOM from 'react-dom/client'\nimport App from './App'\nimport './index.css'\n\nReactDOM.createRoot(document.getElementById('root')).render(\n  <React.StrictMode>\n    <App />\n  </React.StrictMode>\n)'''
    
    def _generate_css_file(self) -> str:
        return '''@tailwind base;\n@tailwind components;\n@tailwind utilities;'''
    
    def _generate_html_file(self) -> str:
        return '''<!doctype html>\n<html lang="en">\n  <head>\n    <meta charset="UTF-8" />\n    <link rel="icon" type="image/svg+xml" href="/vite.svg" />\n    <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n    <title>Todo App</title>\n  </head>\n  <body>\n    <div id="root"></div>\n    <script type="module" src="/src/main.jsx"></script>\n  </body>\n</html>'''
    
    def _generate_tailwind_config(self) -> str:
        return '''/** @type {import('tailwindcss').Config} */\nexport default {\n  content: [\n    "./index.html",\n    "./src/**/*.{js,ts,jsx,tsx}",\n  ],\n  theme: {\n    extend: {},\n  },\n  plugins: [],\n}'''
    
    def _generate_postcss_config(self) -> str:
        return '''export default {\n  plugins: {\n    tailwindcss: {},\n    autoprefixer: {},\n  },\n}'''
    
    def _generate_vite_config(self) -> str:
        return '''import { defineConfig } from 'vite'\nimport react from '@vitejs/plugin-react'\n\nexport default defineConfig({\n  plugins: [react()],\n})'''
    
    def _generate_placeholder_js(self, filepath: str) -> str:
        filename = Path(filepath).stem
        return f'''// {filename} component\n// TODO: Implement this component\n\nexport default function {filename}() {{\n  return <div>{filename}</div>\n}}'''
    
    def _get_next_task(self, state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Get the next uncompleted task"""
        completed = set(state.get("completed_tasks", []))
        plan = state.get("plan", self.plan)
        
        for task in plan.get("tasks", []):
            if task["name"] not in completed:
                # Check dependencies
                deps = task.get("dependencies", [])
                if all(dep in completed for dep in deps):
                    return task
        
        return None
    
    def _build_context(self, state: Dict[str, Any], task: Dict[str, Any]) -> str:
        """Build context for Kimi"""
        context_parts = [
            f"Project: {self.idea['name']}",
            f"Overview: {self.idea['overview']}",
            f"Tech Stack: {json.dumps(self.idea['tech_stack'], indent=2)}",
            f"\nCurrent Task: {task['name']}",
            f"Task Type: {task['type']}",
            f"Description: {task['description']}",
            f"Files to create/modify: {', '.join(task.get('files', []))}",
            f"\nCompleted tasks: {', '.join(state.get('completed_tasks', [])[:5])}",
        ]
        
        # Add current project structure
        try:
            structure = self._get_project_structure()
            context_parts.append(f"\nCurrent project structure:\n{structure}")
        except:
            pass
        
        return "\n".join(context_parts)
    
    def _get_project_structure(self, max_depth: int = 3) -> str:
        """Get current project structure"""
        lines = []
        for root, dirs, files in os.walk(self.project_dir):
            # Skip .git and node_modules
            dirs[:] = [d for d in dirs if d not in ['.git', 'node_modules', '.clonk', '__pycache__']]
            
            level = root.replace(str(self.project_dir), '').count(os.sep)
            if level > max_depth:
                continue
            
            indent = ' ' * 2 * level
            lines.append(f"{indent}{os.path.basename(root)}/")
            
            subindent = ' ' * 2 * (level + 1)
            for file in files[:10]:  # Limit files shown
                lines.append(f"{subindent}{file}")
            if len(files) > 10:
                lines.append(f"{subindent}... and {len(files) - 10} more files")
        
        return '\n'.join(lines)
    
    def _create_task_prompt(self, task: Dict[str, Any]) -> str:
        """Create prompt for a specific task - FIXED"""
        task_type = task['type']
        files_str = '\n'.join([f"  - {f}" for f in task.get('files', [])])
        
        return f"""You are an expert React developer. Generate production-ready code for the following task.

TASK: {task['name']}
TYPE: {task_type}
DESCRIPTION: {task['description']}

FILES TO CREATE:
{files_str}

REQUIREMENTS:
1. Use React hooks (useState, useEffect) for state management
2. Use Tailwind CSS classes for styling
3. Include proper prop types and default props where needed
4. Handle edge cases (empty states, errors, etc.)
5. Make components reusable and well-structured
6. Export components as default exports

OUTPUT FORMAT:
You MUST output file content in this exact format:
=== FILE: path/to/file.jsx ===
import React from 'react'
// ... actual code here
=== END FILE ===

For multiple files, repeat the format for each file.
DO NOT include explanations, markdown code blocks, or any other text outside the file blocks.
Generate complete, working, production-ready code now:"""

    def _parse_changes(self, response: str) -> List[Dict[str, str]]:
        """Parse file changes from Kimi response - IMPROVED"""
        changes = []
        invalid_paths = {'path/to/file', 'filename', 'file', 'path', 'package.json', 'src/index.js'}
        
        # Pattern for === FILE: path === content === END FILE ===
        pattern = r'===\s*FILE:\s*(.+?)\s*===(.+?)===\s*END\s*FILE\s*==='
        matches = re.findall(pattern, response, re.DOTALL)
        
        for filepath, content in matches:
            filepath = filepath.strip()
            content = content.strip()
            
            # Skip placeholder paths
            if filepath.lower() in {p.lower() for p in invalid_paths}:
                continue
            
            # Skip if content looks like a template/example
            if 'console.log' in content and 'Hello World' in content:
                continue
            if content.count('{') < 2 and content.count('(') < 2:
                # Likely a placeholder
                continue
            
            changes.append({
                "path": filepath,
                "content": content
            })
        
        # Alternative pattern: ```filepath
        if not changes:
            pattern = r'```(\S+)\n(.+?)```'
            matches = re.findall(pattern, response, re.DOTALL)
            for filepath, content in matches:
                filepath = filepath.strip()
                if filepath.lower() in {p.lower() for p in invalid_paths}:
                    continue
                if filepath.endswith(('.js', '.jsx', '.ts', '.tsx', '.json', '.html', '.css', '.sql', '.md', '.py')):
                    changes.append({
                        "path": filepath,
                        "content": content.strip()
                    })
        
        return changes
    
    def _apply_changes(self, changes: List[Dict[str, str]]) -> None:
        """Apply file changes to the project - IMPROVED"""
        import codecs
        
        for change in changes:
            filepath = self.project_dir / change["path"]
            
            # Create directory if needed
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            # Get content
            content = change["content"]
            
            # Only decode if it looks escaped (has \n in it but few actual newlines)
            escaped_newline_count = content.count('\\n')
            actual_newline_count = content.count('\n')
            
            if escaped_newline_count > actual_newline_count * 2:
                # Content appears to be escaped, decode it
                try:
                    content = codecs.decode(content, 'unicode_escape')
                except:
                    # Fallback: manual replacement
                    content = content.replace('\\n', '\n').replace('\\t', '\t').replace("\\'", "'").replace('\\"', '"')
            
            # Write file
            with open(filepath, 'w') as f:
                f.write(content)
            
            print(f"   ✏️  Wrote: {change['path']}")
    
    def _is_complete(self, state: Dict[str, Any]) -> bool:
        """Check if all tasks are complete"""
        plan = state.get("plan", self.plan)
        completed = set(state.get("completed_tasks", []))
        
        all_tasks = {t["name"] for t in plan.get("tasks", [])}
        return all_tasks.issubset(completed)
    
    def run(self, max_iterations: int = 50, continuous: bool = False) -> None:
        """Run the Clonk autonomous loop"""
        self.initialize()
        
        if continuous:
            print(f"\n🔄 Starting continuous mode (max {max_iterations} iterations)")
        else:
            print(f"\n🔄 Starting for {max_iterations} iterations")
        
        try:
            for i in range(max_iterations):
                should_continue = self.run_iteration()
                if not should_continue:
                    break
                
                # Small delay between iterations
                time.sleep(1)
                
        except KeyboardInterrupt:
            print("\n\n🛑 Stopped by user")
        
        # Final summary
        self._print_summary()
    
    def _print_summary(self) -> None:
        """Print final summary"""
        state = self.progress.load()
        
        print(f"\n{'='*60}")
        print("📊 CLONK SUMMARY")
        print(f"{'='*60}")
        print(f"Project: {self.idea['name']}")
        print(f"Iterations: {state['iteration']}")
        print(f"Tasks completed: {len(state.get('completed_tasks', []))}")
        print(f"Status: {state.get('status', 'unknown')}")
        print(f"\nCompleted tasks:")
        for task in state.get('completed_tasks', []):
            print(f"  ✅ {task}")
        print(f"\n📁 Project location: {self.project_dir}")
        print(f"📈 Progress log: {self.clonk_dir}")


def main():
    parser = argparse.ArgumentParser(
        description="Clonk - 24hr Autonomous Full-Stack App Builder"
    )
    parser.add_argument("--idea", "-i", help="Path to idea markdown file")
    parser.add_argument("--description", "-d", help="Short description of the app")
    parser.add_argument("--project-dir", "-p", required=True, help="Project directory")
    parser.add_argument("--max-iterations", "-m", type=int, default=50, help="Maximum iterations")
    parser.add_argument("--continuous", "-c", action="store_true", help="Run continuously until complete")
    parser.add_argument("--config", help="Path to config file")
    
    args = parser.parse_args()
    
    # Validate inputs
    if not args.idea and not args.description:
        print("Error: Either --idea or --description is required")
        sys.exit(1)
    
    # Load idea
    if args.idea:
        with open(args.idea) as f:
            content = f.read()
        parser = IdeaParser(content)
        idea = parser.parse()
    else:
        idea = {
            "name": "Quick App",
            "overview": args.description,
            "features": [],
            "tech_stack": {"frontend": "React", "backend": "Node.js"},
            "pages": [],
            "database": [],
            "api": []
        }
    
    # Load config
    config = {}
    if args.config:
        with open(args.config) as f:
            config = json.load(f)
    
    # Load from default config location
    default_config = Path.home() / ".config" / "clonk" / "config.json"
    if default_config.exists():
        with open(default_config) as f:
            config.update(json.load(f))
    
    # Set defaults
    config.setdefault("auto_commit", True)
    config.setdefault("git_name", "Clonk Bot")
    config.setdefault("git_email", "clonk@localhost")
    
    # Create project directory
    project_dir = Path(args.project_dir).resolve()
    project_dir.mkdir(parents=True, exist_ok=True)
    
    # Run Clonk
    clonk = Clonk(project_dir, idea, config)
    clonk.run(max_iterations=args.max_iterations, continuous=args.continuous)


if __name__ == "__main__":
    main()
