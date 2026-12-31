/// <reference types="vite/client" />

interface Window {
  /** Set by a program that shows these pages in a window of its own. */
  ownifyClient?: { name: string; version: string };
}
