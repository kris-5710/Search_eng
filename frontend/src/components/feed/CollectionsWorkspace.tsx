"use client";

import Image from "next/image";
import { ArrowLeft, FolderPlus, Pencil, Trash2 } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  createCollection,
  deleteCollection,
  fetchCollection,
  fetchCollections,
  removeCollectionItem,
  updateCollection,
} from "@/lib/api";
import {
  Collection,
  CollectionDetailResponse,
  CollectionItem,
} from "@/types/lens";

interface CollectionsWorkspaceProps {
  onBackToDiscover: () => void;
}

function CollectionItemCard({
  item,
  onRemove,
}: {
  item: CollectionItem;
  onRemove: (item: CollectionItem) => void;
}) {
  const snapshot = item.snapshot;
  const imageUrl =
    "thumbnailUrl" in snapshot
      ? snapshot.thumbnailUrl ?? snapshot.imageUrl ?? null
      : snapshot.imageUrl;
  const description =
    typeof snapshot.description === "string"
      ? snapshot.description
      : null;

  return (
    <article className="lens-masonry-item">
      <div className="overflow-hidden rounded-[14px] border border-[#303136] bg-[#17181B]">
        {imageUrl ? (
          <div className="relative aspect-[4/3] w-full overflow-hidden bg-[#202125]">
            <Image
              src={imageUrl}
              alt={snapshot.title}
              fill
              unoptimized
              sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
              className="object-cover"
            />
          </div>
        ) : (
          <div className="h-2 bg-gradient-to-r from-[#B9A4FF]/80 to-[#6763A6]/50" />
        )}
        <div className="space-y-2 p-4">
          <span className="rounded-full border border-[#303136] bg-[#202125] px-2.5 py-1 text-[10px] font-medium tracking-wide text-[#B9A4FF] uppercase">
            {item.itemType === "local" ? "Local" : "Internet"}
          </span>
          {item.itemType === "internet" && "sourceUrl" in snapshot ? (
            <a
              href={snapshot.sourceUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="block text-[15px] font-medium leading-snug text-[#F5F5F3] hover:text-[#B9A4FF]"
            >
              {snapshot.title}
            </a>
          ) : (
            <p className="text-[15px] font-medium leading-snug text-[#F5F5F3]">
              {snapshot.title}
            </p>
          )}
          {description ? (
            <p className="line-clamp-4 text-xs leading-relaxed text-[#92949B]">
              {description}
            </p>
          ) : null}
          {"attribution" in snapshot && snapshot.attribution ? (
            <p className="text-[11px] leading-relaxed text-[#92949B]">
              Attribution: {snapshot.attribution}
            </p>
          ) : null}
          {"license" in snapshot &&
          snapshot.license &&
          "licenseUrl" in snapshot &&
          snapshot.licenseUrl ? (
            <a
              href={snapshot.licenseUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="block min-h-[44px] text-xs text-[#B9A4FF] hover:underline"
            >
              License: {snapshot.license}
            </a>
          ) : null}
          <button
            type="button"
            onClick={() => onRemove(item)}
            className="flex min-h-[44px] w-full items-center justify-center rounded-full border border-[#303136] text-xs font-medium text-red-400 hover:border-red-400/60"
            aria-label={`Remove ${snapshot.title} from this collection`}
          >
            Remove from collection
          </button>
        </div>
      </div>
    </article>
  );
}

export function CollectionsWorkspace({
  onBackToDiscover,
}: CollectionsWorkspaceProps) {
  const [collections, setCollections] = useState<Collection[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryCount, setRetryCount] = useState(0);
  const [selectedCollection, setSelectedCollection] =
    useState<CollectionDetailResponse | null>(null);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [createName, setCreateName] = useState("");
  const [createDescription, setCreateDescription] = useState("");
  const [mutationError, setMutationError] = useState<string | null>(null);
  const [editingCollection, setEditingCollection] =
    useState<Collection | null>(null);
  const [editName, setEditName] = useState("");
  const [deleteCollectionId, setDeleteCollectionId] =
    useState<number | null>(null);
  const [removeMembershipItem, setRemoveMembershipItem] =
    useState<CollectionItem | null>(null);
  const [membershipRemoving, setMembershipRemoving] =
    useState(false);
  const detailAbortRef = useRef<AbortController | null>(null);
  const detailGenerationRef = useRef(0);

  useEffect(() => {
    const controller = new AbortController();

    fetchCollections({ signal: controller.signal })
      .then((data) => {
        if (!controller.signal.aborted) {
          setCollections(data.items);
          setError(null);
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

  const closeDetail = () => {
    detailAbortRef.current?.abort();
    detailAbortRef.current = null;
    detailGenerationRef.current += 1;
    setSelectedCollection(null);
    setDetailError(null);
  };

  const openCollection = (collectionId: number) => {
    detailAbortRef.current?.abort();
    const controller = new AbortController();
    detailAbortRef.current = controller;
    const generation = detailGenerationRef.current + 1;
    detailGenerationRef.current = generation;
    setDetailError(null);

    fetchCollection(collectionId, controller.signal)
      .then((data) => {
        if (
          detailGenerationRef.current === generation &&
          !controller.signal.aborted
        ) {
          setSelectedCollection(data);
        }
      })
      .catch((caught) => {
        if (
          caught instanceof Error &&
          caught.name !== "AbortError" &&
          detailGenerationRef.current === generation &&
          !controller.signal.aborted
        ) {
          setDetailError(caught.message);
        }
      })
      .finally(() => {
        if (
          detailGenerationRef.current === generation &&
          !controller.signal.aborted
        ) {
          detailAbortRef.current = null;
        }
      });
  };

  const refreshCollections = async () => {
    try {
      const data = await fetchCollections();
      setCollections(data.items);
      setError(null);
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught.message
          : "Unable to refresh collections."
      );
    }
  };

  const handleCreate = async () => {
    setMutationError(null);
    try {
      await createCollection({
        name: createName,
        description: createDescription.trim()
          ? createDescription
          : null,
      });
      setCreateOpen(false);
      setCreateName("");
      setCreateDescription("");
      await refreshCollections();
    } catch (caught) {
      setMutationError(
        caught instanceof Error
          ? caught.message
          : "Unable to create collection."
      );
    }
  };

  const handleRename = async () => {
    if (!editingCollection) {
      return;
    }
    setMutationError(null);
    try {
      const updated = await updateCollection(editingCollection.id, {
        name: editName,
      });
      setSelectedCollection((current) =>
        current
          ? {
              ...current,
              name: updated.name,
              description: updated.description,
              updatedAt: updated.updatedAt,
            }
          : current
      );
      setEditingCollection(null);
      setEditName("");
      await refreshCollections();
    } catch (caught) {
      setMutationError(
        caught instanceof Error
          ? caught.message
          : "Unable to rename collection."
      );
    }
  };

  const handleDelete = async () => {
    if (deleteCollectionId === null) {
      return;
    }
    setMutationError(null);
    try {
      await deleteCollection(deleteCollectionId);
      setDeleteCollectionId(null);
      if (
        selectedCollection?.id === deleteCollectionId
      ) {
        closeDetail();
      }
      await refreshCollections();
    } catch (caught) {
      setMutationError(
        caught instanceof Error
          ? caught.message
          : "Unable to delete collection."
      );
    }
  };

  const handleRemoveMembership = async () => {
    if (!selectedCollection || !removeMembershipItem) {
      return;
    }
    if (membershipRemoving) {
      return;
    }

    setMembershipRemoving(true);
    setMutationError(null);
    try {
      await removeCollectionItem(
        selectedCollection.id,
        removeMembershipItem.membershipId
      );
      setRemoveMembershipItem(null);
      const refreshed = await fetchCollection(
        selectedCollection.id
      );
      setSelectedCollection(refreshed);
    } catch (caught) {
      setMutationError(
        caught instanceof Error
          ? caught.message
          : "Unable to remove collection item."
      );
    } finally {
      setMembershipRemoving(false);
    }
  };

  const selectedName = useMemo(
    () => selectedCollection?.name ?? "",
    [selectedCollection]
  );

  if (selectedCollection) {
    return (
      <div className="space-y-5">
        <div className="flex items-center justify-between gap-3">
          <button
            type="button"
            onClick={closeDetail}
            className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-[#303136] bg-[#17181B] px-4 py-2 text-sm text-[#F5F5F3] hover:bg-[#292A30]"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to collections
          </button>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => {
                setEditName(selectedCollection.name);
                setEditingCollection(selectedCollection);
              }}
              className="flex min-h-[44px] min-w-[44px] items-center justify-center rounded-full border border-[#303136] bg-[#17181B] text-[#92949B] hover:text-[#F5F5F3]"
              aria-label={`Rename ${selectedCollection.name}`}
            >
              <Pencil className="h-4 w-4" aria-hidden="true" />
            </button>
            <button
              type="button"
              onClick={() =>
                setDeleteCollectionId(selectedCollection.id)
              }
              className="flex min-h-[44px] min-w-[44px] items-center justify-center rounded-full border border-[#303136] bg-[#17181B] text-red-400 hover:border-red-400/60"
              aria-label={`Delete ${selectedCollection.name}`}
            >
              <Trash2 className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>

        <div>
          <h2 className="text-2xl font-medium text-[#F5F5F3]">
            {selectedName}
          </h2>
          {selectedCollection.description ? (
            <p className="mt-1 text-sm text-[#92949B]">
              {selectedCollection.description}
            </p>
          ) : null}
        </div>

        {detailError ? (
          <div className="rounded-2xl border border-red-400/20 bg-[#17181B] p-6 text-center">
            <p className="text-sm text-red-400">{detailError}</p>
            <button
              type="button"
              onClick={() => openCollection(selectedCollection.id)}
              className="mt-4 min-h-[44px] rounded-full border border-[#303136] px-5 text-sm"
            >
              Retry
            </button>
          </div>
        ) : selectedCollection.items.length === 0 ? (
          <div className="rounded-2xl border border-[#303136] bg-[#17181B] px-6 py-12 text-center">
            <p className="text-base font-medium text-[#F5F5F3]">
              This collection is empty
            </p>
            <p className="mt-2 text-sm text-[#92949B]">
              Add discoveries from local or internet feeds.
            </p>
          </div>
        ) : (
          <div className="lens-masonry">
            {selectedCollection.items.map((item) => (
              <CollectionItemCard
                key={item.membershipId}
                item={item}
                onRemove={setRemoveMembershipItem}
              />
            ))}
          </div>
        )}

        {editingCollection ? (
          <CollectionDialog
            title="Rename collection"
            name={editName}
            description=""
            showDescription={false}
            onNameChange={setEditName}
            onCancel={() => setEditingCollection(null)}
            onSubmit={handleRename}
            submitLabel="Rename"
            error={mutationError}
          />
        ) : null}
        {deleteCollectionId !== null ? (
          <DeleteCollectionDialog
            name={
              selectedCollection.name
            }
            error={mutationError}
            onCancel={() => setDeleteCollectionId(null)}
            onConfirm={handleDelete}
          />
        ) : null}
        {removeMembershipItem ? (
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Remove collection item"
            className="fixed inset-0 z-50 flex items-end justify-center bg-[#111214]/75 p-0 backdrop-blur-xs sm:items-center sm:p-4"
          >
            <div className="w-full max-w-md rounded-t-2xl border border-[#303136] bg-[#17181B] p-6 sm:rounded-2xl">
              <h2 className="text-lg font-medium text-[#F5F5F3]">
                Remove from collection
              </h2>
              <p className="mt-2 text-sm text-[#92949B]">
                Remove “
                {removeMembershipItem.snapshot.title}
                ” from this collection? Saved and underlying items
                will not be changed.
              </p>
              {mutationError ? (
                <p className="mt-3 text-xs text-red-400">
                  {mutationError}
                </p>
              ) : null}
              <div className="mt-5 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setRemoveMembershipItem(null)}
                  className="min-h-[44px] rounded-full border border-[#303136] px-4 text-sm"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={handleRemoveMembership}
                  disabled={membershipRemoving}
                  className="min-h-[44px] rounded-full bg-red-400 px-5 text-sm font-medium text-[#111214] disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {membershipRemoving ? "Removing..." : "Remove"}
                </button>
              </div>
            </div>
          </div>
        ) : null}
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onBackToDiscover}
            className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-[#303136] px-3 text-sm text-[#92949B]"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Discover
          </button>
          <p className="text-sm text-[#92949B]">
            {collections.length} collection
            {collections.length === 1 ? "" : "s"}
          </p>
        </div>
        <button
          type="button"
          onClick={() => setCreateOpen(true)}
          className="inline-flex min-h-[44px] items-center gap-2 rounded-full bg-[#B9A4FF] px-4 py-2 text-sm font-medium text-[#111214]"
        >
          <FolderPlus className="h-4 w-4" aria-hidden="true" />
          New collection
        </button>
      </div>

      {loading ? (
        <div
          aria-label="Loading collections"
          aria-busy="true"
          className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
        >
          {[0, 1, 2].map((item) => (
            <div
              key={item}
              className="h-36 animate-pulse rounded-[14px] border border-[#303136] bg-[#202125]"
            />
          ))}
        </div>
      ) : error ? (
        <div className="rounded-2xl border border-red-400/20 bg-[#17181B] p-8 text-center">
          <p className="text-sm text-red-400">{error}</p>
          <button
            type="button"
            onClick={() => setRetryCount((count) => count + 1)}
            className="mt-4 min-h-[44px] rounded-full border border-[#303136] px-5 text-sm"
          >
            Retry
          </button>
        </div>
      ) : collections.length === 0 ? (
        <div className="rounded-2xl border border-[#303136] bg-[#17181B] px-6 py-12 text-center">
          <p className="text-base font-medium text-[#F5F5F3]">
            No collections yet
          </p>
          <p className="mt-2 text-sm text-[#92949B]">
            Create a board to organize local and internet discoveries.
          </p>
          <button
            type="button"
            onClick={() => setCreateOpen(true)}
            className="mt-5 min-h-[44px] rounded-full bg-[#B9A4FF] px-5 text-sm font-medium text-[#111214]"
          >
            Create collection
          </button>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {collections.map((collection) => (
            <article
              key={collection.id}
              className="rounded-[14px] border border-[#303136] bg-[#17181B] p-4"
            >
              <button
                type="button"
                onClick={() => openCollection(collection.id)}
                className="block min-h-[88px] w-full text-left"
              >
                <h3 className="text-base font-medium text-[#F5F5F3]">
                  {collection.name}
                </h3>
                {collection.description ? (
                  <p className="mt-1 line-clamp-2 text-xs text-[#92949B]">
                    {collection.description}
                  </p>
                ) : null}
                <p className="mt-4 text-[11px] text-[#92949B]">
                  {collection.itemCount} item
                  {collection.itemCount === 1 ? "" : "s"}
                </p>
              </button>
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setEditName(collection.name);
                    setEditingCollection(collection);
                  }}
                  className="flex min-h-[44px] min-w-[44px] items-center justify-center rounded-full border border-[#303136] text-[#92949B] hover:text-[#F5F5F3]"
                  aria-label={`Rename ${collection.name}`}
                >
                  <Pencil className="h-4 w-4" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  onClick={() =>
                    setDeleteCollectionId(collection.id)
                  }
                  className="flex min-h-[44px] min-w-[44px] items-center justify-center rounded-full border border-[#303136] text-red-400 hover:border-red-400/60"
                  aria-label={`Delete ${collection.name}`}
                >
                  <Trash2 className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
            </article>
          ))}
        </div>
      )}

      {createOpen ? (
        <CollectionDialog
          title="Create collection"
          name={createName}
          description={createDescription}
          showDescription
          onNameChange={setCreateName}
          onDescriptionChange={setCreateDescription}
          onCancel={() => setCreateOpen(false)}
          onSubmit={handleCreate}
          submitLabel="Create"
          error={mutationError}
        />
      ) : null}
      {editingCollection ? (
        <CollectionDialog
          title="Rename collection"
          name={editName}
          description=""
          showDescription={false}
          onNameChange={setEditName}
          onCancel={() => setEditingCollection(null)}
          onSubmit={handleRename}
          submitLabel="Rename"
          error={mutationError}
        />
      ) : null}
      {deleteCollectionId !== null ? (
        <DeleteCollectionDialog
          name={
            collections.find(
              (collection) =>
                collection.id === deleteCollectionId
            )?.name ?? "this collection"
          }
          error={mutationError}
          onCancel={() => setDeleteCollectionId(null)}
          onConfirm={handleDelete}
        />
      ) : null}
    </div>
  );
}

interface CollectionDialogProps {
  title: string;
  name: string;
  description: string;
  showDescription: boolean;
  onNameChange: (value: string) => void;
  onDescriptionChange?: (value: string) => void;
  onCancel: () => void;
  onSubmit: () => void;
  submitLabel: string;
  error: string | null;
}

function CollectionDialog({
  title,
  name,
  description,
  showDescription,
  onNameChange,
  onDescriptionChange,
  onCancel,
  onSubmit,
  submitLabel,
  error,
}: CollectionDialogProps) {
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={title}
      className="fixed inset-0 z-50 flex items-end justify-center bg-[#111214]/75 p-0 backdrop-blur-xs sm:items-center sm:p-4"
    >
      <div className="w-full max-w-md rounded-t-2xl border border-[#303136] bg-[#17181B] p-6 sm:rounded-2xl">
        <h2 className="text-lg font-medium text-[#F5F5F3]">
          {title}
        </h2>
        <label className="mt-4 block text-xs text-[#92949B]">
          Name
          <input
            value={name}
            onChange={(event) => onNameChange(event.target.value)}
            className="mt-2 min-h-[44px] w-full rounded-xl border border-[#303136] bg-[#202125] px-3 text-sm text-[#F5F5F3]"
          />
        </label>
        {showDescription ? (
          <label className="mt-4 block text-xs text-[#92949B]">
            Description
            <textarea
              value={description}
              onChange={(event) =>
                onDescriptionChange?.(event.target.value)
              }
              className="mt-2 min-h-[88px] w-full resize-y rounded-xl border border-[#303136] bg-[#202125] px-3 py-2 text-sm text-[#F5F5F3]"
            />
          </label>
        ) : null}
        {error ? (
          <p className="mt-3 text-xs text-red-400">{error}</p>
        ) : null}
        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            onClick={onCancel}
            className="min-h-[44px] rounded-full border border-[#303136] px-4 text-sm"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onSubmit}
            disabled={!name.trim()}
            className="min-h-[44px] rounded-full bg-[#B9A4FF] px-5 text-sm font-medium text-[#111214] disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitLabel}
          </button>
        </div>
      </div>
    </div>
  );
}

function DeleteCollectionDialog({
  name,
  error,
  onCancel,
  onConfirm,
}: {
  name: string;
  error: string | null;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={`Delete ${name}`}
      className="fixed inset-0 z-50 flex items-end justify-center bg-[#111214]/75 p-0 backdrop-blur-xs sm:items-center sm:p-4"
    >
      <div className="w-full max-w-md rounded-t-2xl border border-[#303136] bg-[#17181B] p-6 sm:rounded-2xl">
        <h2 className="text-lg font-medium text-[#F5F5F3]">
          Delete collection
        </h2>
        <p className="mt-2 text-sm text-[#92949B]">
          Delete “{name}”? This removes the collection, not its
          saved or underlying discoveries.
        </p>
        {error ? (
          <p className="mt-3 text-xs text-red-400">{error}</p>
        ) : null}
        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            onClick={onCancel}
            className="min-h-[44px] rounded-full border border-[#303136] px-4 text-sm"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className="min-h-[44px] rounded-full bg-red-400 px-5 text-sm font-medium text-[#111214]"
          >
            Delete
          </button>
        </div>
      </div>
    </div>
  );
}
