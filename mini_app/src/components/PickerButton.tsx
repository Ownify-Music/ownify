import { useState, type ReactNode } from 'react';
import Button from './Button';
import PickerSheet, { type PickerOption } from './PickerSheet';

/** A button with the value that opens the list to choose another one from. */
export default function PickerButton({
  children,
  title,
  options,
  value,
  onPick,
  className,
}: {
  children: ReactNode;
  title: string;
  options: PickerOption[];
  value: string | null;
  onPick: (value: string) => void;
  className?: string;
}) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button className={className} onClick={() => setOpen(true)}>
        {children}
      </Button>
      <PickerSheet
        open={open}
        title={title}
        options={options}
        value={value}
        onPick={onPick}
        onClose={() => setOpen(false)}
      />
    </>
  );
}
