# App Name: TaskFlow

## Overview
A clean, minimalist task management application with drag-and-drop organization and team collaboration features.

## Features
- User authentication with JWT tokens
- Create, edit, delete tasks with priorities
- Drag-and-drop task organization in columns (To Do, In Progress, Done)
- Team workspaces with shared boards
- Due dates and reminders
- Dark/light mode toggle

## Tech Stack
- Frontend: React + TypeScript + Tailwind CSS + Vite
- Backend: Node.js + Express + PostgreSQL
- Auth: JWT with bcrypt
- State Management: React Context API
- Drag & Drop: @dnd-kit

## Pages/Routes
- / - Landing page with app info
- /login - User authentication
- /register - User registration
- /dashboard - Personal task board
- /teams - Team management
- /team/:id - Shared team board
- /settings - User preferences

## Database Schema
- users: id, email, name, password_hash, created_at
- tasks: id, title, description, status, priority, due_date, user_id, team_id, position, created_at
- teams: id, name, description, owner_id, created_at
- team_members: id, team_id, user_id, role

## API Endpoints
- POST /api/auth/register - Register new user
- POST /api/auth/login - Authenticate user
- GET /api/tasks - Get user's tasks
- POST /api/tasks - Create new task
- PUT /api/tasks/:id - Update task
- DELETE /api/tasks/:id - Delete task
- GET /api/teams - Get user's teams
- POST /api/teams - Create team
- POST /api/teams/:id/members - Add team member
