import { Component } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

@Component({
  selector: 'app-root',
  imports: [RouterLink, RouterLinkActive, RouterOutlet],
  template: `
    <main class="app-shell">
      <header class="pixel-header">
        <a class="pixel-ribbon" routerLink="/solve" aria-label="Pixel Sudoku AI home">
          <span class="ribbon-tail left-tail"></span>
          <span class="ribbon-title">PIXEL SUDOKU AI</span>
          <span class="ribbon-tail right-tail"></span>
        </a>
        <nav class="mode-tabs" aria-label="Game mode">
          <a routerLink="/solve" routerLinkActive="active" [routerLinkActiveOptions]="{ exact: true }">
            MODE 1: AI SOLVE
          </a>
          <a routerLink="/custom" routerLinkActive="active">
            MODE 2: CUSTOM BOARD
          </a>
          <a routerLink="/play" routerLinkActive="active">
            MODE 3: PLAY
          </a>
        </nav>
      </header>

      <router-outlet />

      <footer class="footer-line">
        <span>PIXEL SUDOKU AI <b>·</b> PUZZLE QUEST</span>
        <span>FASTAPI LINK <b>·</b> LOCAL NODE</span>
      </footer>
    </main>
  `,
  styles: [`
    :host { display: block; min-height: 100vh; image-rendering: pixelated; }
    .app-shell { min-height: 100vh; padding: 10px 18px 12px; }
    .pixel-header { display: flex; flex-direction: column; align-items: center; padding: 3px 0 0; }
    .pixel-ribbon { position: relative; z-index: 0; display: flex; align-items: center; justify-content: center; min-width: min(420px, 82vw); min-height: 61px; margin: 0 auto 13px; padding: 5px 24px; color: #fff; background: #f6c344; border: 3px solid #0d0e15; box-shadow: inset 0 3px 0 #fce08b, inset 0 -4px 0 #b5841b, 4px 4px 0 #0d0e15; text-decoration: none; }
    .ribbon-title { position: relative; z-index: 1; white-space: nowrap; font: 16px var(--pixel); letter-spacing: -.04em; -webkit-text-stroke: 1px #0d0e15; text-shadow: 3px 3px 0 #0d0e15; }
    .ribbon-tail { position: absolute; z-index: -1; top: 12px; width: 31px; height: 40px; background: #9e681e; border: 3px solid #0d0e15; box-shadow: inset 0 3px 0 #c58a2e; }
    .left-tail { left: -27px; clip-path: polygon(0 0, 100% 0, 100% 70%, 58% 70%, 58% 100%, 0 100%, 18% 70%, 0 70%); }
    .right-tail { right: -27px; clip-path: polygon(0 0, 100% 0, 82% 70%, 100% 70%, 100% 100%, 42% 100%, 42% 70%, 0 70%); }
    .mode-tabs { display: flex; align-items: end; justify-content: center; gap: 5px; }
    .mode-tabs a { position: relative; display: block; padding: 8px 10px 7px; color: #12131a; border: 3px solid #0d0e15; border-bottom: 0; text-decoration: none; font: 7px var(--pixel); white-space: nowrap; box-shadow: inset 2px 2px 0 #ffffff55; }
    .mode-tabs a:nth-child(1) { background: #42a864; box-shadow: inset 2px 2px 0 #6cd48e, inset -2px 0 #276e3f; }
    .mode-tabs a:nth-child(2) { background: #f5c443; box-shadow: inset 2px 2px 0 #fce28b, inset -2px 0 #b5841b; }
    .mode-tabs a:nth-child(3) { background: #3a82ce; box-shadow: inset 2px 2px 0 #6bb0f5, inset -2px 0 #235287; }
    .mode-tabs a.active { transform: translateY(2px); padding-bottom: 9px; filter: brightness(1.1); }
    .mode-tabs a:hover { filter: brightness(1.14); }
    .footer-line { max-width: 1360px; display: flex; justify-content: space-between; margin: 13px auto 0; padding: 7px 2px 0; color: #827764; border-top: 2px solid #0d0e15; font: 11px var(--terminal); }
    .footer-line b { color: #b5841b; margin: 0 5px; }
    @media (max-width: 760px) {
      .app-shell { padding: 8px 10px 12px; }
      .pixel-ribbon { min-width: min(370px, 78vw); min-height: 54px; }
      .ribbon-title { font-size: 12px; }
      .mode-tabs { width: 100%; gap: 3px; }
      .mode-tabs a { flex: 1; text-align: center; padding: 8px 4px 7px; font-size: 6px; }
      .footer-line { font-size: 9px; }
    }
  `]
})
export class App {}
