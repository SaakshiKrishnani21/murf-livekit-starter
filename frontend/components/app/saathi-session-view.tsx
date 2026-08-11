'use client';

import { MicIcon, MicOffIcon, PhoneOffIcon } from 'lucide-react';
import { useSessionContext, useVoiceAssistant } from '@livekit/components-react';
import { AudioVisualizer } from '@/components/agents-ui/blocks/agent-session-view-01/components/audio-visualizer';
import { Toggle } from '@/components/ui/toggle';
import { useInputControls } from '@/hooks/agents-ui/use-agent-control-bar';

export type SaathiPhase = 'connecting' | 'listening' | 'thinking' | 'speaking';

interface SaathiSessionViewProps {
  phase: SaathiPhase;
  audioVisualizerColor?: `#${string}`;
}

const PHASE_COPY: Record<SaathiPhase, { title: string; caption: string }> = {
  connecting: {
    title: 'Connecting…',
    caption: 'Please wait while Saathi joins the call.',
  },
  listening: {
    title: 'Listening to you',
    caption: 'Go ahead — ask a question or read something aloud.',
  },
  thinking: {
    title: 'Saathi is thinking…',
    caption: 'Putting together the best answer for you.',
  },
  speaking: {
    title: 'Saathi is speaking',
    caption: 'Feel free to jump in any time.',
  },
};

export function SaathiSessionView({ phase, audioVisualizerColor }: SaathiSessionViewProps) {
  const session = useSessionContext();
  const { microphoneToggle } = useInputControls();
  const { audioTrack } = useVoiceAssistant();
  const { title, caption } = PHASE_COPY[phase];
  const isMicOn = microphoneToggle.enabled;

  return (
    <div className="saathi-call-page" role="status" aria-live="polite">
      <div className="saathi-bg-shape saathi-bg-shape-one" />
      <div className="saathi-bg-shape saathi-bg-shape-two" />

      <header className="saathi-call-header">
        <div className="saathi-brand saathi-brand-compact">
          <div className="saathi-logo saathi-logo-sm">📚</div>
          <div className="saathi-brand-name saathi-brand-name-sm">SAATHI</div>
        </div>

        <div className={`saathi-call-badge saathi-call-badge-${phase}`}>
          <span className="saathi-status-dot" />
          {title}
        </div>
      </header>

      <main className="saathi-call-main">
        <div className={`saathi-call-orb-wrap saathi-call-orb-wrap-${phase}`}>
          {phase === 'connecting' ? (
            <div className="saathi-call-spinner" aria-hidden="true" />
          ) : (
            <AudioVisualizer
              isChatOpen={false}
              audioVisualizerType="aura"
              audioVisualizerColor={audioVisualizerColor}
              className="saathi-call-visualizer"
              key={audioTrack?.publication?.trackSid}
            />
          )}
        </div>

        <h1 className="saathi-call-title">{title}</h1>
        <p className="saathi-call-caption">{caption}</p>
      </main>

      <footer className="saathi-call-controls">
        <Toggle
          size="lg"
          pressed={isMicOn}
          disabled={microphoneToggle.pending || phase === 'connecting'}
          onPressedChange={microphoneToggle.toggle}
          aria-label={isMicOn ? 'Mute microphone' : 'Unmute microphone'}
          className="saathi-mic-toggle"
        >
          {isMicOn ? <MicIcon size={22} /> : <MicOffIcon size={22} />}
          <span className="saathi-mic-toggle-label">{isMicOn ? 'Mic on' : 'Mic off'}</span>
        </Toggle>

        <button
          type="button"
          onClick={() => session.end()}
          className="saathi-end-call-button"
          aria-label="End call"
        >
          <PhoneOffIcon size={22} />
          <span>End call</span>
        </button>
      </footer>
    </div>
  );
}
