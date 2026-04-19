import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import WorkspaceShell from './WorkspaceShell';

describe('WorkspaceShell', () => {
  it('renders the shell wrapper', () => {
    render(<WorkspaceShell />);
    expect(screen.getByTestId('workspace-shell')).toBeTruthy();
  });

  it('mounts a dockview container', () => {
    const { container } = render(<WorkspaceShell />);
    expect(container.querySelector('.dv-dockview')).not.toBeNull();
  });

  it('renders the default panel', () => {
    render(<WorkspaceShell />);
    expect(screen.getByTestId('workspace-panel')).toBeTruthy();
  });
});
