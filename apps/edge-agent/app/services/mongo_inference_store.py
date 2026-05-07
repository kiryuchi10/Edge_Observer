"""MongoDB store for vision inference records.

Service layer only: routes call this class, no DB logic in route handlers.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any


class MongoInferenceStore:
    def __init__(self) -> None:
        self.mongo_uri = os.getenv("EDGE_MONGO_URI", "mongodb://127.0.0.1:27017")
        self.db_name = os.getenv("EDGE_MONGO_DB", "edge_observer")
        self.collection_name = os.getenv("EDGE_MONGO_COLLECTION", "vision_inference")

    def _collection(self):
        from pymongo import MongoClient

        client = MongoClient(self.mongo_uri, serverSelectionTimeoutMS=2500)
        db = client[self.db_name]
        return client, db[self.collection_name]

    def health(self) -> dict[str, Any]:
        client, coll = self._collection()
        try:
            client.admin.command("ping")
            return {
                "ok": True,
                "uri": self.mongo_uri,
                "db": self.db_name,
                "collection": self.collection_name,
            }
        finally:
            client.close()

    def save(self, payload: dict[str, Any]) -> str:
        client, coll = self._collection()
        try:
            doc = {
                "created_at": datetime.now(timezone.utc),
                **payload,
            }
            result = coll.insert_one(doc)
            return str(result.inserted_id)
        finally:
            client.close()

    def list_recent(self, limit: int = 20) -> list[dict[str, Any]]:
        client, coll = self._collection()
        try:
            cursor = coll.find({}).sort("created_at", -1).limit(limit)
            out: list[dict[str, Any]] = []
            for item in cursor:
                item["id"] = str(item.pop("_id"))
                out.append(item)
            return out
        finally:
            client.close()

    def update_label(self, record_id: str, new_label: str) -> bool:
        from bson import ObjectId

        client, coll = self._collection()
        try:
            result = coll.update_one(
                {"_id": ObjectId(record_id)},
                {
                    "$set": {
                        "manual_label": new_label,
                        "updated_at": datetime.now(timezone.utc),
                    }
                },
            )
            return result.modified_count > 0
        finally:
            client.close()

