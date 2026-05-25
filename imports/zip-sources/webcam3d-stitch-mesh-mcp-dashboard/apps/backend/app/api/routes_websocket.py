from fastapi import APIRouter, WebSocket
from typing import Set

router = APIRouter()

class ConnectionManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
    async def connect(self, websocket: WebSocket):
        await websocket.accept(); self.active_connections.add(websocket)
    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)
    async def broadcast(self, message: dict):
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except Exception:
                self.disconnect(connection)

manager = ConnectionManager()

@router.websocket("/api/ws/pipeline/{video_id}")
async def websocket_pipeline(websocket: WebSocket, video_id: str):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except Exception:
        manager.disconnect(websocket)

async def update_pipeline_progress(video_id: str, stage: str, progress: int, metrics: dict):
    await manager.broadcast({
        "type": "progress", "video_id": video_id, "stage": stage,
        "progress": progress, "metrics": metrics
    })
