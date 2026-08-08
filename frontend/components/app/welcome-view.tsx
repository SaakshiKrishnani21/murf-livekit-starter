'use client';

import { Button } from '@/components/ui/button';

interface WelcomeViewProps {
  startButtonText: string;
  onStartCall: () => void;
}

const learningAreas = [
  {
    icon: '📖',
    title: 'Reading & Learning',
    description: 'Improve comprehension and discover new ideas.',
  },
  {
    icon: '✍️',
    title: 'Writing & Grammar',
    description: 'Build stronger writing and language skills.',
  },
  {
    icon: '🗣️',
    title: 'Speaking & Communication',
    description: 'Practice speaking through natural conversation.',
  },
];

export const WelcomeView = ({
  startButtonText,
  onStartCall,
}: React.ComponentProps<'div'> & WelcomeViewProps) => {
  return (
    <div className="saathi-page">
      {/* Background decoration */}
      <div className="saathi-bg-shape saathi-bg-shape-one" />
      <div className="saathi-bg-shape saathi-bg-shape-two" />

      {/* Header */}
      <header className="saathi-header">
        <div className="saathi-brand">
          <div className="saathi-logo">📚</div>

          <div>
            <div className="saathi-brand-name">SAATHI</div>
            <div className="saathi-brand-subtitle">
              Learning Companion
            </div>
          </div>
        </div>

        <div className="saathi-status">
          <span className="saathi-status-dot" />
          Ready to learn
        </div>
      </header>

      {/* Main content */}
      <main className="saathi-main">
        {/* Greeting */}
        <div className="saathi-welcome-badge">
          YOUR PERSONAL LEARNING COMPANION
        </div>

        <h1 className="saathi-title">
          Hi, I&apos;m <span>Saathi.</span>
        </h1>

        <p className="saathi-subtitle">
          Let&apos;s learn something new today.
        </p>

        <p className="saathi-description">
          Ask questions, practice communication, improve your writing,
          explore new ideas, and learn through friendly conversation.
        </p>

        {/* Educational illustration */}
        <div className="saathi-illustration">
          <div className="saathi-book">
            <div className="saathi-book-page saathi-book-page-left">
              <span className="saathi-line short" />
              <span className="saathi-line" />
              <span className="saathi-line" />
              <span className="saathi-line short" />
            </div>

            <div className="saathi-book-page saathi-book-page-right">
              <span className="saathi-line short" />
              <span className="saathi-line" />
              <span className="saathi-line" />
              <span className="saathi-line short" />
            </div>
          </div>

          <div className="saathi-illustration-star star-one">
            ✦
          </div>

          <div className="saathi-illustration-star star-two">
            ✦
          </div>

          <div className="saathi-illustration-bubble">
            💡
          </div>
        </div>

        {/* Main CTA */}
        <Button
          type="button"
          size="lg"
          onClick={onStartCall}
          className="saathi-start-button"
        >
          <span className="saathi-mic">●</span>
          <span>{startButtonText || 'Start Learning'}</span>
          <span className="saathi-arrow">→</span>
        </Button>

        {/* Prompt */}
        <p className="saathi-helper-text">
          Start a conversation and learn at your own pace.
        </p>

        {/* Learning areas */}
        <section className="saathi-learning-section">
          <div className="saathi-section-heading">
            <span>EXPLORE WITH SAATHI</span>
            <h2>What would you like to practice?</h2>
          </div>

          <div className="saathi-learning-grid">
            {learningAreas.map((area) => (
              <div
                key={area.title}
                className="saathi-learning-card"
              >
                <div className="saathi-card-icon">
                  {area.icon}
                </div>

                <div className="saathi-card-content">
                  <h3>{area.title}</h3>
                  <p>{area.description}</p>
                </div>

                <span className="saathi-card-arrow">→</span>
              </div>
            ))}
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="saathi-footer">
        <span>LEARN</span>
        <span>•</span>
        <span>PRACTICE</span>
        <span>•</span>
        <span>GROW</span>
      </footer>
    </div>
  );
};