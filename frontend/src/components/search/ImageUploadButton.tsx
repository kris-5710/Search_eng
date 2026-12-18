"use client";

import { useRef } from "react";
import { Camera } from "lucide-react";

interface ImageUploadButtonProps {
  onSelectFile: (file: File) => void;
  disabled?: boolean;
}

export function ImageUploadButton({
  onSelectFile,
  disabled = false,
}: ImageUploadButtonProps) {
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      onSelectFile(file);
    }
    event.target.value = "";
  };

  return (
    <>
      <input
        ref={inputRef}
        type="file"
        accept="image/*"
        aria-label="Upload an image for local visual preview"
        onChange={handleFileChange}
        className="sr-only"
      />
      <button
        type="button"
        disabled={disabled}
        onClick={() => inputRef.current?.click()}
        title="Select image for local preview"
        aria-label="Select image for local preview"
        className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-[#92949B] transition-colors duration-150 hover:bg-[#292A30] hover:text-[#F5F5F3] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B9A4FF] disabled:opacity-50"
      >
        <Camera className="h-[18px] w-[18px]" aria-hidden="true" />
      </button>
    </>
  );
}
