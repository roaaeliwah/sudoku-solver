import { Routes } from '@angular/router';
import { Workspace } from './workspace/workspace';

export const routes: Routes = [
  { path: 'solve', component: Workspace, data: { mode: 'auto' } },
  { path: 'custom', component: Workspace, data: { mode: 'custom' } },
  { path: 'play', component: Workspace, data: { mode: 'play' } },
  { path: '', redirectTo: 'solve', pathMatch: 'full' },
  { path: '**', redirectTo: 'solve' }
];
