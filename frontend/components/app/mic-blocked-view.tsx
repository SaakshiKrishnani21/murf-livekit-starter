'use client';

import { Button } from '@/components/ui/button';
import type { MicPermissionStatus } from '@/hooks/useMicPermission';

interface MicBlockedViewProps {
  status: MicPermissionStatus;
  onRetry: () => void;
}

export function MicBlockedView({ status, onRetry }: MicBlockedViewProps) {
  const isNotFound = status === 'not-found';

  return (
    <div className="saathi-page saathi-mic-blocked">
      <div className="saathi-bg-shape saathi-bg-shape-one" />
      <div className="saathi-bg-shape saathi-bg-shape-two" />

      <main className="saathi-mic-blocked-card">
        <div className="saathi-mic-blocked-icon" aria-hidden="true">
          🎤
          <span className="saathi-mic-blocked-slash" />
        </div>

        <h1 className="saathi-mic-blocked-title">
          {isNotFound ? "Saathi can't find a microphone" : "Saathi can't hear you"}
        </h1>

        <p className="saathi-mic-blocked-description">
          {isNotFound
            ? 'No microphone was found on this device. Please connect a microphone and try again.'
            : 'Microphone access is blocked for this site, so Saathi cannot listen to you. Talking is how Saathi works, so this needs to be turned on first.'}
        </p>

        {!isNotFound && (
          <div className="saathi-mic-blocked-steps">
            <p className="saathi-mic-blocked-steps-title">How to turn it back on</p>
            <ol>
              <li>Look for the microphone or lock icon in your browser&apos;s address bar.</li>
              <li>Select it and change &quot;Microphone&quot; to &quot;Allow&quot;.</li>
              <li>Reload this page, then tap the button below.</li>
            </ol>
          </div>
        )}

        <Button type="button" size="lg" onClick={onRetry} className="saathi-start-button">
          <span>Try again</span>
        </Button>
      </main>
    </div>
  );
}
