export type PrimitiveKind = "circle" | "cube" | "box" | "cylinder" | "sphere" | "ring";

export type ModelingCommandResponse = {
  project_id: string;
  object_id?: string;
  command: string;
  parsed?: {
    action?: string;
    shape?: string;
    params?: Record<string, number | string>;
  };
  primitive?: string;
  files: {
    obj?: string;
    ply?: string;
    stl?: string;
    zip?: string;
  };
  metrics?: {
    vertices?: number;
    triangles?: number;
    vertex_count?: number;
    triangle_count?: number;
  };
  message?: string;
  notes?: string[];
};

export type PrimitiveRequest = {
  project_id?: string | null;
  primitive: PrimitiveKind;
  radius?: number;
  height?: number;
  width?: number;
  depth?: number;
  size?: number;
  segments?: number;
};
