'use client';

import { useCallback, useEffect, useState } from 'react';
import { useTheme } from 'next-themes';
import { ConnectionState } from 'livekit-client';
import { motion } from 'motion/react';
import { useAgent, useSessionContext } from '@livekit/components-react';
import type { AppConfig } from '@/app-config';
import { CallEndedView } from '@/components/app/call-ended-view';
import { MicBlockedView } from '@/components/app/mic-blocked-view';
import { type SaathiPhase, SaathiSessionView } from '@/components/app/saathi-session-view';
import { WelcomeView } from '@/components/app/welcome-view';
import { useMicPermission } from '@/hooks/useMicPermission';

const MotionWelcomeView = motion.create(WelcomeView);
const MotionSessionView = motion.create(SaathiSessionView);
const MotionCallEndedView = motion.create(CallEndedView);
const MotionMicBlockedView = motion.create(MicBlockedView);

const VIEW_MOTION_PROPS = {
  variants: {
    visible: { opacity: 1 },
    hidden: { opacity: 0 },
  },
  initial: 'hidden',
  animate: 'visible',
  exit: 'hidden',
  transition: { duration: 0.4, ease: 'linear' },
} as const;

interface ViewControllerProps {
  appConfig: AppConfig;
}

/** Maps the raw LiveKit agent SDK state onto one of Saathi's four in-call phases. */
function toSaathiPhase(agentState: string): SaathiPhase {
  switch (agentState) {
    case 'listening':
      return 'listening';
    case 'thinking':
      return 'thinking';
    case 'speaking':
      return 'speaking';
    default:
      // connecting / pre-connect-buffering / initializing / idle
      return 'connecting';
  }
}

export function ViewController({ appConfig }: ViewControllerProps) {
  const session = useSessionContext();
  const { state: agentState } = useAgent();
  const micPermission = useMicPermission();
  const { resolvedTheme } = useTheme();
  const [hasStartedOnce, setHasStartedOnce] = useState(false);
  const [isStarting, setIsStarting] = useState(false);

  useEffect(() => {
    if (session.connectionState !== ConnectionState.Disconnected) {
      setHasStartedOnce(true);
      setIsStarting(false);
    }
  }, [session.connectionState]);

  const handleStart = useCallback(() => {
    setIsStarting(true);
    session.start().catch(() => {
      // Errors (e.g. mic permission denied) are surfaced via useMicPermission;
      // just stop showing the "starting" state here.
      setIsStarting(false);
    });
  }, [session]);

  const audioVisualizerColor =
    resolvedTheme === 'dark' ? appConfig.audioVisualizerColorDark : appConfig.audioVisualizerColor;

  if (micPermission.isBlocked) {
    return (
      <MotionMicBlockedView
        key="mic-blocked"
        {...VIEW_MOTION_PROPS}
        status={micPermission.status}
        onRetry={() => {
          micPermission.reset();
          handleStart();
        }}
      />
    );
  }

  const isConnectingUi = isStarting || session.connectionState === ConnectionState.Connecting;

  if (
    !hasStartedOnce &&
    session.connectionState === ConnectionState.Disconnected &&
    !isConnectingUi
  ) {
    return (
      <MotionWelcomeView
        key="welcome"
        {...VIEW_MOTION_PROPS}
        startButtonText={appConfig.startButtonText}
        onStartCall={handleStart}
      />
    );
  }

  if (session.isConnected) {
    return (
      <MotionSessionView
        key="session-view"
        {...VIEW_MOTION_PROPS}
        phase={toSaathiPhase(agentState)}
        audioVisualizerColor={audioVisualizerColor}
      />
    );
  }

  if (isConnectingUi) {
    return (
      <MotionSessionView
        key="session-view-connecting"
        {...VIEW_MOTION_PROPS}
        phase="connecting"
        audioVisualizerColor={audioVisualizerColor}
      />
    );
  }

  // Disconnected, but we've had a call before -> show the "call ended" state.
  return <MotionCallEndedView key="ended" {...VIEW_MOTION_PROPS} onStartAgain={handleStart} />;
}
