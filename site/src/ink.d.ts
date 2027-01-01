export function inkBrain(
  canvas: HTMLCanvasElement,
  options?: { speed?: number; seed?: number; folds?: number; grow?: boolean; still?: boolean },
): { frame: (t: number) => void };
