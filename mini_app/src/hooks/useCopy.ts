import type { RefObject } from 'react';
import { useToast } from '../providers/ToastProvider';

/** Copies a text; where that is not allowed, selects it in `box` to be copied. */
export function useCopy(
  box: RefObject<HTMLElement | null>,
): (text: string, copied: string) => Promise<void> {
  const toast = useToast();
  return async (text, copied) => {
    try {
      await navigator.clipboard.writeText(text);
      toast(copied);
    } catch {
      if (box.current) window.getSelection()?.selectAllChildren(box.current);
    }
  };
}
