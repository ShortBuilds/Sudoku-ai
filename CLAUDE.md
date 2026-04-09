# SudokuAI Project Guide

## Tech Stack
- Frontend: React + Tailwind CSS (Vite)
- Backend: Python FastAPI (Algorithm logic here)
- Database: Supabase
- Deployment: Vercel

## Rules for Claude
- Always refer to @PRD.md before starting a new feature.
- Maintain a clear separation between `/frontend` and `/backend`.
- Use Backtracking with MRV for the solver logic.
- Ensure all API responses follow a consistent JSON format.

## Commands
- Install Frontend: `cd frontend && npm install`
- Run Backend: `cd backend && uvicorn main:app --reload`