import type { ReactNode } from 'react';

/** A card of rows with lines between them. */
export default function RowsCard({
  as: Element = 'div',
  children,
}: {
  as?: 'div' | 'ul' | 'ol';
  children: ReactNode;
}) {
  return (
    <Element className="divide-y divide-line rounded-card border border-line bg-surface">
      {children}
    </Element>
  );
}
