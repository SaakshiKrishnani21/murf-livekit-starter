'use client';

import { useCallback, useEffect, useState } from 'react';
import { SessionEvent, useSessionContext } from '@livekit/components-react';

export type MicPermissionStatus = 'unknown' | 'granted' | 'blocked' | 'not-found';

interface UseMicPermissionReturn {
  /** Current best guess at microphone permission state. */
  status: MicPermissionStatus;
  /** True once we've seen a real error from the browser/session while trying to use the mic. */
  isBlocked: boolean;
  /** Clears the blocked state so the user can retry. */
  reset: () => void;
}

function classifyError(error: unknown): MicPermissionStatus {
  const name = (error as { name?: string } | undefined)?.name;
  const message = String((error as { message?: string } | undefined)?.message ?? error ?? '');

  if (name === 'NotAllowedError' || name === 'PermissionDeniedError' || /denied/i.test(message)) {
    return 'blocked';
  }
  if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
    return 'not-found';
  }
  // Any other getUserMedia failure (device busy, insecure context, etc.) - treat
  // like a blocked mic since the user can't proceed either way.
  return 'blocked';
}

/**
 * Surfaces microphone permission / device errors that occur while connecting
 * to or during a call, so the UI can show a clear explanation instead of
 * failing silently or leaving the agent stuck in a "connecting" state.
 */
export function useMicPermission(): UseMicPermissionReturn {
  const session = useSessionContext();
  const [status, setStatus] = useState<MicPermissionStatus>('unknown');

  useEffect(() => {
    // Best-effort proactive check, where supported (Chrome/Edge/Firefox).
    // Safari doesn't support the 'microphone' permission name, so this is
    // wrapped in a try/catch and treated as optional.
    let cancelled = false;

    async function checkExistingPermission() {
      try {
        const nav = navigator as Navigator & {
          permissions?: { query: (opts: { name: string }) => Promise<PermissionStatus> };
        };
        if (!nav.permissions?.query) return;

        const result = await nav.permissions.query({ name: 'microphone' });
        if (cancelled) return;

        if (result.state === 'denied') {
          setStatus('blocked');
        }

        result.onchange = () => {
          if (result.state === 'denied') {
            setStatus('blocked');
          } else if (result.state === 'granted') {
            setStatus('granted');
          }
        };
      } catch {
        // Permissions API not supported for 'microphone' — ignore, we still
        // catch real errors via the session emitter below.
      }
    }

    checkExistingPermission();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const emitter = session.internal.emitter;

    const handleMediaDevicesError = (error: Error) => {
      setStatus(classifyError(error));
    };

    emitter.on(SessionEvent.MediaDevicesError, handleMediaDevicesError);
    return () => {
      emitter.off(SessionEvent.MediaDevicesError, handleMediaDevicesError);
    };
  }, [session.internal.emitter]);

  const reset = useCallback(() => setStatus('unknown'), []);

  return {
    status,
    isBlocked: status === 'blocked' || status === 'not-found',
    reset,
  };
}
