export default function FaceMeshWhyBanner() {
  return (
    <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 text-sm text-amber-100">
      <p className="mb-2 font-semibold text-amber-50">Why doesn&apos;t this look like my head?</p>
      <ul className="list-disc space-y-1 pl-5 text-amber-100/85">
        <li>
          <strong>Face Mesh tab</strong> extrudes 2D polygons — not a photo scan. Use{" "}
          <strong>Eyes/nose/mouth</strong> clicks + drag fit, then select all face regions.
        </li>
        <li>
          <strong>Webcam → Extract</strong> builds SfM mesh of whatever has texture (room, desk) — not your face
          unless you orbit slowly around your head at 30–50 cm.
        </li>
        <li>
          For a head in Blender: <strong>Build &amp; open Blender</strong> below, or MCP tool{" "}
          <code className="rounded bg-black/30 px-1">blender/open-mesh</code>.
        </li>
      </ul>
    </div>
  );
}
