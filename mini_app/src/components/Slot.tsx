import { slotComponents } from '../extensions';
import type { SlotName, SlotProps } from '../extensions/types';

/** Renders every extension component registered for the slot `name`. */
export default function Slot<Name extends SlotName>({
  name,
  ...props
}: { name: Name } & SlotProps[Name]) {
  const components = slotComponents(name);
  return (
    <>
      {components.map((Component, index) => (
        <Component key={index} {...(props as unknown as SlotProps[Name])} />
      ))}
    </>
  );
}
