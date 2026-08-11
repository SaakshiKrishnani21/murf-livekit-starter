'use client';

import { Button } from '@/components/ui/button';

interface CallEndedViewProps {
  onStartAgain: () => void;
}

export function CallEndedView({ onStartAgain }: CallEndedViewProps) {
  return (
    <div className="saathi-page saathi-ended-page">
      <div className="saathi-bg-shape saathi-bg-shape-one" />
      <div className="saathi-bg-shape saathi-bg-shape-two" />

      <main className="saathi-ended-card">
        <div className="saathi-ended-icon" aria-hidden="true">
          👋
        </div>

        <h1 className="saathi-ended-title">Call ended</h1>
        <p className="saathi-ended-description">
          Great work today. Come back any time to keep practicing with Saathi.
        </p>

        <Button type="button" size="lg" onClick={onStartAgain} className="saathi-start-button">
          <span className="saathi-mic">●</span>
          <span>Talk to Saathi again</span>
          <span className="saathi-arrow">→</span>
        </Button>
      </main>
    </div>
  );
}
