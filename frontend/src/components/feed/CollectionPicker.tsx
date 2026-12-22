"use client";

import { FolderPlus, X } from "lucide-react";
import { useEffect, useState } from "react";
import {
  addCollectionItem,
  createCollection,
  fetchCollections,
} from "@/lib/api";
import {
  Collection,
  CollectionItemAddPayload,
  DiscoveryItem,
  InternetDiscoveryResult,
} from "@/types/lens";

export type CollectionPickerTarget =
  | {
      kind: "local";
      item: DiscoveryItem;
    }
  | {
      kind: "internet";
      item: InternetDiscoveryResult;
    };

interface CollectionPickerProps {
  target: CollectionPickerTarget;
  onClose: () => void;
  onAdded: (message: string) => void;
}

export function CollectionPicker({
  target,
  onClose,
  onAdded,
}: CollectionPickerProps) {
  const [collections, setCollections] = useState<Collection[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryCount, setRetryCount] = useState(0);
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState("");
  const [pendingCollectionId, setPendingCollectionId] =
    useState<number | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    fetchCollections({ signal: controller.signal })
      .then((data) => {
        if (!controller.signal.aborted) {
          setCollections(data.items);
        }
      })
      .catch((caught) => {
        if (
          caught instanceof Error &&
          caught.name !== "AbortError"
        ) {
          setError(caught.message);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [retryCount]);

  const buildPayload = (): CollectionItemAddPayload => {
    if (target.kind === "local") {
      return {
        itemType: "local",
        itemRef: `local:${target.item.id}`,
      };
    }

    const item = target.item;
    return {
      itemType: "internet",
      itemRef: `internet:${item.provider}:${item.providerItemId}`,
      snapshot: {
        provider: item.provider,
        providerItemId: item.providerItemId,
        kind: item.kind,
        title: item.title,
        description: item.description ?? null,
        sourceUrl: item.sourceUrl,
        imageUrl: item.imageUrl ?? null,
        thumbnailUrl: item.thumbnailUrl ?? null,
        attribution: item.attribution ?? null,
        license: item.license ?? null,
        licenseUrl: item.licenseUrl ?? null,
      },
    };
  };

  const handleAdd = async (collectionId: number) => {
    if (pendingCollectionId !== null) {
      return;
    }
    setPendingCollectionId(collectionId);
    setError(null);

    try {
      await addCollectionItem(
        collectionId,
        buildPayload()
      );
      onAdded(
        `Collection membership updated: ${collections.find(
          (collection) => collection.id === collectionId
        )?.name ?? "collection"}`
      );
      onClose();
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught.message
          : "Unable to add this item."
      );
    } finally {
      setPendingCollectionId(null);
    }
  };

  const handleCreate = async () => {
    if (!newName.trim() || pendingCollectionId !== null) {
      return;
    }
    setPendingCollectionId(-1);
    setError(null);

    try {
      const collection = await createCollection({
        name: newName,
      });
      setCollections((current) => [
        collection,
        ...current,
      ]);
      setCreating(false);
      setNewName("");
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught.message
          : "Unable to create collection."
      );
    } finally {
      setPendingCollectionId(null);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Add to collection"
      className="fixed inset-0 z-[60] flex items-end justify-center bg-[#111214]/75 p-0 backdrop-blur-xs sm:items-center sm:p-4"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      <div className="w-full max-w-md rounded-t-2xl border border-[#303136] bg-[#17181B] p-6 sm:rounded-2xl">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-lg font-medium text-[#F5F5F3]">
            Add to collection
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="flex min-h-[44px] min-w-[44px] items-center justify-center rounded-full text-[#92949B] hover:bg-[#292A30] hover:text-[#F5F5F3]"
            aria-label="Close collection picker"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        {loading ? (
          <div
            aria-label="Loading collections"
            aria-busy="true"
            className="mt-5 space-y-2"
          >
            {[0, 1, 2].map((item) => (
              <div
                key={item}
                className="h-12 animate-pulse rounded-xl bg-[#202125]"
              />
            ))}
          </div>
        ) : error ? (
          <div className="mt-5 rounded-xl border border-red-400/20 p-4 text-center">
            <p className="text-sm text-red-400">{error}</p>
            <button
              type="button"
              onClick={() => {
                setLoading(true);
                setError(null);
                setRetryCount((count) => count + 1);
              }}
              className="mt-3 min-h-[44px] rounded-full border border-[#303136] px-4 text-sm text-[#F5F5F3]"
            >
              Retry
            </button>
          </div>
        ) : (
          <div className="mt-5 space-y-2">
            {collections.length === 0 ? (
              <p className="rounded-xl border border-[#303136] p-4 text-sm text-[#92949B]">
                No collections yet.
              </p>
            ) : (
              collections.map((collection) => (
                <button
                  key={collection.id}
                  type="button"
                  disabled={pendingCollectionId !== null}
                  onClick={() => handleAdd(collection.id)}
                  className="flex min-h-[48px] w-full items-center justify-between rounded-xl border border-[#303136] px-4 text-left text-sm text-[#F5F5F3] hover:border-[#B9A4FF]/60 hover:bg-[#202125] disabled:cursor-not-allowed disabled:opacity-60"
                >
                  <span>{collection.name}</span>
                  <span className="text-xs text-[#92949B]">
                    {pendingCollectionId === collection.id
                      ? "Adding..."
                      : `${collection.itemCount} items`}
                  </span>
                </button>
              ))
            )}
          </div>
        )}

        {creating ? (
          <div className="mt-4 space-y-3">
            <input
              value={newName}
              onChange={(event) => setNewName(event.target.value)}
              placeholder="Collection name"
              className="min-h-[44px] w-full rounded-xl border border-[#303136] bg-[#202125] px-3 text-sm text-[#F5F5F3]"
              aria-label="New collection name"
            />
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setCreating(false)}
                className="min-h-[44px] rounded-full border border-[#303136] px-4 text-sm"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleCreate}
                disabled={!newName.trim() || pendingCollectionId !== null}
                className="min-h-[44px] rounded-full bg-[#B9A4FF] px-5 text-sm font-medium text-[#111214] disabled:opacity-60"
              >
                Create
              </button>
            </div>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => setCreating(true)}
            className="mt-4 flex min-h-[44px] w-full items-center justify-center gap-2 rounded-full border border-[#303136] text-sm text-[#F5F5F3]"
          >
            <FolderPlus className="h-4 w-4" aria-hidden="true" />
            Create collection
          </button>
        )}
      </div>
    </div>
  );
}
