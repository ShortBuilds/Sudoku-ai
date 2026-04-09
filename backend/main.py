"""
SudokuAI — Backend API
======================
FastAPI-based REST backend for the SudokuAI web application.

Algorithm: Backtracking Search
  - Enhanced with MRV (Minimum Remaining Values) heuristic
  - Enhanced with Forward Checking (constraint propagation)

Endpoints:
  POST /solve       — Solve a given puzzle; returns solution + step trace
  POST /validate    — Check current board for conflicts
  GET  /generate    — Generate a new puzzle at a given difficulty
  POST /hint        — Return the best next cell to fill (MRV)

Author: SudokuAI Team
Course: AI Mini Project
"""

import time
import copy
import random
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator

# ---------------------------------------------------------------------------
# App Setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="SudokuAI API",
    description="Backtracking-based Sudoku solver with MRV + Forward Checking",
    version="1.0.0",
)

# Allow all origins during development; restrict in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Type aliases
# ---------------------------------------------------------------------------

# A board is a 9x9 list of ints; 0 represents an empty cell.
Board = list[list[int]]
# Domains: for each cell (row, col), the set of still-valid values (1-9).
Domains = dict[tuple[int, int], set[int]]

# ---------------------------------------------------------------------------
# Pydantic Models
# ---------------------------------------------------------------------------

class BoardPayload(BaseModel):
    """Input model for a 9x9 Sudoku board."""
    board: list[list[int]]

    @field_validator("board")
    @classmethod
    def validate_board(cls, board: list[list[int]]) -> list[list[int]]:
        if len(board) != 9:
            raise ValueError("Board must have exactly 9 rows.")
        for row in board:
            if len(row) != 9:
                raise ValueError("Each row must have exactly 9 columns.")
            for cell in row:
                if not (0 <= cell <= 9):
                    raise ValueError("Cell values must be 0 (empty) or 1–9.")
        return board


class HintPayload(BaseModel):
    """Input model for the hint endpoint (board + already-used hints)."""
    board: list[list[int]]
    hints_used: int = 0

    @field_validator("board")
    @classmethod
    def validate_board(cls, board: list[list[int]]) -> list[list[int]]:
        if len(board) != 9:
            raise ValueError("Board must have exactly 9 rows.")
        for row in board:
            if len(row) != 9:
                raise ValueError("Each row must have exactly 9 columns.")
        return board


# ---------------------------------------------------------------------------
# Core Sudoku Logic
# ---------------------------------------------------------------------------

def get_peers(row: int, col: int) -> set[tuple[int, int]]:
    """
    Return all cells that share a row, column, or 3×3 box with (row, col),
    excluding (row, col) itself.  Used for constraint propagation.
    """
    peers: set[tuple[int, int]] = set()

    # Same row
    for c in range(9):
        if c != col:
            peers.add((row, c))

    # Same column
    for r in range(9):
        if r != row:
            peers.add((r, col))

    # Same 3×3 box
    box_row, box_col = (row // 3) * 3, (col // 3) * 3
    for r in range(box_row, box_row + 3):
        for c in range(box_col, box_col + 3):
            if (r, c) != (row, col):
                peers.add((r, c))

    return peers


def is_valid_placement(board: Board, row: int, col: int, num: int) -> bool:
    """
    Return True if placing `num` at (row, col) violates no Sudoku constraints.
    Checks the row, column, and 3×3 box.
    """
    # Row check
    if num in board[row]:
        return False

    # Column check
    if num in [board[r][col] for r in range(9)]:
        return False

    # Box check
    box_row, box_col = (row // 3) * 3, (col // 3) * 3
    for r in range(box_row, box_row + 3):
        for c in range(box_col, box_col + 3):
            if board[r][c] == num:
                return False

    return True


def get_conflicts(board: Board) -> list[tuple[int, int]]:
    """
    Return a list of (row, col) positions that currently conflict with at
    least one peer (duplicate in same row / column / box).
    """
    conflicts: set[tuple[int, int]] = set()

    for row in range(9):
        for col in range(9):
            val = board[row][col]
            if val == 0:
                continue
            for (pr, pc) in get_peers(row, col):
                if board[pr][pc] == val:
                    conflicts.add((row, col))
                    break

    return list(conflicts)


def is_board_valid(board: Board) -> bool:
    """Return True if the board has no conflicts (ignoring empty cells)."""
    return len(get_conflicts(board)) == 0


def is_board_complete(board: Board) -> bool:
    """Return True if every cell is filled and the board has no conflicts."""
    for row in board:
        if 0 in row:
            return False
    return is_board_valid(board)


# ---------------------------------------------------------------------------
# Domain / Forward-Checking Helpers
# ---------------------------------------------------------------------------

def build_domains(board: Board) -> Domains:
    """
    Build the initial domain set for every empty cell.
    For each empty cell, the domain is the set of values not already present
    in its row, column, or box.
    """
    domains: Domains = {}
    for row in range(9):
        for col in range(9):
            if board[row][col] == 0:
                possible: set[int] = set(range(1, 10))
                for (pr, pc) in get_peers(row, col):
                    if board[pr][pc] != 0:
                        possible.discard(board[pr][pc])
                domains[(row, col)] = possible
    return domains


def forward_check(
    domains: Domains, row: int, col: int, num: int
) -> Optional[Domains]:
    """
    Apply forward checking after placing `num` at (row, col).

    Returns a *new* domains dict with `num` removed from all peers, or None
    if forward checking detects a domain-wipe (dead end).
    """
    new_domains = {k: set(v) for k, v in domains.items()}

    for (pr, pc) in get_peers(row, col):
        if (pr, pc) in new_domains:
            new_domains[(pr, pc)].discard(num)
            if len(new_domains[(pr, pc)]) == 0:
                return None  # Dead end detected

    # Remove the assigned cell from domains (it's no longer empty)
    new_domains.pop((row, col), None)

    return new_domains


def select_mrv_cell(domains: Domains) -> Optional[tuple[int, int]]:
    """
    MRV (Minimum Remaining Values) heuristic: pick the unassigned cell with
    the fewest legal values remaining.  Ties are broken arbitrarily.

    Returns None if there are no unassigned cells left.
    """
    if not domains:
        return None

    return min(domains, key=lambda cell: len(domains[cell]))


# ---------------------------------------------------------------------------
# Backtracking Solver
# ---------------------------------------------------------------------------

def backtrack(
    board: Board,
    domains: Domains,
    steps: list[dict],
    max_steps: int = 10_000,
) -> bool:
    """
    Recursive backtracking solver with MRV + Forward Checking.

    Args:
        board:     Current board state (mutated in place).
        domains:   Current domain sets for all empty cells.
        steps:     Accumulator for each assignment/backtrack event.
        max_steps: Safety cap to prevent runaway recursion on invalid puzzles.

    Returns:
        True if a solution was found; False otherwise.
    """
    if len(steps) >= max_steps:
        return False  # Safety guard

    cell = select_mrv_cell(domains)
    if cell is None:
        return True  # All cells assigned — puzzle solved!

    row, col = cell

    for num in sorted(domains[(row, col)]):  # sorted for determinism
        if is_valid_placement(board, row, col, num):
            # Assign
            board[row][col] = num
            steps.append({"row": row, "col": col, "value": num, "action": "assign"})

            # Forward check
            new_domains = forward_check(domains, row, col, num)

            if new_domains is not None:
                result = backtrack(board, new_domains, steps, max_steps)
                if result:
                    return True

            # Backtrack
            board[row][col] = 0
            steps.append({"row": row, "col": col, "value": 0, "action": "backtrack"})

    return False  # No value worked — trigger backtracking in caller


def solve_puzzle(board: Board) -> dict:
    """
    Solve `board` using backtracking + MRV + Forward Checking.

    Returns a dict with:
      - solved:      bool
      - board:       solved board (or original if unsolvable)
      - steps:       list of {row, col, value, action} dicts
      - steps_count: total steps taken
      - time_ms:     wall-clock time in milliseconds
      - algorithm:   algorithm description string
    """
    board_copy = copy.deepcopy(board)
    domains = build_domains(board_copy)
    steps: list[dict] = []

    start = time.perf_counter()
    solved = backtrack(board_copy, domains, steps)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)

    return {
        "solved": solved,
        "board": board_copy if solved else board,
        "steps": steps,
        "steps_count": len(steps),
        "time_ms": elapsed_ms,
        "algorithm": "Backtracking Search with MRV + Forward Checking",
    }


# ---------------------------------------------------------------------------
# Puzzle Generation
# ---------------------------------------------------------------------------

DIFFICULTY_CLUES = {
    "easy":   36,   # ~36 clues remaining (45 removed)
    "medium": 30,   # ~30 clues remaining (51 removed)
    "hard":   24,   # ~24 clues remaining (57 removed)
}


def generate_solved_board() -> Board:
    """
    Generate a fully solved, randomly shuffled Sudoku board by running
    the backtracking solver on an empty board with shuffled value order.
    """
    board: Board = [[0] * 9 for _ in range(9)]

    def fill(board: Board) -> bool:
        for row in range(9):
            for col in range(9):
                if board[row][col] == 0:
                    values = list(range(1, 10))
                    random.shuffle(values)
                    for num in values:
                        if is_valid_placement(board, row, col, num):
                            board[row][col] = num
                            if fill(board):
                                return True
                            board[row][col] = 0
                    return False
        return True

    fill(board)
    return board


def count_solutions(board: Board, limit: int = 2) -> int:
    """
    Count the number of solutions for `board` up to `limit`.
    Used to guarantee uniqueness: stop as soon as we find 2 solutions.
    """
    count = [0]

    def backtrack_count(board: Board) -> None:
        if count[0] >= limit:
            return

        # Find first empty cell (simple left-to-right scan; speed is OK here)
        for row in range(9):
            for col in range(9):
                if board[row][col] == 0:
                    for num in range(1, 10):
                        if is_valid_placement(board, row, col, num):
                            board[row][col] = num
                            backtrack_count(board)
                            board[row][col] = 0
                            if count[0] >= limit:
                                return
                    return  # No valid number — dead end

        # Reached here means board is complete
        count[0] += 1

    backtrack_count(board)
    return count[0]


def generate_puzzle(difficulty: str = "medium") -> dict:
    """
    Generate a Sudoku puzzle with a unique solution at the requested difficulty.

    Strategy:
      1. Generate a fully solved board (shuffled).
      2. Randomly remove cells one at a time.
      3. After each removal, verify unique solution is preserved.
      4. Stop when the desired number of clues is reached.

    Returns a dict with:
      - puzzle:     the incomplete board (0 = empty)
      - solution:   the complete solved board
      - difficulty: difficulty label
      - clues:      number of given cells
    """
    difficulty = difficulty.lower()
    if difficulty not in DIFFICULTY_CLUES:
        difficulty = "medium"

    target_clues = DIFFICULTY_CLUES[difficulty]

    solution = generate_solved_board()
    puzzle = copy.deepcopy(solution)

    # List of all positions, shuffled for random removal order
    positions = [(r, c) for r in range(9) for c in range(9)]
    random.shuffle(positions)

    clues = 81  # start fully filled

    for (row, col) in positions:
        if clues <= target_clues:
            break

        backup = puzzle[row][col]
        puzzle[row][col] = 0

        # Check uniqueness — if more than 1 solution, restore the cell
        if count_solutions(copy.deepcopy(puzzle), limit=2) != 1:
            puzzle[row][col] = backup
        else:
            clues -= 1

    return {
        "puzzle": puzzle,
        "solution": solution,
        "difficulty": difficulty,
        "clues": clues,
    }


# ---------------------------------------------------------------------------
# Hint System
# ---------------------------------------------------------------------------

def get_hint(board: Board, solution: Optional[Board] = None) -> Optional[dict]:
    """
    Return the best next hint cell using the MRV heuristic.

    If a pre-computed `solution` is provided, the hint value is taken from it.
    Otherwise, the puzzle is solved on-the-fly to determine the correct value.

    Returns:
      {row, col, value} or None if no hint is available (board already complete).
    """
    domains = build_domains(board)

    if not domains:
        return None  # No empty cells

    # Pick the most constrained empty cell
    cell = select_mrv_cell(domains)
    if cell is None:
        return None

    row, col = cell

    if solution is not None:
        value = solution[row][col]
    else:
        # Solve to find the correct value
        result = solve_puzzle(board)
        if not result["solved"]:
            return None
        value = result["board"][row][col]

    return {"row": row, "col": col, "value": value}


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------

@app.get("/", summary="Health check")
def root():
    """Basic health-check endpoint."""
    return {
        "status": "ok",
        "message": "SudokuAI API is running.",
        "version": "1.0.0",
    }


@app.post("/solve", summary="Solve a Sudoku puzzle")
def api_solve(payload: BoardPayload):
    """
    Solve the provided 9×9 Sudoku board using Backtracking + MRV + Forward Checking.

    **Request body:**
    ```json
    { "board": [[...], [...], ...] }
    ```
    Cells must be integers 0–9; 0 = empty.

    **Response:**
    - `solved`       — whether a solution was found
    - `board`        — the solved board (or original if unsolvable)
    - `steps`        — ordered list of {row, col, value, action} for animation
    - `steps_count`  — total number of steps (assigns + backtracks)
    - `time_ms`      — wall-clock solving time in milliseconds
    - `algorithm`    — algorithm description string
    """
    board = payload.board

    if not is_board_valid(board):
        raise HTTPException(
            status_code=400,
            detail="The provided board already contains conflicts and cannot be solved.",
        )

    result = solve_puzzle(board)
    return result


@app.post("/validate", summary="Validate the current board state")
def api_validate(payload: BoardPayload):
    """
    Check the current board for constraint violations (duplicates in rows,
    columns, or 3×3 boxes).

    **Response:**
    - `valid`       — True if no conflicts are present
    - `complete`    — True if the board is fully filled and valid (puzzle solved!)
    - `conflicts`   — list of {row, col} positions that are in conflict
    - `empty_cells` — count of remaining empty cells
    """
    board = payload.board
    conflicts_raw = get_conflicts(board)
    conflicts = [{"row": r, "col": c} for (r, c) in conflicts_raw]
    empty_cells = sum(1 for row in board for cell in row if cell == 0)

    return {
        "valid": len(conflicts) == 0,
        "complete": is_board_complete(board),
        "conflicts": conflicts,
        "empty_cells": empty_cells,
    }


@app.get("/generate", summary="Generate a new Sudoku puzzle")
def api_generate(difficulty: str = "medium"):
    """
    Generate a new Sudoku puzzle with a unique solution.

    **Query parameter:**
    - `difficulty` — `easy` | `medium` | `hard` (default: `medium`)

    **Response:**
    - `puzzle`      — 9×9 board with 0s for empty cells
    - `solution`    — the complete solved board
    - `difficulty`  — difficulty level used
    - `clues`       — number of pre-filled cells
    """
    if difficulty not in DIFFICULTY_CLUES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid difficulty '{difficulty}'. Choose from: easy, medium, hard.",
        )

    return generate_puzzle(difficulty)


@app.post("/hint", summary="Get a hint for the next best cell to fill")
def api_hint(payload: HintPayload):
    """
    Suggest the next cell to fill, chosen by the MRV heuristic (most
    constrained cell first — the same heuristic the AI solver uses).

    **Request body:**
    ```json
    { "board": [[...], ...], "hints_used": 1 }
    ```

    **Response:**
    - `hint`        — {row, col, value} or null if no hints available
    - `hints_used`  — updated hint count
    - `hints_remaining` — how many hints are left (max 3)
    - `message`     — human-readable feedback
    """
    MAX_HINTS = 3

    if payload.hints_used >= MAX_HINTS:
        return {
            "hint": None,
            "hints_used": payload.hints_used,
            "hints_remaining": 0,
            "message": "No hints remaining. You've used all 3 hints for this puzzle.",
        }

    board = payload.board

    if not is_board_valid(board):
        raise HTTPException(
            status_code=400,
            detail="The board contains conflicts. Fix them before requesting a hint.",
        )

    hint = get_hint(board)

    if hint is None:
        return {
            "hint": None,
            "hints_used": payload.hints_used,
            "hints_remaining": MAX_HINTS - payload.hints_used,
            "message": "The puzzle is already complete!",
        }

    new_hints_used = payload.hints_used + 1

    return {
        "hint": hint,
        "hints_used": new_hints_used,
        "hints_remaining": MAX_HINTS - new_hints_used,
        "message": f"Hint {new_hints_used}/{MAX_HINTS}: Try placing {hint['value']} at row {hint['row'] + 1}, column {hint['col'] + 1}.",
    }


# ---------------------------------------------------------------------------
# Algorithm Info (static, for the About / Algorithm page)
# ---------------------------------------------------------------------------

@app.get("/algorithm-info", summary="Algorithm analysis and comparison")
def api_algorithm_info():
    """
    Return static algorithm analysis data for display on the frontend's
    Algorithm Info Panel or About page.
    """
    return {
        "primary_algorithm": {
            "name": "Backtracking Search with MRV + Forward Checking",
            "description": (
                "A depth-first search that tries values one by one, "
                "using MRV to pick the most constrained cell next and "
                "forward checking to prune impossible values early."
            ),
            "time_complexity": "O(9^n) worst case, where n = number of empty cells",
            "space_complexity": "O(n) — recursion stack depth equals number of empty cells",
            "complete": True,
            "optimal": "N/A — all valid solutions are equally valid for a CSP",
        },
        "comparison_table": [
            {
                "algorithm": "Brute Force",
                "time_complexity": "O(9^81)",
                "space_complexity": "O(1)",
                "complete": True,
                "optimal": "N/A",
                "notes": "Tries every permutation — completely impractical.",
            },
            {
                "algorithm": "Backtracking",
                "time_complexity": "O(9^n)",
                "space_complexity": "O(n)",
                "complete": True,
                "optimal": "N/A",
                "notes": "Feasible; prunes dead ends early.",
            },
            {
                "algorithm": "Backtracking + MRV",
                "time_complexity": "Much faster in practice",
                "space_complexity": "O(n)",
                "complete": True,
                "optimal": "N/A",
                "notes": "Picks the hardest cell first — dramatically fewer backtracks.",
            },
            {
                "algorithm": "AC-3 (Arc Consistency)",
                "time_complexity": "O(n * d^3)",
                "space_complexity": "O(n)",
                "complete": False,
                "optimal": "N/A",
                "notes": "Alone cannot guarantee a solution; used as a pre-processor.",
            },
        ],
        "mrv_heuristic": {
            "name": "Minimum Remaining Values (MRV)",
            "aka": "Fail-First Heuristic",
            "description": (
                "Select the unassigned variable with the smallest domain. "
                "Detects failures early and reduces the search tree size significantly."
            ),
        },
        "forward_checking": {
            "name": "Forward Checking",
            "description": (
                "After each assignment, immediately remove the assigned value "
                "from the domains of all peers. If any peer's domain becomes empty, "
                "backtrack immediately without exploring further."
            ),
        },
    }


# ---------------------------------------------------------------------------
# Entry Point (for local development)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)