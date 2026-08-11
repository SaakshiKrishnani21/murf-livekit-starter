export interface AppConfig {
  pageTitle: string;
  pageDescription: string;
  companyName: string;

  supportsChatInput: boolean;
  supportsVideoInput: boolean;
  supportsScreenShare: boolean;
  isPreConnectBufferEnabled: boolean;

  logo: string;
  startButtonText: string;
  accent?: string;
  logoDark?: string;
  accentDark?: string;

  audioVisualizerType?: 'bar' | 'wave' | 'grid' | 'radial' | 'aura';
  audioVisualizerColor?: `#${string}`;
  audioVisualizerColorDark?: `#${string}`;
  audioVisualizerColorShift?: number;
  audioVisualizerBarCount?: number;
  audioVisualizerGridRowCount?: number;
  audioVisualizerGridColumnCount?: number;
  audioVisualizerRadialBarCount?: number;
  audioVisualizerRadialRadius?: number;
  audioVisualizerWaveLineWidth?: number;

  // agent dispatch configuration
  agentName?: string;

  // LiveKit Cloud Sandbox configuration
  sandboxId?: string;
}

export const APP_CONFIG_DEFAULTS: AppConfig = {
  companyName: 'Saathi',
  pageTitle: 'Saathi — Your Learning Companion',
  pageDescription:
    'Saathi is a friendly voice companion that helps you practice reading, writing, and speaking through natural conversation.',

  // A simple, single-purpose voice companion: no chat text box, no camera,
  // no screen share. Talking is the whole interface.
  supportsChatInput: false,
  supportsVideoInput: false,
  supportsScreenShare: false,
  isPreConnectBufferEnabled: true,

  logo: '/saathi-logo.svg',
  accent: '#0069ca',
  logoDark: '/saathi-logo-dark.svg',
  accentDark: '#1e9cf0',
  startButtonText: 'Start Learning',

  // Calm, breathing "aura" visualizer — easier to read at a glance than
  // bars/grids for learners, and reads clearly as "listening" vs "speaking".
  audioVisualizerType: 'aura',
  audioVisualizerColor: '#0069ca',
  audioVisualizerColorDark: '#1e9cf0',
  audioVisualizerColorShift: 0.35,

  // agent dispatch configuration
  agentName: process.env.NEXT_PUBLIC_AGENT_NAME ?? undefined,

  // LiveKit Cloud Sandbox configuration
  sandboxId: undefined,
};
