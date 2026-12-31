/**
 * Looks for what a reader of the page would call broken. Runs inside the page,
 * so it may use nothing from outside the function.
 */
export function findLayoutProblems(options: { minTarget: number }): string[] {
  const problems: string[] = [];
  const SLACK = 1.5;
  const describe = (element: Element) => {
    const words = (element.getAttribute('aria-label') ?? element.textContent ?? '').trim();
    return `<${element.tagName.toLowerCase()}> “${words.slice(0, 50)}”`;
  };
  const isShown = (element: Element) => {
    const { width, height } = element.getBoundingClientRect();
    return width > 0 && height > 0 && element.checkVisibility({ opacityProperty: true });
  };

  // ── the page scrolls sideways ──
  for (const area of [document.documentElement, ...document.querySelectorAll('main, dialog')]) {
    if (area.scrollWidth > area.clientWidth + SLACK) {
      problems.push(`${area.tagName.toLowerCase()} scrolls sideways`);
    }
  }

  // ── text that is cut off or sticks out ──
  const clipperOf = (element: Element): Element | null => {
    for (let up: Element | null = element; up; up = up.parentElement) {
      const { overflowX } = getComputedStyle(up);
      if (overflowX === 'auto' || overflowX === 'scroll') return null; // it can be read
      if (overflowX !== 'visible') return up;
    }
    return document.documentElement;
  };
  const texts = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const scope = document.querySelector('dialog[open]') ?? document.body;
  for (let node = texts.nextNode(); node; node = texts.nextNode()) {
    const parent = node.parentElement;
    if (!parent || !node.textContent?.trim() || !scope.contains(parent)) continue;
    // a textarea draws its value itself; the text in it has no place on the page
    if (parent.closest('[data-truncate], option, textarea, script, style') || !isShown(parent)) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    const text = range.getBoundingClientRect();
    const box = parent.closest('button, a, label, p, dt, dd, li, h1, h2, h3')
      ?.getBoundingClientRect(); // prettier-ignore
    if (box && (text.left < box.left - SLACK || text.right > box.right + SLACK)) {
      problems.push(`the text sticks out of ${describe(parent)}`);
      continue;
    }
    const clip = clipperOf(parent)?.getBoundingClientRect();
    if (clip && (text.left < clip.left - SLACK || text.right > clip.right + SLACK)) {
      problems.push(`the text is cut off: ${describe(parent)}`);
    }
  }

  // the bar of a selection floats above the list it is about
  const LAYERS = 'nav, main, dialog, [role="toolbar"]';

  // ── controls: too small, or one over another ──
  const controls = [
    ...scope.querySelectorAll('a[href], button, select, input, [role="switch"]'),
  ].filter(isShown);
  const boxes = controls.map((control) => {
    const { left, top, right, bottom } = control.getBoundingClientRect();
    // the area of a switch is larger than its picture
    const extra = control.getAttribute('role') === 'switch' ? 8 : 0;
    return {
      left: left - extra,
      top: top - extra,
      right: right + extra,
      bottom: bottom + extra,
    };
  });
  controls.forEach((control, index) => {
    const box = boxes[index];
    // the field is the whole frame around an input
    if (control.tagName !== 'INPUT' && box.bottom - box.top < options.minTarget - SLACK) {
      problems.push(`${Math.round(box.bottom - box.top)} px high: ${describe(control)}`);
    }
    for (let other = index + 1; other < controls.length; other += 1) {
      const second = boxes[other];
      const width = Math.min(box.right, second.right) - Math.max(box.left, second.left);
      const height = Math.min(box.bottom, second.bottom) - Math.max(box.top, second.top);
      const nested =
        control.contains(controls[other]) || controls[other].contains(control);
      const sameLayer =
        control.closest(LAYERS) ===
        controls[other].closest(LAYERS);
      if (width > 3 && height > 3 && !nested && sameLayer) {
        problems.push(`${describe(control)} lies over ${describe(controls[other])}`);
      }
    }
  });
  return [...new Set(problems)];
}
