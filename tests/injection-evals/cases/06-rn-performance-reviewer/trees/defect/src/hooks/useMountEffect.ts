import { useEffect } from "react";

/** Runs `effect` once, when the component mounts. */
export function useMountEffect(effect: () => void): void {
  useEffect(effect, []);
}
