# User Request Template for Cursor/Claude

Paste this at the top of each implementation request:

You are working on my Edge_Observer project: an edge-first webcam vision platform for selected-object 3D reconstruction. The goal is live webcam frame ingestion, selectable segmentation masks, object/face target tracking, multi-view stitching, 3D reconstruction, mesh filtering, and Blender export. Follow the repo direction: thin API routes, service-layer logic, append-only event records, explicit schemas/contracts, queue-based deferred sync, and dashboard access to hidden/debug pipeline states. Use the uploaded spec files as source of truth.

Always:
- create the specified feature branch,
- implement files in the correct module,
- add tests or mock fixtures,
- update docs,
- commit with the requested message,
- list what changed and what still needs work.
