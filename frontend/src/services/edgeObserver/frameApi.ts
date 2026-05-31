import frameRecordsJson from "@fixtures/frame_records.json";
import type { FrameRecord } from "../../types/edgeObserver";

export function getFixtureFrames(): FrameRecord[] {
  return frameRecordsJson.frames as FrameRecord[];
}

export async function getRecentFrames(): Promise<{ frames: FrameRecord[]; source: string }> {
  return { frames: getFixtureFrames(), source: "fixture" };
}
