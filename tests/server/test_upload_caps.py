"""Upload ingest caps: oversized files are rejected while streaming."""

from __future__ import annotations

import asyncio

import pytest
from fastapi import HTTPException

from openjarvis.server import upload_router


class _FakeUpload:
    def __init__(self, data: bytes) -> None:
        self._data = data
        self._pos = 0

    async def read(self, size: int = -1) -> bytes:
        if self._pos >= len(self._data):
            return b""
        end = len(self._data) if size < 0 else min(len(self._data), self._pos + size)
        chunk = self._data[self._pos : end]
        self._pos = end
        return chunk


def test_read_upload_capped_accepts_within_limit(monkeypatch):
    monkeypatch.setattr(upload_router, "_MAX_FILE_BYTES", 10)
    data = asyncio.run(
        upload_router._read_upload_capped(_FakeUpload(b"0123456789"), 100)
    )
    assert data == b"0123456789"


def test_read_upload_capped_rejects_oversized_file(monkeypatch):
    monkeypatch.setattr(upload_router, "_MAX_FILE_BYTES", 10)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            upload_router._read_upload_capped(_FakeUpload(b"x" * 11), 100)
        )
    assert exc.value.status_code == 413


def test_read_upload_capped_rejects_past_total_budget(monkeypatch):
    monkeypatch.setattr(upload_router, "_MAX_FILE_BYTES", 100)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(upload_router._read_upload_capped(_FakeUpload(b"x" * 11), 10))
    assert exc.value.status_code == 413
