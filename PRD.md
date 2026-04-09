# Product Requirements Document (PRD)
## Project: SudokuAI — An Intelligent Sudoku Web Application

---

## 1. Project Overview

**Project Name:** SudokuAI  
**Type:** Full-Stack Web Application  
**Course Context:** AI Mini Project — Algorithm Implementation  
**Team Size:** 5 members  
**Primary Goal:** Build a visually stunning, educationally rich Sudoku web app powered by AI search algorithms (Backtracking + optionally Arc Consistency / A*).

---

## 2. Problem Statement

Sudoku is a classic constraint satisfaction problem (CSP). Solving it programmatically requires intelligent search algorithms. This project demonstrates how AI techniques — specifically backtracking search with constraint propagation — can be applied to a real, visual, interactive problem.

Users (students, puzzle enthusiasts) need:
- A way to play and practice Sudoku
- A way to verify their solutions
- A way to get help (hints, step-by-step solving)
- A way to understand *how* AI solves Sudoku
- A resource to *learn* Sudoku rules and solving strategies

---

## 3. Target Users

- College students learning AI/algorithms
- Puzzle enthusiasts
- Beginners learning Sudoku
- Professors/evaluators reviewing the project

---

## 4. Core Features (Functional Requirements)

### 4.1 Sudoku Board (Interactive Grid)
- 9×9 interactive Sudoku grid
- Pre-filled cells (clues) shown in a distinct style (bold, different color)
- User-input cells editable via keyboard or number pad
- Input validation: only digits 1–9 allowed
- Highlight conflicting cells in real-time (same row/column/box)
- Responsive design (works on desktop and mobile)

### 4.2 Mode: Solve My Puzzle (User Inputs a Sudoku)
- User can manually enter any Sudoku puzzle into the grid
- Click **"Validate"** → App checks if current board state has conflicts
- Click **"Check Solution"** → App tells if the fully filled board is correct or not
- Click **"AI Solve"** → AI solves the entered puzzle and animates the process

### 4.3 Mode: Play a Random Puzzle
- Click **"Generate Puzzle"** → App generates a valid Sudoku with a unique solution
- Difficulty levels: Easy / Medium / Hard (controls number of clues given)
- User fills in the rest
- Click **"Check Solution"** to verify
- Timer shown while solving

### 4.4 AI Solver with Visualization
- When "AI Solve" is clicked, the algorithm solves step by step
- Each cell fill is animated so the user can *watch* the algorithm work
- Speed control: Slow / Normal / Fast
- After solving, show a summary:
  - Number of steps taken
  - Time taken
  - Algorithm used

### 4.5 Hint System
- Click **"Hint"** → Reveals one correct cell (chosen intelligently — the most constrained cell first, MRV heuristic)
- Maximum 3 hints per puzzle
- Each hint is highlighted distinctly

### 4.6 Learn Page — "How to Solve Sudoku"
A dedicated page (or modal) teaching Sudoku strategies:

**Sections:**
1. **What is Sudoku?** — Rules explained simply
2. **Basic Strategy: Elimination** — How to find cells with only one possibility
3. **Naked Singles** — When only one number fits in a cell
4. **Hidden Singles** — When a number fits in only one cell in a row/column/box
5. **Backtracking Explained** — Visual animation showing how AI backtracks
6. **Tips for Beginners** — Step-by-step walkthrough of solving a sample puzzle

Each section should have:
- Clear text explanation
- A small interactive or animated visual example
- A "Try It" button that loads a practice puzzle

### 4.7 Algorithm Info Panel (For AI Course Requirements)
A visible panel or page showing:
- **Algorithm Used:** Backtracking Search (with MRV + Forward Checking)
- **Time Complexity:** O(9^(n)) where n = empty cells (worst case)
- **Space Complexity:** O(n) for recursion stack
- **Completeness:** Yes — guaranteed to find solution if one exists
- **Optimality:** N/A (finds *a* solution, not necessarily the "best")
- **Comparison Table:** Backtracking vs Brute Force vs Arc Consistency (AC-3)

---

## 5. Non-Functional Requirements

| Requirement | Detail |
|---|---|
| Performance | Puzzle generation < 1 second. Solver animation starts within 200ms |
| Responsiveness | Works on screen widths 375px (mobile) to 1440px (desktop) |
| Accessibility | Keyboard navigable grid, sufficient color contrast |
| Code Quality | Modular, commented, well-structured. Python backend, JS/React frontend |
| Deployability | Must run locally via GitHub clone + simple setup commands |

---

## 6. Tech Stack

### Frontend
- **React.js** (component-based UI)
- **Tailwind CSS** or **CSS Modules** (styling)
- **Framer Motion** (animations for solver visualization)

### Backend
- **Python** (Flask or FastAPI)
- Sudoku logic: backtracking algorithm implemented in pure Python
- REST API endpoints:
  - `POST /solve` — takes a puzzle, returns solved board + steps
  - `POST /validate` — checks current board for conflicts
  - `GET /generate?difficulty=easy` — returns a new puzzle
  - `POST /hint` — returns the best next cell to fill

### Deployment / Dev
- GitHub repository (public)
- Run locally: `npm start` (frontend) + `python app.py` (backend)
- Optional: Deploy frontend to **Vercel**, backend to **Render**

---

## 7. Pages / Screens

| Page | Description |
|---|---|
| `/` Home | Hero section, choose mode (Play / Input Puzzle), visual design |
| `/play` | Game board with timer, hint, check solution |
| `/solver` | Input a puzzle and watch AI solve it |
| `/learn` | Tutorial page — Sudoku strategies + algorithm explanation |
| `/about` | Team info, course context, algorithm analysis |

---

## 8. AI Algorithm Requirements (Per Teacher Guidelines)

### Primary Algorithm: Backtracking Search
- Implemented in Python
- Enhanced with:
  - **MRV Heuristic** (Minimum Remaining Values) — pick most constrained cell first
  - **Forward Checking** — eliminate impossible values after each assignment

### Analysis to Include:
1. **Time Complexity:** O(9^n) worst case; practically much faster with MRV
2. **Space Complexity:** O(n) recursion depth where n = number of empty cells
3. **Completeness:** Yes — exhaustive search guarantees finding a solution
4. **Optimality:** Not applicable (all valid solutions are equally "optimal" for CSPs)

### Comparison (Recommended):
| Algorithm | Time Complexity | Space | Complete? | Optimal? |
|---|---|---|---|---|
| Brute Force | O(9^81) | O(1) | Yes | N/A |
| Backtracking | O(9^n) | O(n) | Yes | N/A |
| Backtracking + MRV | Much faster in practice | O(n) | Yes | N/A |
| AC-3 (Arc Consistency) | O(n * d^3) | O(n) | No (alone) | N/A |

---

## 9. Out of Scope
- User accounts / login
- Leaderboards
- Multiplayer
- Mobile app (native iOS/Android)

---

## 10. Success Metrics
- All 4 modes work correctly (input, generate, solve, learn)
- AI solver correctly solves any valid Sudoku
- Solver animation is smooth and understandable
- Learn page is genuinely educational
- Code is clean, commented, on GitHub, and runnable with simple commands
- Algorithm analysis is clearly documented

---

## 11. Milestones

| Week | Goal |
|---|---|
| Week 1 | Finalize design, set up GitHub, build basic grid UI |
| Week 2 | Backend: implement backtracking solver + API endpoints |
| Week 3 | Connect frontend to backend, build solver animation |
| Week 4 | Hint system, Learn page, algorithm panel |
| Week 5 | Polish UI, test edge cases, write README, deploy |