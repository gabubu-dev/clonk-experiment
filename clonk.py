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
    
    def run(self, prompt: str, context: Optional[str] = None) -> str:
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
                raise ClonkError(f"Kimi failed: {error_msg}")
            
            return result.stdout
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
        """Generate development plan using Kimi"""
        prompt = f"""You are Clonk, an autonomous coding planner. Create a development plan as VALID JSON.

APP IDEA:
Name: {self.idea['name']}
Overview: {self.idea['overview']}
Features: {json.dumps(self.idea['features'])}
Tech Stack: {json.dumps(self.idea['tech_stack'])}
Pages: {json.dumps(self.idea['pages'])}
Database: {json.dumps(self.idea['database'])}

OUTPUT FORMAT - Return ONLY this JSON structure, no other text:
{{
  "tasks": [
    {{
      "name": "Task name",
      "type": "setup|frontend|backend|database|integration|testing",
      "description": "Brief description",
      "files": ["file1.js", "file2.js"],
      "dependencies": []
    }}
  ]
}}

REQUIREMENTS:
1. First task must be "Project Setup" (type: setup)
2. Order tasks by dependencies (earlier tasks have no dependencies)
3. Include 8-15 tasks total covering all features
4. Use realistic file paths
5. Ensure valid JSON - no trailing commas, no comments

Generate the plan now:"""

        response = self.kimi.run(prompt)
        
        # Extract JSON from response
        plan = self._extract_json_from_response(response)
        
        if not plan or "tasks" not in plan:
            print("Warning: Could not parse plan JSON, using fallback plan")
            plan = self._create_basic_plan()
        
        return plan
    
    def _extract_json_from_response(self, response: str) -> Optional[Dict[str, Any]]:
        """Extract JSON object from text response"""
        # Try to find JSON between curly braces
        # Look for the outermost JSON object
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
        
        return None
    
    def _create_basic_plan(self) -> Dict[str, Any]:
        """Create a basic plan if AI fails"""
        tasks = []
        
        # Setup task
        tasks.append({
            "name": "Project Setup",
            "type": "setup",
            "description": "Initialize project structure and configuration",
            "files": ["package.json", "README.md"],
            "dependencies": []
        })
        
        # Database tasks
        if self.idea.get('database'):
            tasks.append({
                "name": "Database Schema",
                "type": "database",
                "description": "Create database schema and migrations",
                "files": ["schema.sql", "src/db/index.js"],
                "dependencies": ["Project Setup"]
            })
        
        # Backend tasks
        tasks.append({
            "name": "Backend API Setup",
            "type": "backend",
            "description": "Set up Express server and basic middleware",
            "files": ["src/server.js", "src/app.js"],
            "dependencies": ["Project Setup"]
        })
        
        # API endpoints
        if self.idea.get('api'):
            for endpoint in self.idea['api'][:5]:  # Limit to 5
                name = endpoint.get('method_path', 'endpoint').replace('/', '_')
                tasks.append({
                    "name": f"API: {name}",
                    "type": "backend",
                    "description": endpoint.get('description', 'API endpoint'),
                    "files": [f"src/routes/{name}.js"],
                    "dependencies": ["Backend API Setup"]
                })
        
        # Frontend tasks
        tasks.append({
            "name": "Frontend Setup",
            "type": "frontend",
            "description": "Set up React/Vue frontend structure",
            "files": ["src/client/index.html", "src/client/main.js"],
            "dependencies": ["Project Setup"]
        })
        
        # Page tasks
        if self.idea.get('pages'):
            for page in self.idea['pages'][:5]:  # Limit to 5
                route = page.get('route', 'page').strip('/').replace('/', '_') or 'home'
                tasks.append({
                    "name": f"Page: {route}",
                    "type": "frontend",
                    "description": page.get('description', 'Page component'),
                    "files": [f"src/client/pages/{route}.jsx"],
                    "dependencies": ["Frontend Setup"]
                })
        
        # Integration task
        tasks.append({
            "name": "Integration & Testing",
            "type": "integration",
            "description": "Connect frontend to backend and test",
            "files": ["src/client/api.js"],
            "dependencies": ["Backend API Setup", "Frontend Setup"]
        })
        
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
            response = self.kimi.run(prompt, context)
            
            # Parse and apply changes
            changes = self._parse_changes(response)
            if changes:
                self._apply_changes(changes)
                print(f"✏️  Applied {len(changes)} file changes")
            else:
                print("⚠️  No changes detected in response")
            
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
        """Create prompt for a specific task"""
        task_type = task['type']
        files_str = '\n'.join([f"  - {f}" for f in task['files']])
        
        base_prompt = f"""You are Clonk, an autonomous coding agent. Generate code for this task.

TASK: {task['name']}
TYPE: {task_type}
DESCRIPTION: {task['description']}

FILES TO CREATE:
{files_str}

CRITICAL INSTRUCTIONS:
1. Output ONLY file content in the exact format below
2. Replace "path/to/file" with the ACTUAL file path (e.g., "package.json", "src/server.js")
3. Do NOT include explanations, markdown code blocks, or any other text
4. Generate complete, working, production-ready code
5. Include all necessary imports and dependencies

OUTPUT FORMAT (exactly like this):
=== FILE: package.json ===
{{
  "name": "my-app",
  "version": "1.0.0"
}}
=== END FILE ===

=== FILE: src/index.js ===
console.log('Hello World');
=== END FILE ===

Begin generating files now:"""

        if task_type == 'setup':
            return base_prompt + """

SETUP TASK NOTES:
- Create package.json with appropriate dependencies
- Create a basic README.md
- Set up the folder structure
- Include start/build scripts"""

        elif task_type == 'frontend':
            return base_prompt + """

FRONTEND TASK NOTES:
- Use React with TypeScript if specified in tech stack
- Use Tailwind CSS for styling
- Include proper component structure
- Handle state management appropriately"""

        elif task_type == 'backend':
            return base_prompt + """

BACKEND TASK NOTES:
- Use Express.js with proper middleware
- Include error handling
- Set up routes and controllers
- Include CORS and body parsing"""

        elif task_type == 'database':
            return base_prompt + """

DATABASE TASK NOTES:
- Create SQL schema with proper types
- Include indexes for performance
- Set up connection pooling
- Include migration scripts if needed"""

        else:
            return base_prompt

    def _parse_changes(self, response: str) -> List[Dict[str, str]]:
        """Parse file changes from Kimi response"""
        changes = []
        invalid_paths = {'path/to/file', 'filename', 'file', 'path'}
        
        # Pattern for === FILE: path === content === END FILE ===
        pattern = r'===\s*FILE:\s*(.+?)\s*===(.+?)===\s*END\s*FILE\s*==='
        matches = re.findall(pattern, response, re.DOTALL)
        
        for filepath, content in matches:
            filepath = filepath.strip()
            # Skip placeholder paths
            if filepath.lower() in invalid_paths or '/' not in filepath and '.' not in filepath:
                continue
            changes.append({
                "path": filepath,
                "content": content.strip()
            })
        
        # Alternative pattern: ```filepath
        if not changes:
            pattern = r'```(\S+)\n(.+?)```'
            matches = re.findall(pattern, response, re.DOTALL)
            for filepath, content in matches:
                filepath = filepath.strip()
                if filepath.lower() in invalid_paths:
                    continue
                if filepath.endswith(('.js', '.jsx', '.ts', '.tsx', '.json', '.html', '.css', '.sql', '.md', '.py')):
                    changes.append({
                        "path": filepath,
                        "content": content.strip()
                    })
        
        return changes
    
    def _apply_changes(self, changes: List[Dict[str, str]]) -> None:
        """Apply file changes to the project"""
        import codecs
        
        for change in changes:
            filepath = self.project_dir / change["path"]
            
            # Create directory if needed
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            # Get content and unescape if needed
            content = change["content"]
            
            # Handle escaped newlines and quotes from kimi output
            # Check if content looks like an escaped string (contains \n but few actual newlines)
            escaped_newline_count = content.count('\\n')
            actual_newline_count = content.count('\n')
            
            if escaped_newline_count > actual_newline_count:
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
