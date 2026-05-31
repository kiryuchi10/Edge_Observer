/// <reference types="vite/client" />

declare module "@fixtures/*.json" {
  const value: Record<string, unknown>;
  export default value;
}

declare module "@fixtures/*.png" {
  const src: string;
  export default src;
}

declare module "@fixtures/neucon_demo_overview.png" {
  const src: string;
  export default src;
}

declare module "@fixtures/mesh_inventory.json" {
  const value: Array<{
    file: string;
    size_bytes: number;
    vertices: number;
    faces: number;
    bounds: number[][] | null;
  }>;
  export default value;
}

declare module "@fixtures/pipeline_fixtures.json" {
  const value: {
    session_id: string;
    target: Record<string, unknown>;
    stages: Array<Record<string, unknown>>;
    overlap_graph: {
      nodes: string[];
      edges: Array<{ a: string; b: string; shared_feature_count: number; plane_agreement: number }>;
      pruned_views: string[];
      prune_reason: string;
    };
    mesh_qa: Record<string, unknown>;
    artifacts: Array<{ format: string; path_local: string; gitignored?: boolean }>;
  };
  export default value;
}

declare module "@fixtures/frame_records.json" {
  const value: { frames: Array<Record<string, unknown>> };
  export default value;
}
