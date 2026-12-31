import type { ReactNode } from 'react';

/** Cards in one row that scrolls sideways; the children are `RailItem`s. */
export function Rail({ children }: { children: ReactNode }) {
  return (
    <ul className="-mx-4 flex snap-x scroll-px-4 gap-3.5 overflow-x-auto px-4 pb-2 [scrollbar-width:thin] @medium:-mx-7 @medium:scroll-px-7 @medium:px-7 @expanded:mx-0 @expanded:scroll-px-0 @expanded:px-0">
      {children}
    </ul>
  );
}

export function RailItem({ children }: { children: ReactNode }) {
  return <li className="flex w-33 shrink-0 snap-start @expanded:w-40">{children}</li>;
}
