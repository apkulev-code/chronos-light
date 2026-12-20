import asyncio
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from aiogram.fsm.state import State
from aiogram.fsm.storage.base import BaseStorage, StorageKey


class JsonStorage(BaseStorage):
    """Хранит FSM и данные личного чата в отдельном файле пользователя."""

    def __init__(self, directory: Path):
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)

    def path(self, user_id: int) -> Path:
        return self.directory / f"{int(user_id)}.json"

    def read(self, user_id: int) -> dict:
        try:
            with self.path(user_id).open(encoding="utf-8") as source:
                result = json.load(source)
            if isinstance(result, dict) and isinstance(result.get("data"), dict):
                return result
        except (FileNotFoundError, json.JSONDecodeError, UnicodeError):
            pass
        return {"state": None, "data": {}}

    def change(self, user_id: int, **fields) -> None:
        record = self.read(user_id)
        record.update(fields)
        temporary = None
        try:
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.directory,
                                    suffix=".tmp", delete=False) as target:
                temporary = Path(target.name)
                json.dump(record, target, ensure_ascii=False, indent=2)
            temporary.replace(self.path(user_id))
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    async def get_state(self, key: StorageKey) -> str | None:
        return (await asyncio.to_thread(self.read, key.user_id)).get("state")

    async def set_state(self, key: StorageKey, state: str | State | None = None) -> None:
        await asyncio.to_thread(self.change, key.user_id,
                                state=state.state if isinstance(state, State) else state)

    async def get_data(self, key: StorageKey) -> dict:
        return (await asyncio.to_thread(self.read, key.user_id))["data"]

    async def set_data(self, key: StorageKey, data: dict) -> None:
        await asyncio.to_thread(self.change, key.user_id, data=dict(data))

    def subscribers(self) -> list[int]:
        return [int(path.stem) for path in self.directory.glob("*.json")
                if path.stem.isdecimal() and self.read(int(path.stem))["data"].get("watch")]

    async def close(self) -> None:
        pass
