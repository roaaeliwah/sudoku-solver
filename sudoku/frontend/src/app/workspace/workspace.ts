import { CommonModule } from '@angular/common';
import { ChangeDetectorRef, Component, OnDestroy, OnInit, inject } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { Subscription } from 'rxjs';
import {
  ArcPair,
  ArcRunSummary,
  ArcTraceStep,
  Difficulty,
  SearchTraceStep,
  SolveTraceEvent,
  SudokuApiService
} from '../services/sudoku-api.service';

type Mode = 'auto' | 'custom' | 'play';

/** An arc that revised a domain, with the revisions caused by the arcs it queued. */
interface ArcTreeNode {
  step: ArcTraceStep;
  children: ArcTreeNode[];
  entries?: QueueEntry[]; // built the first time the row is expanded
}

/** One arc a revision added to the queue, and what happened when it was checked. */
interface QueueEntry {
  arc: ArcPair;
  status: 'revised' | 'unchanged' | 'not-checked';
  node?: ArcTreeNode;
}

/** One AC-3 run: preprocessing, or the inference after one assignment. */
interface ArcRunView {
  runId: number;
  initial: boolean;
  assignment: SearchTraceStep | null;
  state: 'active' | 'failed' | 'solution' | 'neutral';
  roots: ArcTreeNode[];
  childRuns: ArcRunView[];
  parent: ArcRunView | null;
  queueSize: number;
  unchangedRoots: ArcPair[];
  stopped: boolean;
  contradiction: ArcTraceStep | null; // the revision that emptied a domain, if any
  arcChecks: number;
  revisions: number;
}

/** Only the newest rows of the live step log are drawn, so long solves don't freeze the page. */
const STEP_LOG_LIMIT = 200;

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
  private readonly changeDetector = inject(ChangeDetectorRef);
  private routeSubscription?: Subscription;
  private operationSubscription?: Subscription;
  private playbackTimer?: number;
  // Keys of the expanded log rows: 'run-<id>', 'run-unchanged-<id>' or an arc step id.
  // Rows are collapsed by default and only expanded rows are drawn.
  private readonly expanded = new Set<string>();
  private runById = new Map<number, ArcRunView>();
  private arcNodeById = new Map<string, ArcTreeNode>();
  private runSummaries: ArcRunSummary[] = [];
  revealedArcId: string | null = null; // arc row highlighted by "failed here"
  private moveCheckSequence = 0;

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
  // Solution of the generated puzzle (null for custom boards or the preview board,
  // where moves are only checked against the Sudoku rules).
  solutionBoard: number[][] | null = null;
  undoStack: number[][][] = [];
  liveCheck = true;
  isInputLocked = false;
  isBusy = false;
  errorMessage = '';
  statusMessage = '';
  solveTimeMs: number | null = null;
  solvable: boolean | null = null;
  playbackEvents: SolveTraceEvent[] = [];
  playbackBoard = this.copyBoard(PREVIEW_BOARD);
  playbackStart = this.copyBoard(PREVIEW_BOARD);
  finalSolutionBoard: number[][] | null = null;
  treeRuns: ArcRunView[] = [];
  treeLoaded = false;
  treeSolved: boolean | null = null;
  activeTreeRunId: number | null = null;
  currentStepIndex = 0;
  isPlaying = false;
  playbackSpeed = '2x';
  currentArcId: string | null = null;
  private fullTrace: SolveTraceEvent[] = [];

  ngOnInit(): void {
    this.routeSubscription = this.route.data.subscribe((data) => {
      this.mode = data['mode'] as Mode;
      this.stopPlayback();
      this.prepareMode();
    });
  }

  ngOnDestroy(): void {
    this.routeSubscription?.unsubscribe();
    this.operationSubscription?.unsubscribe();
    this.stopPlayback();
  }

  get modeTitle(): string {
    if (this.mode === 'custom') return 'CUSTOM INPUT';
    if (this.mode === 'play') return 'INTERACTIVE PLAY';
    return 'AI AUTO-SOLVE';
  }

  get filledCells(): number {
    let count = 0;
    const displayBoard = this.mode !== 'play' && this.treeLoaded ? this.playbackBoard : this.board;
    for (const row of displayBoard) {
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
    if (this.playbackEvents.length === 0) return 0;
    return Math.ceil((this.currentStepIndex / this.playbackEvents.length) * 9);
  }

  get selectedValue(): number {
    return this.board[this.selectedCell[0]][this.selectedCell[1]];
  }

  get visibleEvents(): SolveTraceEvent[] {
    const start = Math.max(0, this.currentStepIndex - STEP_LOG_LIMIT);
    return this.playbackEvents.slice(start, this.currentStepIndex);
  }

  get activeRunId(): number | null { return this.activeTreeRunId; }

  get digitCounts(): number[] {
    const counts = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
    const displayBoard = this.mode !== 'play' && this.treeLoaded ? this.playbackBoard : this.board;
    for (const row of displayBoard) {
      for (const value of row) {
        if (value > 0 && value <= 9) counts[value] += 1;
      }
    }
    return counts;
  }

  prepareMode(): void {
    this.operationSubscription?.unsubscribe();
    this.operationSubscription = undefined;
    this.stopPlayback();
    this.moveCheckSequence += 1;
    this.clearMessages();
    this.solveTimeMs = null;
    this.solvable = null;
    this.playbackEvents = [];
    this.fullTrace = [];
    this.finalSolutionBoard = null;
    this.treeLoaded = false;
    this.treeRuns = [];
    this.treeSolved = null;
    this.activeTreeRunId = null;
    this.currentArcId = null;
    this.expanded.clear();
    this.runById.clear();
    this.runSummaries = [];
    this.currentStepIndex = 0;
    this.undoStack = [];
    this.isInputLocked = false;
    this.conflictCells = [];
    this.solutionBoard = null;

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
    this.stopPlayback();
    this.moveCheckSequence += 1;
    this.resetTreeData();
    this.currentStepIndex = 0;
    this.solveTimeMs = null;
    this.solvable = null;
    this.isBusy = true;
    this.errorMessage = '';
    this.statusMessage = 'Generating puzzle…';
    this.operationSubscription = this.api.generateBoard(this.difficulty).subscribe({
      next: (result) => {
        this.startingBoard = this.copyBoard(result.board);
        this.solutionBoard = this.copyBoard(result.solution);
        this.setBoard(result.board);
        this.playbackStart = this.copyBoard(result.board);
        this.playbackBoard = this.copyBoard(result.board);
        this.resetTreeData();
        this.currentStepIndex = 0;
        this.undoStack = [];
        this.solveTimeMs = null;
        this.solvable = null;
        this.conflictCells = [];
        this.isInputLocked = false;
        this.statusMessage = `${this.difficulty.toUpperCase()} PUZZLE LOADED`;
        this.isBusy = false;
        this.changeDetector.markForCheck();
      },
      error: () => {
        this.errorMessage = 'Could not connect to the backend to generate a puzzle.';
        this.isBusy = false;
        this.changeDetector.markForCheck();
      }
    });
  }

  clearBoard(): void {
    this.stopPlayback();
    this.moveCheckSequence += 1;
    this.startingBoard = this.emptyBoard();
    this.solutionBoard = null;
    this.setBoard(this.startingBoard);
    this.playbackStart = this.copyBoard(this.board);
    this.playbackBoard = this.copyBoard(this.board);
    this.resetTreeData();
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
    this.moveCheckSequence += 1;
    this.errorMessage = '';
    this.stopPlayback();
    this.resetTreeData();
    this.currentStepIndex = 0;
    this.solveTimeMs = null;
    this.solvable = null;
    this.statusMessage = 'Solving puzzle…';
    const inputBoard = this.copyBoard(this.board);
    this.startingBoard = this.copyBoard(inputBoard);
    this.playbackStart = this.copyBoard(inputBoard);

    if (this.mode !== 'custom') {
      this.runSolve(inputBoard, false);
      return;
    }

    // Custom boards are typed by the user, so check them with backtracking first:
    // tell the user if there is no solution, or more than one.
    this.statusMessage = 'Checking board…';
    this.operationSubscription = this.api.validateComplete(inputBoard).subscribe({
      next: (check) => {
        if (!check.valid || !check.solvable) {
          this.errorMessage = `UNSOLVABLE BOARD — ${check.message.toUpperCase()}`;
          this.statusMessage = 'Fix the board and try again';
          this.isBusy = false;
          this.changeDetector.markForCheck();
          return;
        }
        this.runSolve(inputBoard, !check.unique);
      },
      error: () => {
        this.errorMessage = 'Could not connect to the backend to check this board.';
        this.isBusy = false;
        this.changeDetector.markForCheck();
      }
    });
  }

  /** Ask the AC solver for a solution and load the playback and the AC log. */
  private runSolve(inputBoard: number[][], multipleSolutions: boolean): void {
    // Shown next to the result when the board has more than one solution.
    const note = multipleSolutions ? ' · MORE THAN ONE SOLUTION EXISTS, SHOWING ONE' : '';
    this.statusMessage = 'Solving puzzle…';
    this.operationSubscription = this.api.solve(inputBoard).subscribe({
      next: (result) => {
        this.solveTimeMs = result.timeMs;
        this.solvable = result.solved;
        this.fullTrace = result.trace;
        this.runSummaries = result.runs;
        // Playback focuses on visible board changes and search decisions.
        // The complete domain-revision trace remains available in the tree.
        this.playbackEvents = result.trace.filter((event) =>
          !!event.search || !!event.arc?.contradiction ||
          // Every arc event is a revision; one left with a single value places a number.
          (!!event.arc && event.arc.domain_after.length === 1)
        );
        this.finalSolutionBoard = this.copyBoard(result.board);
        this.treeLoaded = true;
        this.treeSolved = result.solved;
        this.currentStepIndex = 0;
        this.playbackBoard = this.copyBoard(inputBoard);
        this.fixedCells = this.createFixedCells(inputBoard);
        this.rebuildTreeState();

        if (!result.solved) {
          this.errorMessage = 'UNSOLVABLE BOARD — NO VALID SOLUTION';
          this.statusMessage = 'Solver could not complete this puzzle';
        } else if (this.playbackEvents.length === 0) {
          this.playbackBoard = this.copyBoard(result.board);
          this.statusMessage = 'BOARD SOLVED · no search playback steps returned' + note;
        } else {
          this.statusMessage = 'SOLUTION READY · playback started' + note;
        }
        this.isBusy = false;
        this.updatePlaybackCursor(0);
        if (this.playbackEvents.length > 0) this.startPlaybackTimer();
        this.changeDetector.markForCheck();
      },
      error: () => {
        this.errorMessage = 'Could not connect to the backend to solve this board.';
        this.isBusy = false;
        this.changeDetector.markForCheck();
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

    const checkSequence = ++this.moveCheckSequence;
    this.api.checkMove(this.copyBoard(this.board), row, col, value).subscribe({
      next: (result) => {
        if (checkSequence !== this.moveCheckSequence) return;
        if (!result.valid) {
          this.conflictCells = result.conflicts;
          if (!this.conflictCells.some(([r, c]) => r === row && c === col)) {
            this.conflictCells.push([row, col]);
          }
          this.errorMessage = this.mode === 'play'
            ? 'CONFLICT DETECTED — UNDO STEP TO CONTINUE'
            : 'CONFLICT DETECTED — CORRECT OR UNDO THIS ENTRY';
          this.isInputLocked = this.mode === 'play';
        } else if (this.isWrongForSolution(row, col, value)) {
          // No rule is broken yet, but the number differs from the puzzle's
          // unique solution, so the board can no longer be completed.
          this.conflictCells = [[row, col]];
          this.errorMessage = 'WRONG NUMBER — DOES NOT MATCH THE SOLUTION · UNDO STEP TO CONTINUE';
          this.isInputLocked = true;
        } else {
          this.statusMessage = 'MOVE VERIFIED';
        }
        this.changeDetector.markForCheck();
      },
      error: () => {
        if (checkSequence !== this.moveCheckSequence) return;
        this.errorMessage = 'Could not connect to check this move; the entry was kept locally.';
        this.statusMessage = 'API CHECK UNAVAILABLE';
        this.changeDetector.markForCheck();
      }
    });
  }

  /** Play mode with a generated puzzle: is this value different from the solution? */
  private isWrongForSolution(row: number, col: number, value: number): boolean {
    return this.mode === 'play' && this.solutionBoard !== null
      && this.solutionBoard[row][col] !== value;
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
    this.moveCheckSequence += 1;
    // Restore only the values. setBoard() would recompute the fixed cells and
    // turn the player's earlier entries into givens.
    this.board = this.copyBoard(previousBoard);
    this.conflictCells = [];
    this.isInputLocked = false;
    this.errorMessage = '';
    this.statusMessage = 'LAST MOVE UNDONE';
  }

  submitCompleteBoard(): void {
    this.isBusy = true;
    this.errorMessage = '';
    this.operationSubscription = this.api.validateComplete(this.copyBoard(this.board)).subscribe({
      next: (result) => {
        this.statusMessage = result.valid && result.solvable
          ? 'BOARD VALID · RUN COMPLETE'
          : 'BOARD INVALID · CHECK THE COMPLETED GRID';
        if (!result.valid || !result.solvable) {
          this.errorMessage = result.message || 'BOARD VALIDATION FAILED';
        }
        this.isBusy = false;
        this.changeDetector.markForCheck();
      },
      error: () => {
        this.errorMessage = 'Could not connect to the backend to validate this board.';
        this.isBusy = false;
        this.changeDetector.markForCheck();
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
    const event = this.playbackEvents[this.currentStepIndex - 1];
    if (event?.search?.action === 'assign') {
      return event.search.cell[0] === row && event.search.cell[1] === col;
    }
    return !!event?.arc && event.arc.domain_after.length === 1
      && event.arc.xi[0] === row && event.arc.xi[1] === col;
  }

  isBacktrackCell(row: number, col: number): boolean {
    const search = this.playbackEvents[this.currentStepIndex - 1]?.search;
    return search?.action === 'backtrack'
      && search.cell[0] === row && search.cell[1] === col;
  }

  cellValue(row: number, col: number): number {
    return this.mode !== 'play' && this.treeLoaded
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
    } else if (this.currentStepIndex < this.playbackEvents.length) {
      this.isPlaying = true;
      this.startPlaybackTimer();
    }
  }

  stepForward(): void {
    if (this.currentStepIndex >= this.playbackEvents.length) {
      this.stopPlayback();
      return;
    }
    this.currentStepIndex += 1;
    this.applySteps(this.currentStepIndex);
    this.updatePlaybackCursor(this.currentStepIndex);
    if (this.currentStepIndex >= this.playbackEvents.length) this.stopPlayback();
    this.changeDetector.markForCheck();
  }

  stepBack(): void {
    this.stopPlayback();
    if (this.currentStepIndex > 0) this.currentStepIndex -= 1;
    this.applySteps(this.currentStepIndex);
    this.updatePlaybackCursor(this.currentStepIndex);
    this.changeDetector.markForCheck();
  }

  resetPlayback(): void {
    this.stopPlayback();
    this.currentStepIndex = 0;
    this.playbackBoard = this.copyBoard(this.playbackStart);
    this.updatePlaybackCursor(0);
    this.changeDetector.markForCheck();
  }

  seekPlayback(event: Event): void {
    this.stopPlayback();
    this.currentStepIndex = Math.max(0, Math.min(
      this.playbackEvents.length,
      Number((event.target as HTMLInputElement).value)
    ));
    this.applySteps(this.currentStepIndex);
    this.updatePlaybackCursor(this.currentStepIndex);
    this.changeDetector.markForCheck();
  }

  private startPlaybackTimer(): void {
    this.stopPlayback();
    if (this.playbackSpeed === 'Instant') {
      this.currentStepIndex = this.playbackEvents.length;
      this.applySteps(this.currentStepIndex);
      this.updatePlaybackCursor(this.currentStepIndex);
      this.stopPlayback();
      this.changeDetector.markForCheck();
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
    let board = this.copyBoard(this.playbackStart);
    const branchSnapshots: { runId: number; board: number[][] }[] = [];

    for (let index = 0; index < count; index += 1) {
      const event = this.playbackEvents[index];
      const search = event.search;
      if (search) {
        const runId = search.run_id ?? event.run_id;
        if (search.action === 'assign') {
          if (runId !== null) branchSnapshots.push({ runId, board: this.copyBoard(board) });
          board[search.cell[0]][search.cell[1]] = search.value;
        } else if (runId !== null) {
          const snapshotIndex = branchSnapshots.findIndex((snapshot) => snapshot.runId === runId);
          if (snapshotIndex >= 0) {
            board = branchSnapshots[snapshotIndex].board;
            branchSnapshots.splice(snapshotIndex);
          }
        }
      } else if (event.arc && event.arc.domain_after.length === 1) {
        board[event.arc.xi[0]][event.arc.xi[1]] = event.arc.domain_after[0];
      }
    }

    if (count === this.playbackEvents.length && this.treeSolved && this.finalSolutionBoard) {
      board = this.copyBoard(this.finalSolutionBoard);
    }
    this.playbackBoard = board;
  }

  private resetTreeData(): void {
    this.playbackEvents = [];
    this.fullTrace = [];
    this.finalSolutionBoard = null;
    this.treeRuns = [];
    this.treeLoaded = false;
    this.treeSolved = null;
    this.activeTreeRunId = null;
    this.currentArcId = null;
    this.expanded.clear();
    this.runById.clear();
    this.runSummaries = [];
  }

  private rebuildTreeState(): void {
    if (!this.treeLoaded) {
      this.treeRuns = [];
      this.activeTreeRunId = null;
      return;
    }

    const initialRunId = this.runSummaries[0]?.run_id ?? 1;
    const newRun = (runId: number, initial: boolean): ArcRunView => ({
      runId,
      initial,
      assignment: null,
      state: initial ? 'active' : 'neutral',
      roots: [],
      childRuns: [],
      parent: null,
      queueSize: 0,
      unchangedRoots: [],
      stopped: false,
      contradiction: null,
      arcChecks: 0,
      revisions: 0
    });
    const initialRun = newRun(initialRunId, true);
    const runById = new Map<number, ArcRunView>([[initialRunId, initialRun]]);
    const arcByRun = new Map<number, Map<string, ArcTreeNode>>();
    const nodeById = new Map<string, ArcTreeNode>();
    const assignmentStack: ArcRunView[] = [];
    const ensureRun = (runId: number | null): ArcRunView => {
      const id = runId ?? initialRunId;
      const existing = runById.get(id);
      if (existing) return existing;
      const run = newRun(id, false);
      runById.set(id, run);
      return run;
    };

    for (const event of this.fullTrace) {
      if (event.type === 'assign' && event.search) {
        const run = ensureRun(event.run_id);
        run.assignment = event.search;
        run.state = 'active';
        const parent = assignmentStack[assignmentStack.length - 1] ?? initialRun;
        run.parent = parent;
        parent.childRuns.push(run);
        assignmentStack.push(run);
      } else if (event.type === 'arc_check' && event.arc) {
        const arc = event.arc;
        const run = ensureRun(event.run_id);
        // This revision, plus the arcs it queued that were checked with no change.
        run.revisions += 1;
        run.arcChecks += 1 + arc.unchanged.length;
        if (arc.contradiction) run.contradiction = arc;
        const node: ArcTreeNode = { step: arc, children: [] };
        nodeById.set(arc.id, node);
        let runNodes = arcByRun.get(run.runId);
        if (!runNodes) {
          runNodes = new Map<string, ArcTreeNode>();
          arcByRun.set(run.runId, runNodes);
        }
        const parentNode = arc.parent_step_id
          ? runNodes.get(arc.parent_step_id)
          : undefined;
        if (parentNode) parentNode.children.push(node);
        else run.roots.push(node);
        runNodes.set(arc.id, node);
        run.state = 'active';
      } else if (event.type === 'backtrack' && event.search) {
        const failedRun = ensureRun(event.run_id);
        failedRun.state = 'failed';
        const stackIndex = assignmentStack.findIndex((run) => run.runId === failedRun.runId);
        if (stackIndex >= 0) assignmentStack.splice(stackIndex, 1);
      }
    }

    // Starting-queue arcs that changed nothing come from the per-run summaries.
    for (const summary of this.runSummaries) {
      const run = ensureRun(summary.run_id);
      run.queueSize = summary.queue_size;
      run.unchangedRoots = summary.unchanged;
      run.stopped = summary.stopped;
      run.arcChecks += summary.unchanged.length;
    }

    if (this.treeSolved) {
      initialRun.state = 'solution';
      for (const run of assignmentStack) run.state = 'solution';
    } else {
      initialRun.state = 'failed';
    }

    this.runById = runById;
    this.arcNodeById = nodeById;
    this.revealedArcId = null;
    this.treeRuns = [initialRun];
    this.expanded.clear();
    this.expanded.add(`run-${initialRun.runId}`); // show the first level; the rest on click
    this.activeTreeRunId = initialRun.runId;
    this.currentArcId = null;
  }

  isExpanded(key: string): boolean {
    return this.expanded.has(key);
  }

  toggleExpanded(key: string): void {
    if (this.expanded.has(key)) this.expanded.delete(key);
    else this.expanded.add(key);
  }

  collapseAll(): void {
    this.expanded.clear();
    if (this.treeRuns[0]) this.expanded.add(`run-${this.treeRuns[0].runId}`);
  }

  /**
   * Every arc a revision added to the queue, and what happened when it was checked:
   * revised (it changed a domain too, so it can be expanded), checked with no change,
   * or never checked because a contradiction ended the run first.
   */
  queueEntries(node: ArcTreeNode): QueueEntry[] {
    if (node.entries) return node.entries;

    const childByArc = new Map<string, ArcTreeNode>();
    for (const child of node.children) {
      childByArc.set(this.arcKey([child.step.xi, child.step.xj]), child);
    }
    const unchanged = new Set<string>();
    for (const arc of node.step.unchanged) unchanged.add(this.arcKey(arc));

    const entries: QueueEntry[] = [];
    for (const arc of node.step.queue_added) {
      const key = this.arcKey(arc);
      const child = childByArc.get(key);
      if (child) entries.push({ arc, status: 'revised', node: child });
      else if (unchanged.has(key)) entries.push({ arc, status: 'unchanged' });
      else entries.push({ arc, status: 'not-checked' });
    }
    node.entries = entries;
    return entries;
  }

  private arcKey(arc: ArcPair): string {
    return `${arc[0][0]},${arc[0][1]}-${arc[1][0]},${arc[1][1]}`;
  }

  private updatePlaybackCursor(index: number): void {
    const event = index > 0 ? this.playbackEvents[index - 1] : undefined;
    this.currentArcId = event?.arc?.id ?? null;
    this.activeTreeRunId = event?.run_id ?? this.treeRuns[0]?.runId ?? null;
    this.changeDetector.markForCheck();
  }

  formatCell(cell: [number, number]): string {
    return `R${cell[0] + 1}C${cell[1] + 1}`;
  }

  formatDomain(domain: number[]): string {
    return `{${domain.join(', ')}}`;
  }

  formatArc(arc: ArcPair): string {
    return `${this.formatCell(arc[0])} → ${this.formatCell(arc[1])}`;
  }

  /** Why a run failed, shown on its row; empty if it did not fail. */
  failReason(run: ArcRunView): string {
    const step = run.contradiction;
    if (step) {
      return `stopped: ${this.formatCell(step.xi)} ran out of values `
        + `(arc ${this.formatCell(step.xi)} → ${this.formatCell(step.xj)})`;
    }
    if (run.state === 'failed') {
      // Its own AC-3 found no contradiction, so every guess made below it failed.
      return run.childRuns.length ? 'every guess below it failed' : 'no solution';
    }
    return '';
  }

  /** Open every run and arc row on the way to this arc, then scroll to it. */
  revealArc(step: ArcTraceStep): void {
    let run = this.runById.get(step.run_id) ?? null;
    while (run) {
      this.expanded.add(`run-${run.runId}`);
      run = run.parent;
    }
    let parentId = step.parent_step_id;
    while (parentId) {
      this.expanded.add(parentId);
      parentId = this.arcNodeById.get(parentId)?.step.parent_step_id ?? null;
    }
    this.revealedArcId = step.id;
    this.changeDetector.detectChanges(); // draw the opened rows before scrolling
    document.getElementById(`arc-${step.id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  // ---------- Live step log labels ----------
  // An arc step in the playback means AC-3 left a cell with one value (it is placed),
  // or emptied a domain (dead end). Search steps are a guess or its undo.

  stepBadge(event: SolveTraceEvent): string {
    if (event.search) return event.search.action === 'assign' ? 'ASSIGN' : 'BACKTRACK';
    return event.arc?.contradiction ? 'DEAD END' : 'AC-3';
  }

  stepTarget(event: SolveTraceEvent): string {
    if (event.search) {
      const sign = event.search.action === 'assign' ? '=' : '≠';
      return `${this.formatCell(event.search.cell)} ${sign} ${event.search.value}`;
    }
    if (!event.arc) return '';
    const cell = this.formatCell(event.arc.xi);
    return event.arc.contradiction ? `${cell} = { }` : `${cell} = ${event.arc.domain_after[0]}`;
  }

  stepDetail(event: SolveTraceEvent): string {
    if (event.search) return event.search.action === 'assign' ? 'guess' : 'undo';
    return event.arc ? `arc → ${this.formatCell(event.arc.xj)}` : '';
  }

  runTitle(run: ArcRunView): string {
    if (run.initial) return 'INITIAL AC-3 (PREPROCESSING)';
    const step = run.assignment;
    return step
      ? `TRY ${this.formatCell(step.cell)} = ${step.value} → AC-3 INFERENCE`
      : `AC-3 RUN ${run.runId}`;
  }

  /** Expand every run on the way to the run playback is in, then scroll to it. */
  centerOnActiveRun(): void {
    if (this.activeTreeRunId === null) return;
    let run = this.runById.get(this.activeTreeRunId) ?? null;
    while (run) {
      this.expanded.add(`run-${run.runId}`);
      run = run.parent;
    }
    this.changeDetector.detectChanges(); // draw the newly expanded rows before scrolling
    document.querySelector(`[data-run-id="${this.activeTreeRunId}"]`)
      ?.scrollIntoView({ behavior: 'smooth', block: 'center' });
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
