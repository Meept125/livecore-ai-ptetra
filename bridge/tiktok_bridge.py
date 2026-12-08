"""
TikTok LIVE Bridge cho LiveCore AI
===================================
Chay file nay tren may ban (python tiktok_bridge.py), giu cua so dang chay,
roi trong file LiveCore AI (tab "Phong live" -> nen tang TikTok) nhap username
va bam "Ket noi truc tiep". Trinh duyet se noi vao may chu nho nay qua
WebSocket (mac dinh ws://localhost:8765) de nhan binh luan/qua tang/theo doi/
chia se/thich THAT tu TikTok LIVE, hien thang len danh sach cua LiveCore AI
ma khong can xuat/nhap file CSV thu cong nua.

Vi sao can file nay: trinh duyet KHONG tu ket noi duoc vao giao thuc Webcast
cua TikTok (can thu vien TikTokLive chay o phia Python, dung ky thuat nhu
tool "TikTok LIVE Comment Collector"). File nay dong vai tro cau noi
(bridge): no dung TikTokLive de lay du lieu that, roi chuyen tiep qua
WebSocket cho trang web doc.

Cai dat:
  py -m pip install -r requirements.txt   (them "websockets" vao file do)
Chay:
  py tiktok_bridge.py
"""

import asyncio
import json
import os
import queue
import threading
import time

import websockets

from TikTokLive import TikTokLiveClient
from TikTokLive.events import (
    ConnectEvent,
    DisconnectEvent,
    CommentEvent,
    GiftEvent,
    FollowEvent,
    ShareEvent,
    LikeEvent,
)
from TikTokLive.client.errors import (
    TikTokLiveError,
    UserNotFoundError,
    UserOfflineError,
    AgeRestrictedError,
)


# Chạy local trên máy bạn: cứ để mặc định, không cần sửa gì.
# Chạy trên máy chủ chung (VPS/server): đặt biến môi trường HOST=0.0.0.0
# và PORT theo yêu cầu của nền tảng (Docker/Render/...).
HOST = os.environ.get("HOST", "localhost")
PORT = int(os.environ.get("PORT", "8765"))

FRIENDLY_ERRORS = {
    UserNotFoundError: "Không tìm thấy username này trên TikTok.",
    UserOfflineError: "Người này hiện không livestream.",
    AgeRestrictedError: "Livestream này bị giới hạn tuổi, không thể kết nối.",
}


def now():
    return time.strftime("%H:%M:%S")


class Session:
    """Một phiên ứng với một tab trình duyệt đang mở kết nối WebSocket tới bridge này."""

    def __init__(self):
        self.events = queue.Queue()
        self.client = None
        self.thread = None
        self.running = False

    # ---------- Kết nối TikTok LIVE (chạy trong thread riêng, giống app.py) ----------
    def connect(self, user):
        if self.running:
            self.events.put({"type": "status", "state": "error", "message": "Đang kết nối một phiên LIVE rồi. Hãy ngắt kết nối trước."})
            return
        user = (user or "").strip()
        if not user:
            self.events.put({"type": "status", "state": "error", "message": "Chưa nhập username."})
            return
        if not user.startswith("@"):
            user = "@" + user
        self.running = True
        self.thread = threading.Thread(target=self._run, args=(user,), daemon=True)
        self.thread.start()

    def _run(self, user):
        try:
            client = TikTokLiveClient(unique_id=user)
            self.client = client

            @client.on(ConnectEvent)
            async def on_connect(event):
                self.events.put({"type": "status", "state": "connected", "message": f"Đã kết nối {user}"})

            @client.on(CommentEvent)
            async def on_comment(event):
                self.events.put({
                    "type": "event", "kind": "comment",
                    "username": getattr(event.user, "unique_id", "") or "",
                    "nickname": getattr(event.user, "nickname", "") or "",
                    "content": event.comment or "",
                    "time": now(),
                })

            @client.on(GiftEvent)
            async def on_gift(event):
                if getattr(event, "repeat_end", 1) != 1:
                    return  # còn combo, chờ tick cuối mới ghi nhận (giống app.py)
                gift_name = getattr(event.gift, "name", None) or "Gift"
                repeat = getattr(event, "repeat_count", 1) or 1
                self.events.put({
                    "type": "event", "kind": "gift",
                    "username": getattr(event.user, "unique_id", "") or "",
                    "nickname": getattr(event.user, "nickname", "") or "",
                    "content": f"Đã tặng {gift_name} x{repeat}",
                    "time": now(),
                })

            @client.on(FollowEvent)
            async def on_follow(event):
                self.events.put({
                    "type": "event", "kind": "follow",
                    "username": getattr(event.user, "unique_id", "") or "",
                    "nickname": getattr(event.user, "nickname", "") or "",
                    "content": "Đã follow kênh",
                    "time": now(),
                })

            @client.on(ShareEvent)
            async def on_share(event):
                self.events.put({
                    "type": "event", "kind": "share",
                    "username": getattr(event.user, "unique_id", "") or "",
                    "nickname": getattr(event.user, "nickname", "") or "",
                    "content": "Đã chia sẻ livestream",
                    "time": now(),
                })

            @client.on(LikeEvent)
            async def on_like(event):
                count = getattr(event, "count", 0) or 0
                total = getattr(event, "total", 0) or 0
                self.events.put({
                    "type": "event", "kind": "like",
                    "username": getattr(event.user, "unique_id", "") or "",
                    "nickname": getattr(event.user, "nickname", "") or "",
                    "content": f"Đã thích x{count} (tổng {total})",
                    "time": now(),
                })

            @client.on(DisconnectEvent)
            async def on_disconnect(event):
                self.events.put({"type": "status", "state": "disconnected", "message": "Mất kết nối / phiên live đã kết thúc."})

            client.run()
        except tuple(FRIENDLY_ERRORS.keys()) as e:
            self.events.put({"type": "status", "state": "error", "message": FRIENDLY_ERRORS.get(type(e), str(e))})
        except TikTokLiveError as e:
            self.events.put({"type": "status", "state": "error", "message": f"Lỗi kết nối TikTokLive: {e}"})
        except Exception as e:
            self.events.put({"type": "status", "state": "error", "message": str(e)})
        finally:
            self.running = False
            self.client = None

    def disconnect(self):
        if not self.client:
            self.running = False
            return
        try:
            loop = getattr(self.client, "_asyncio_loop", None)
            if loop and loop.is_running():
                asyncio.run_coroutine_threadsafe(self.client.disconnect(), loop)
            else:
                self.running = False
        except Exception as e:
            self.events.put({"type": "status", "state": "error", "message": f"Lỗi khi dừng: {e}"})


async def pump(ws, sess):
    """Đẩy mọi sự kiện trong hàng đợi của session này ra WebSocket cho trình duyệt."""
    try:
        while True:
            try:
                msg = sess.events.get_nowait()
                await ws.send(json.dumps(msg, ensure_ascii=False))
            except queue.Empty:
                await asyncio.sleep(0.1)
    except websockets.exceptions.ConnectionClosed:
        pass


async def handler(ws):
    sess = Session()
    pump_task = asyncio.create_task(pump(ws, sess))
    try:
        async for raw in ws:
            try:
                msg = json.loads(raw)
            except Exception:
                continue
            cmd = msg.get("cmd")
            if cmd == "connect":
                sess.connect(msg.get("username", ""))
            elif cmd == "disconnect":
                sess.disconnect()
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        pump_task.cancel()
        sess.disconnect()


async def main():
    print(f"Bridge server đang chạy tại ws://{HOST}:{PORT}", flush=True)
    print('Mở file LiveCore AI, tab "Phòng live" -> chọn nền tảng TikTok -> mục "Kết nối trực tiếp TikTok LIVE".')
    print("Giữ cửa sổ này đang chạy trong lúc live. Bấm Ctrl+C để dừng.")
    async with websockets.serve(handler, HOST, PORT, ping_interval=20, ping_timeout=20):
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
