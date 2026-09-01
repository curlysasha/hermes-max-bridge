#!/usr/bin/env python
"""Одноразовый вход в MAX: reconnect=False, один SMS-код, без зацикливания.

Запуск:  maxbridge/.venv/Scripts/python maxbridge/oneoff-login.py
Телефон берётся из config.json. Сессия сохраняется в maxbridge/session.db.
После успешного входа watchdog поднимет обычный bridge.
"""

import asyncio
import json
import sys
from pathlib import Path

WORKDIR = Path(__file__).resolve().parent
cfg = json.loads((WORKDIR / "config.json").read_text(encoding="utf-8"))
phone = cfg["phone"]

from pymax import Client, ExtraConfig


async def main() -> int:
    client = Client(
        phone=phone,
        session_name="session.db",
        work_dir=str(WORKDIR),
        extra_config=ExtraConfig(reconnect=False, telemetry=False),
    )

    @client.on_start()
    async def _ready(c: Client) -> None:
        me = c.me
        print("\n=== AUTH OK ===")
        print("me:", str(me.model_dump() if me else None)[:200])
        try:
            chats = await c.fetch_chats()
            print(f"chats: {len(chats)}")
        except Exception as exc:
            print(f"(chats read failed: {type(exc).__name__}: {exc})")
        await c.stop()

    try:
        await client.start()
    except asyncio.CancelledError:
        pass
    except Exception as exc:  # noqa: BLE001
        print(f"\n!!! LOGIN FAILED: {type(exc).__name__}: {exc}")
        return 1
    # Снимаем стоп-флаг: сессия снова живая, watchdog может поднимать мост.
    flag = WORKDIR / "session-expired.flag"
    if flag.exists():
        flag.unlink()
        print("стоп-флаг снят — watchdog может поднимать мост")
    print("\n=== LOGIN DONE, session saved ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
