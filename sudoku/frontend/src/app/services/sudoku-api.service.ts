import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, map } from 'rxjs';

export type Difficulty = 'easy' | 'medium' | 'hard';
export type SearchAction = 'ASSIGN' | 'BACKTRACK';

export interface GeneratedBoard {
  board: number[][];
  difficulty: string;
}

export interface ConsistencyResult {
  valid: boolean;
  conflicts: [number, number][];
  message: string;
}

export interface PlaybackStep {
  action: SearchAction;
  cell: [number, number];
  value: number;
  depth: number;
}

export interface SolveResult {
  solved: boolean;
  board: number[][];
  searchSteps: PlaybackStep[];
  timeMs: number;
}

interface BackendSearchStep {
  action: string;
  cell: [number, number];
  value: number;
  depth: number;
}

interface BackendSolveResult {
  solved: boolean;
  board: number[][];
  search_steps?: BackendSearchStep[];
  time_ms: number;
}

export interface CompleteValidation {
  valid: boolean;
  solvable: boolean;
  message: string;
}

@Injectable({ providedIn: 'root' })
export class SudokuApiService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = '/api';

  generateBoard(difficulty: Difficulty): Observable<GeneratedBoard> {
    let backendDifficulty: string = difficulty;
    if (difficulty === 'medium') {
      backendDifficulty = 'intermediate';
    }

    return this.http.get<GeneratedBoard>(`${this.baseUrl}/generate`, {
      params: { difficulty: backendDifficulty }
    });
  }

  checkMove(board: number[][], row: number, col: number, value: number): Observable<ConsistencyResult> {
    return this.http.post<{
      valid: boolean;
      conflicts: [number, number][];
    }>(`${this.baseUrl}/check-move`, { board, row, col, value }).pipe(
      map((result) => ({
        valid: result.valid,
        conflicts: result.conflicts ?? [],
        message: result.valid ? 'Move accepted' : 'This move conflicts with another cell'
      }))
    );
  }

  solve(board: number[][]): Observable<SolveResult> {
    return this.http.post<BackendSolveResult>(`${this.baseUrl}/solve`, { board }).pipe(
      map((result) => {
        const searchSteps: PlaybackStep[] = [];
        for (const step of result.search_steps ?? []) {
          const action = step.action.toUpperCase();
          if (action === 'ASSIGN' || action === 'BACKTRACK') {
            searchSteps.push({
              action,
              cell: step.cell,
              value: step.value,
              depth: step.depth
            });
          }
        }

        return {
          solved: result.solved,
          board: result.board,
          searchSteps,
          timeMs: result.time_ms
        };
      })
    );
  }

  validateComplete(board: number[][]): Observable<CompleteValidation> {
    return this.http.post<CompleteValidation>(`${this.baseUrl}/validate`, { board });
  }
}
