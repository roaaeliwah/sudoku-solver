import { CommonModule } from '@angular/common';
import { Component, OnDestroy, OnInit, inject } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { Subscription } from 'rxjs';
import {
  Difficulty,
  PlaybackStep,
  SudokuApiService
} from '../services/sudoku-api.service';

type Mode = 'auto' | 'custom' | 'play';

const PREVIEW_BOARD = [
  [5, 3, 0, 0, 7, 0, 0, 0, 0],
  [6, 0, 0, 1, 9, 5, 0, 0, 0],
  [0, 9, 8, 0, 0, 0, 0, 6, 0],
  [8, 0, 0, 0, 6, 0, 0, 0, 3],
  [4, 0, 0, 8, 0, 3, 0, 0, 1],
  [7, 0, 0, 0, 2, 0, 0, 0, 6],
  [0, 6, 0, 0, 0, 0, 2, 8, 0],
  [0, 0, 0, 4, 1, 9, 0, 0, 5],
  [0, 0, 0, 0, 8, 0, 0, 7, 9]
];

@Component({
  selector: 'app-workspace',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './workspace.html',
  styleUrl: './workspace.scss'
})
export class Workspace implements OnInit, OnDestroy {
  private readonly route = inject(ActivatedRoute);
  private readonly api = inject(SudokuApiService);
  private routeSubscription?: Subscription;
  private playbackTimer?: number;

  readonly indexes = [0, 1, 2, 3, 4, 5, 6, 7, 8];
  readonly digits = [1, 2, 3, 4, 5, 6, 7, 8, 9];
  readonly difficulties: Difficulty[] = ['easy', 'medium', 'hard'];

  mode: Mode = 'auto';
  difficulty: Difficulty = 'easy';
  board = this.copyBoard(PREVIEW_BOARD);
  startingBoard = this.copyBoard(PREVIEW_BOARD);
  fixedCells = this.createFixedCells(this.startingBoard);
  selectedCell: [number, number] = [0, 2];
  conflictCells: [number, number][] = [];
  undoStack: number[][][] = [];
  liveCheck = true;
  isInputLocked = false;
  isBusy = false;
  errorMessage = '';
  statusMessage = '';
  solveTimeMs: number | null = null;
  solvable: boolean | null = null;
  playbackSteps: PlaybackStep[] = [];
  playbackBoard = this.copyBoard(PREVIEW_BOARD);
  playbackStart = this.copyBoard(PREVIEW_BOARD);
  currentStepIndex = 0;
  isPlaying = false;
  playbackSpeed = '1x';

  ngOnInit(): void {
    this.routeSubscription = this.route.data.subscribe((data) => {
      this.mode = data['mode'] as Mode;
      this.stopPlayback();
      this.prepareMode();
    });
  }

  ngOnDestroy(): void {
    this.routeSubscription?.unsubscribe();
    this.stopPlayback();
  }

  get modeTitle(): string {
    if (this.mode === 'custom') return 'CUSTOM INPUT';
    if (this.mode === 'play') return 'INTERACTIVE PLAY';
    return 'AI AUTO-SOLVE';
  }

  get filledCells(): number {
    let count = 0;
    for (const row of this.board) {
      for (const value of row) {
        if (value !== 0) count += 1;
      }
    }
    return count;
  }

  get completionSegments(): number {
    return Math.ceil(this.filledCells / 9);
  }

  get playbackSegmentsFilled(): number {
    if (this.playbackSteps.length === 0) return 0;
    return Math.ceil((this.currentStepIndex / this.playbackSteps.length) * 9);
  }

  get selectedValue(): number {
    return this.board[this.selectedCell[0]][this.selectedCell[1]];
  }

  get currentStep(): PlaybackStep | null {
    if (this.currentStepIndex === 0) return null;
    return this.playbackSteps[this.currentStepIndex - 1] ?? null;
  }

  get digitCounts(): number[] {
    const counts = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
    for (const row of this.board) {
      for (const value of row) {
        if (value > 0 && value <= 9) counts[value] += 1;
      }
    }
    return counts;
  }

  prepareMode(): void {
    this.clearMessages();
    this.solveTimeMs = null;
    this.solvable = null;
    this.playbackSteps = [];
    this.currentStepIndex = 0;
    this.undoStack = [];
    this.isInputLocked = false;
    this.conflictCells = [];

    if (this.mode === 'custom') {
      this.startingBoard = this.emptyBoard();
      this.setBoard(this.startingBoard);
      this.statusMessage = 'Enter a puzzle · each move is checked by the API';
    } else if (this.mode === 'play') {
      this.startingBoard = this.copyBoard(PREVIEW_BOARD);
      this.setBoard(this.startingBoard);
      this.statusMessage = '';
    } else {
      this.startingBoard = this.copyBoard(PREVIEW_BOARD);
      this.setBoard(this.startingBoard);
      this.statusMessage = '';
    }

    this.playbackStart = this.copyBoard(this.board);
    this.playbackBoard = this.copyBoard(this.board);
  }

  setDifficulty(event: Event): void {
    this.difficulty = (event.target as HTMLSelectElement).value as Difficulty;
  }

  setPlaybackSpeed(event: Event): void {
    this.playbackSpeed = (event.target as HTMLSelectElement).value;
    if (this.isPlaying) this.startPlaybackTimer();
  }

  generateBoard(): void {
    this.isBusy = true;
    this.errorMessage = '';
    this.api.generateBoard(this.difficulty).subscribe({
      next: (result) => {
        this.startingBoard = this.copyBoard(result.board);
        this.setBoard(result.board);
        this.playbackStart = this.copyBoard(result.board);
        this.playbackBoard = this.copyBoard(result.board);
        this.playbackSteps = [];
        this.currentStepIndex = 0;
        this.undoStack = [];
        this.solveTimeMs = null;
        this.solvable = null;
        this.conflictCells = [];
        this.isInputLocked = false;
        this.statusMessage = `${this.difficulty.toUpperCase()} PUZZLE LOADED`;
        this.isBusy = false;
      },
      error: () => {
        this.errorMessage = 'Could not reach /api/generate. The backend route is currently a stub.';
        this.isBusy = false;
      }
    });
  }

  clearBoard(): void {
    this.stopPlayback();
    this.startingBoard = this.emptyBoard();
    this.setBoard(this.startingBoard);
    this.playbackStart = this.copyBoard(this.board);
    this.playbackBoard = this.copyBoard(this.board);
    this.playbackSteps = [];
    this.currentStepIndex = 0;
    this.undoStack = [];
    this.solveTimeMs = null;
    this.solvable = null;
    this.conflictCells = [];
    this.isInputLocked = false;
    this.clearMessages();
    this.statusMessage = 'Empty board ready for input';
  }

  solveBoard(): void {
    this.isBusy = true;
    this.errorMessage = '';
    this.stopPlayback();
    const inputBoard = this.copyBoard(this.board);
    this.startingBoard = this.copyBoard(inputBoard);
    this.playbackStart = this.copyBoard(inputBoard);

    this.api.solve(inputBoard).subscribe({
      next: (result) => {
        this.solveTimeMs = result.timeMs;
        this.solvable = result.solved;
        this.playbackSteps = result.searchSteps;
        this.currentStepIndex = 0;
        this.playbackBoard = this.copyBoard(inputBoard);
        this.fixedCells = this.createFixedCells(inputBoard);

        if (!result.solved) {
          this.errorMessage = 'UNSOLVABLE BOARD — NO VALID SOLUTION';
          this.statusMessage = 'Solver could not complete this puzzle';
        } else if (this.playbackSteps.length === 0) {
          this.playbackBoard = this.copyBoard(result.board);
          this.statusMessage = 'BOARD SOLVED · no search playback steps returned';
        } else {
          this.statusMessage = 'SOLUTION READY · start playback';
        }
        this.isBusy = false;
      },
      error: () => {
        this.errorMessage = 'Could not reach /api/solve. The backend route is currently a stub.';
        this.isBusy = false;
      }
    });
  }

  selectCell(row: number, col: number): void {
    this.selectedCell = [row, col];
  }

  enterDigit(value: number): void {
    if (this.mode === 'auto' || this.isBusy || this.isInputLocked) return;
    const row = this.selectedCell[0];
    const col = this.selectedCell[1];
    if (this.fixedCells[row][col]) return;

    const before = this.copyBoard(this.board);
    this.undoStack.push(before);
    this.board[row][col] = value;
    this.conflictCells = [];
    this.errorMessage = '';

    const shouldCheck = this.mode === 'custom' || (this.mode === 'play' && this.liveCheck);
    if (!shouldCheck) {
      this.statusMessage = 'MOVE RECORDED';
      return;
    }

    this.api.checkMove(this.copyBoard(this.board), row, col, value).subscribe({
      next: (result) => {
        if (!result.valid) {
          this.conflictCells = result.conflicts;
          if (!this.conflictCells.some(([r, c]) => r === row && c === col)) {
            this.conflictCells.push([row, col]);
          }
          this.errorMessage = this.mode === 'play'
            ? 'CONFLICT DETECTED — UNDO STEP TO CONTINUE'
            : 'CONFLICT DETECTED — CORRECT OR UNDO THIS ENTRY';
          this.isInputLocked = this.mode === 'play';
        } else {
          this.statusMessage = 'MOVE VERIFIED';
        }
      },
      error: () => {
        this.errorMessage = 'Move check endpoint unavailable; entry kept locally.';
        this.statusMessage = 'API CHECK UNAVAILABLE';
      }
    });
  }

  eraseSelected(): void {
    if (this.mode === 'auto' || this.isBusy || this.isInputLocked) return;
    const row = this.selectedCell[0];
    const col = this.selectedCell[1];
    if (this.fixedCells[row][col]) return;
    this.undoStack.push(this.copyBoard(this.board));
    this.board[row][col] = 0;
    this.conflictCells = [];
    this.errorMessage = '';
    this.statusMessage = 'ENTRY CLEARED';
  }

  undo(): void {
    const previousBoard = this.undoStack.pop();
    if (!previousBoard) return;
    this.setBoard(previousBoard);
    this.conflictCells = [];
    this.isInputLocked = false;
    this.errorMessage = '';
    this.statusMessage = 'LAST MOVE UNDONE';
  }

  submitCompleteBoard(): void {
    this.isBusy = true;
    this.errorMessage = '';
    this.api.validateComplete(this.copyBoard(this.board)).subscribe({
      next: (result) => {
        this.statusMessage = result.valid && result.solvable
          ? 'BOARD VALID · RUN COMPLETE'
          : 'BOARD INVALID · CHECK THE COMPLETED GRID';
        if (!result.valid || !result.solvable) {
          this.errorMessage = result.message || 'BOARD VALIDATION FAILED';
        }
        this.isBusy = false;
      },
      error: () => {
        this.errorMessage = 'Could not reach /api/validate. The backend route is currently a stub.';
        this.isBusy = false;
      }
    });
  }

  isPeerHighlight(row: number, col: number): boolean {
    const selectedRow = this.selectedCell[0];
    const selectedCol = this.selectedCell[1];
    const sameBox = Math.floor(row / 3) === Math.floor(selectedRow / 3)
      && Math.floor(col / 3) === Math.floor(selectedCol / 3);
    return row === selectedRow || col === selectedCol || sameBox;
  }

  isSameValue(row: number, col: number): boolean {
    const value = this.board[this.selectedCell[0]][this.selectedCell[1]];
    return value !== 0 && this.board[row][col] === value;
  }

  isConflict(row: number, col: number): boolean {
    for (const conflict of this.conflictCells) {
      if (conflict[0] === row && conflict[1] === col) return true;
    }
    return false;
  }

  isLastAction(row: number, col: number): boolean {
    const step = this.currentStep;
    return step !== null && step.cell[0] === row && step.cell[1] === col;
  }

  isBacktrackCell(row: number, col: number): boolean {
    const step = this.currentStep;
    return step !== null && step.action === 'BACKTRACK'
      && step.cell[0] === row && step.cell[1] === col;
  }

  cellValue(row: number, col: number): number {
    return this.mode !== 'play' && this.solvable === true
      ? this.playbackBoard[row][col]
      : this.board[row][col];
  }

  onCellKeydown(event: KeyboardEvent, row: number, col: number): void {
    if (event.key === 'ArrowUp' || event.key === 'ArrowDown'
      || event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      let nextRow = row;
      let nextCol = col;
      if (event.key === 'ArrowUp') nextRow = Math.max(0, row - 1);
      if (event.key === 'ArrowDown') nextRow = Math.min(8, row + 1);
      if (event.key === 'ArrowLeft') nextCol = Math.max(0, col - 1);
      if (event.key === 'ArrowRight') nextCol = Math.min(8, col + 1);
      this.selectCell(nextRow, nextCol);
      document.getElementById(`cell-${nextRow}-${nextCol}`)?.focus();
      return;
    }

    if (/^[1-9]$/.test(event.key)) {
      event.preventDefault();
      this.selectCell(row, col);
      this.enterDigit(Number(event.key));
    } else if (event.key === 'Backspace' || event.key === 'Delete') {
      event.preventDefault();
      this.selectCell(row, col);
      this.eraseSelected();
    }
  }

  togglePlayback(): void {
    if (this.isPlaying) {
      this.stopPlayback();
    } else if (this.currentStepIndex < this.playbackSteps.length) {
      this.isPlaying = true;
      this.startPlaybackTimer();
    }
  }

  stepForward(): void {
    if (this.currentStepIndex >= this.playbackSteps.length) {
      this.stopPlayback();
      return;
    }
    this.currentStepIndex += 1;
    this.applySteps(this.currentStepIndex);
    if (this.currentStepIndex >= this.playbackSteps.length) this.stopPlayback();
  }

  stepBack(): void {
    this.stopPlayback();
    if (this.currentStepIndex > 0) this.currentStepIndex -= 1;
    this.applySteps(this.currentStepIndex);
  }

  resetPlayback(): void {
    this.stopPlayback();
    this.currentStepIndex = 0;
    this.playbackBoard = this.copyBoard(this.playbackStart);
  }

  seekPlayback(event: Event): void {
    this.stopPlayback();
    this.currentStepIndex = Number((event.target as HTMLInputElement).value);
    this.applySteps(this.currentStepIndex);
  }

  private startPlaybackTimer(): void {
    this.stopPlayback();
    if (this.playbackSpeed === 'Instant') {
      while (this.currentStepIndex < this.playbackSteps.length) this.stepForward();
      return;
    }
    let delay = 650;
    if (this.playbackSpeed === '0.5x') delay = 1300;
    if (this.playbackSpeed === '2x') delay = 325;
    this.isPlaying = true;
    this.playbackTimer = window.setInterval(() => this.stepForward(), delay);
  }

  private stopPlayback(): void {
    if (this.playbackTimer !== undefined) {
      window.clearInterval(this.playbackTimer);
      this.playbackTimer = undefined;
    }
    this.isPlaying = false;
  }

  private applySteps(count: number): void {
    this.playbackBoard = this.copyBoard(this.playbackStart);
    for (let index = 0; index < count; index += 1) {
      const step = this.playbackSteps[index];
      const row = step.cell[0];
      const col = step.cell[1];
      if (step.action === 'ASSIGN') this.playbackBoard[row][col] = step.value;
      else this.playbackBoard[row][col] = 0;
    }
  }

  private setBoard(board: number[][]): void {
    this.board = this.copyBoard(board);
    this.fixedCells = this.createFixedCells(board);
  }

  private createFixedCells(board: number[][]): boolean[][] {
    const fixed = [];
    for (const row of board) {
      const fixedRow = [];
      for (const value of row) fixedRow.push(value !== 0);
      fixed.push(fixedRow);
    }
    return fixed;
  }

  private emptyBoard(): number[][] {
    const empty = [];
    for (let row = 0; row < 9; row += 1) {
      const values = [];
      for (let col = 0; col < 9; col += 1) values.push(0);
      empty.push(values);
    }
    return empty;
  }

  private copyBoard(board: number[][]): number[][] {
    const copy = [];
    for (const row of board) copy.push(row.slice());
    return copy;
  }

  private clearMessages(): void {
    this.errorMessage = '';
    this.statusMessage = '';
  }
}
