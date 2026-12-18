"use client";

import { useCallback, useMemo, useSyncExternalStore } from "react";

const STORAGE_KEY = "lens-search-saved-ids";
const CHANGE_EVENT = "lens-saved-ids-change";

function subscribe(callback: () => void): () => void {
  if (typeof window === "undefined") {
    return () => {};
  }

  const handler = () => callback();
  window.addEventListener("storage", handler);
  window.addEventListener(CHANGE_EVENT, handler);
  return () => {
    window.removeEventListener("storage", handler);
    window.removeEventListener(CHANGE_EVENT, handler);
  };
}

function getSnapshot(): string {
  if (typeof window === "undefined") {
    return "[]";
  }
  try {
    return window.localStorage.getItem(STORAGE_KEY) ?? "[]";
  } catch {
    return "[]";
  }
}

function getServerSnapshot(): string {
  return "[]";
}

function parseSavedIds(raw: string): string[] {
  try {
    const parsed: unknown = JSON.parse(raw);
    if (Array.isArray(parsed)) {
      return parsed.filter((value): value is string => typeof value === "string");
    }
    return [];
  } catch {
    return [];
  }
}

export function useSavedItems() {
  const rawSnapshot = useSyncExternalStore(
    subscribe,
    getSnapshot,
    getServerSnapshot
  );

  const savedIds = useMemo(
    () => new Set<string>(parseSavedIds(rawSnapshot)),
    [rawSnapshot]
  );

  const toggleSave = useCallback((id: string) => {
    if (typeof window === "undefined") return;
    const current = new Set<string>(parseSavedIds(getSnapshot()));
    if (current.has(id)) {
      current.delete(id);
    } else {
      current.add(id);
    }

    try {
      window.localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify(Array.from(current))
      );
      window.dispatchEvent(new Event(CHANGE_EVENT));
    } catch {
      // Ignore storage quota errors in restricted browsing modes
    }
  }, []);

  return { savedIds, toggleSave };
}
