import { useState } from "react";
import { uploadVideo, UploadResponse } from "../api/client";

type Props = { onUploaded: (data: UploadResponse) => void };

export default function UploadPanel({ onUploaded }: Props) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  async function handleUpload() {
    if (!selectedFile) return;
    try {
      setIsUploading(true);
      const result = await uploadVideo(selectedFile);
      onUploaded(result);
    } catch (err) {
      console.error(err);
      alert("Video upload failed.");
    } finally {
      setIsUploading(false);
    }
  }

  return (
    <div className="rounded-2xl border border-slate-700 bg-slate-900 p-4">
      <h2 className="mb-3 text-lg font-semibold text-white">1. Upload Video</h2>
      <input
        type="file"
        accept="video/*"
        className="mb-3 w-full text-slate-300"
        onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
      />
      {selectedFile && <p className="mb-3 text-sm text-slate-400">Selected: {selectedFile.name}</p>}
      <button
        onClick={handleUpload}
        disabled={!selectedFile || isUploading}
        className="rounded-xl bg-blue-600 px-4 py-2 text-white disabled:bg-slate-600"
      >
        {isUploading ? "Uploading..." : "Upload"}
      </button>
    </div>
  );
}

// TODO:
// - Add drag/drop upload.
// - Add file size validation.
// - Add video preview.
