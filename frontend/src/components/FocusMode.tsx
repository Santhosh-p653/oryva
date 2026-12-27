"use client";

import { createContext, useContext, useEffect } from "react";

/** Lets a reading screen hide the app frame while the passage is on screen. */
export const FocusModeContext = createContext<((on: boolean) => void) | null>(null);

/** Turns focus mode on while `on` is true, and off again on unmount. A no-op outside AppShell. */
export function useFocusMode(on: boolean): void {
  const set = useContext(FocusModeContext);
  useEffect(() => {
    if (!set) return;
    set(on);
    return () => set(false);
  }, [set, on]);
}
