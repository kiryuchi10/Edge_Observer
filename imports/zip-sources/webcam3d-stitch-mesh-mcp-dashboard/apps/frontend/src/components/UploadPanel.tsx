import { UploadCloud } from "lucide-react";
import { useRef, useState } from "react";
import { usePipelineActions } from "../hooks/usePipelineActions";

export default function UploadPanel() {
  const inputRef = useRef<HTMLInputElement>(null);
  const { upload } = usePipelineActions();
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleFile(file?: File | null) {
    if (!file) return;
    setPreviewUrl(URL.createObjectURL(file));
    setBusy(true);
    try {
      await upload(file);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      <h2 className="mb-3 text-lg font-bold text-white">Upload video</h2>
      <div
        onClick={() => inputRef.current?.click()}
        onDrop={(e) => {
          e.preventDefault();
          handleFile(e.dataTransfer.files?.[0]);
        }}
        onDragOver={(e) => e.preventDefault()}
        className="cursor-pointer rounded-2xl border border-dashed border-slate-600 bg-slate-950 p-6 text-center hover:border-blue-500"
      >
        <UploadCloud className="mx-auto mb-2 text-blue-300" />
        <p className="text-sm text-slate-300">Click or drag video here</p>
        <p className="mt-1 text-xs text-slate-500">mp4 / mov / avi / webm</p>
      </div>
      <input ref={inputRef} type="file" accept="video/*" hidden onChange={(e) => handleFile(e.target.files?.[0])} />
      {previewUrl && <video src={previewUrl} controls className="mt-4 w-full rounded-xl border border-slate-800" />}
      {busy && <p className="mt-2 text-sm text-blue-300">Uploading...</p>}
    </div>
  );
}
