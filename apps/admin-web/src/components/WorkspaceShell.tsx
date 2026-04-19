import React from 'react';
import { DockviewReact, DockviewReadyEvent, IDockviewPanelProps } from 'dockview';
import 'dockview/dist/styles/dockview.css';

const DefaultPanel = (_props: IDockviewPanelProps) => (
  <div className="p-4 h-full overflow-auto" data-testid="workspace-panel">
    <p className="text-sm text-gray-400">Panel ready</p>
  </div>
);

const components = { default: DefaultPanel };

const WorkspaceShell: React.FC = () => {
  const onReady = (event: DockviewReadyEvent) => {
    event.api.addPanel({ id: 'overview', component: 'default', title: 'Overview' });
  };

  return (
    <div className="w-full h-full" data-testid="workspace-shell">
      <DockviewReact
        className="dockview-theme-abyss"
        onReady={onReady}
        components={components}
      />
    </div>
  );
};

export default WorkspaceShell;
