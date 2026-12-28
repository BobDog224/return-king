"""End-to-end tests: run the real server and exercise Box HTTP + TGCP game flow."""

from __future__ import annotations

import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER_DIR = os.path.dirname(HERE)
if SERVER_DIR not in sys.path:
    sys.path.insert(0, SERVER_DIR)

import game_protocol  # noqa: E402
import gcloud  # noqa: E402
import proto  # noqa: E402


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class ServerE2ETests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tempdir = tempfile.TemporaryDirectory(prefix="cfdg-test-")
        cls.http_port = free_port()
        cls.game_port = free_port()
        cls.base = f"http://127.0.0.1:{cls.http_port}"
        cls.proc = subprocess.Popen(
            [
                sys.executable,
                os.path.join(SERVER_DIR, "cfdg_server.py"),
                "--host",
                "127.0.0.1",
                "--http-port",
                str(cls.http_port),
                "--game-port",
                str(cls.game_port),
                "--data-dir",
                os.path.join(cls.tempdir.name, "data"),
                "--log-dir",
                os.path.join(cls.tempdir.name, "logs"),
                "--log-level",
                "WARNING",
            ],
            cwd=SERVER_DIR,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.time() + 20
        while time.time() < deadline:
            if cls.proc.poll() is not None:
                raise RuntimeError(f"server exited early with {cls.proc.returncode}")
            try:
                with urllib.request.urlopen(cls.base + "/healthz", timeout=1) as resp:
                    if resp.status == 200:
                        return
            except Exception:
                time.sleep(0.2)
        raise RuntimeError("server did not become healthy in time")

    @classmethod
    def tearDownClass(cls) -> None:
        proc = getattr(cls, "proc", None)
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
        cls.tempdir.cleanup()

    # ------------------------------------------------------------- HTTP helpers
    def http(self, method: str, path: str, body: dict | None = None, token: str | None = None):
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = "Bearer " + token
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = resp.read()
                return resp.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as exc:
            try:
                raw = exc.read()
            finally:
                exc.close()
            try:
                payload = json.loads(raw) if raw else None
            except json.JSONDecodeError:
                payload = raw.decode("utf-8", "replace")
            return exc.code, payload

    # -------------------------------------------------------------- HTTP tests
    def test_healthz(self) -> None:
        status, data = self.http("GET", "/healthz")
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])
        self.assertEqual(data["httpPort"], self.http_port)
        self.assertEqual(data["gamePort"], self.game_port)

    def test_box_account_lifecycle(self) -> None:
        status, login = self.http(
            "POST", "/auth/box/login", {"identifier": "E2E_User", "password": "e2e-pass-123"}
        )
        self.assertEqual(status, 200, login)
        self.assertRegex(login["openid"], r"^cfdg_[0-9a-f]{24}$")
        self.assertGreater(login["expiresAt"], int(time.time() * 1000))
        token = login["token"]

        status, check = self.http("POST", "/auth/box/session/check", {"openid": login["openid"]}, token)
        self.assertEqual(status, 200)
        self.assertTrue(check["valid"])

        status, profile = self.http("GET", "/local/profile", token=token)
        self.assertEqual(status, 200)
        self.assertEqual(profile["openid"], login["openid"])
        self.assertEqual(profile["mode"], "local")

        # Wrong password is rejected and does not issue a token.
        status, bad = self.http(
            "POST", "/auth/box/login", {"identifier": "e2e_user", "password": "wrong-password"}
        )
        self.assertEqual(status, 401)
        self.assertEqual(bad["error"], "INVALID_CREDENTIALS")
        self.assertNotIn("token", bad)

        # Logout revokes the bearer token.
        status, out = self.http("POST", "/auth/box/logout", {"openid": login["openid"]}, token)
        self.assertEqual(status, 200)
        self.assertTrue(out["ok"])
        status, after = self.http("POST", "/auth/box/session/check", {}, token)
        self.assertEqual(status, 401)
        self.assertEqual(after["error"], "INVALID_SESSION")

        # Missing / bogus bearer tokens are rejected.
        status, _ = self.http("GET", "/local/profile")
        self.assertEqual(status, 401)
        status, _ = self.http("GET", "/local/profile", token="not-a-real-token")
        self.assertEqual(status, 401)

    def test_cdn_pointer_is_self_hosted_base_only(self) -> None:
        status, pointer = self.http("GET", "/cfdg/bootstrap/latest.json")
        self.assertEqual(status, 200)
        self.assertEqual(pointer["schema"], 1)
        self.assertEqual(pointer["version"], "1.28.0.10090")
        status, manifest = self.http(
            "GET", f"/cfdg/bootstrap/{pointer['version']}/manifest-{pointer['manifest']}.json"
        )
        self.assertEqual(status, 200)
        self.assertEqual(manifest["files"], [])
        self.assertEqual(manifest["version"], pointer["version"])
        status, image_map = self.http(
            "GET", f"/cfdg/bootstrap/{pointer['version']}/image-map-{pointer['imageMap']}.json"
        )
        self.assertEqual(status, 200)
        self.assertEqual(image_map, {})
        status, _ = self.http("GET", "/cfdg/bootstrap/does-not-exist.json")
        self.assertEqual(status, 404)

    # ------------------------------------------------------------ TGCP helpers
    @staticmethod
    def _recv_frame(sock: socket.socket, buf: bytearray) -> gcloud.Frame:
        while True:
            frame = gcloud.decode(bytes(buf))
            if frame is not None:
                del buf[: frame.frame_len]
                return frame
            chunk = sock.recv(65536)
            if not chunk:
                raise AssertionError("server closed the TCP connection")
            buf.extend(chunk)

    @staticmethod
    def _syn_union(openid: str) -> bytes:
        ident = (
            b"\x00\x00\x03"
            + struct.pack(">I", len(openid) + 1)
            + openid.encode()
            + b"\x00"
            + b"\x00" * 8
        )
        return bytes([2, 3]) + struct.pack(">II", 10000, 101) + ident + b"\x00\x00"

    def _c2s_data(self, sock: socket.socket, key: bytes, msg_type: int, seq: int, body: bytes) -> None:
        game_frame = game_protocol.encode_game_frame(msg_type, seq, body, client_ts=1_700_000_000_000 + seq)
        plain = struct.pack(">I", seq + 2) + game_frame
        encrypted = gcloud.encrypt(key, plain, filler=b"\x42")
        wire = gcloud.encode(
            gcloud.Header(11, 12, gcloud.CMD_DATA, 0, seq + 2),
            gcloud.data_union(11),
            encrypted,
        )
        sock.sendall(wire)

    def test_tgcp_handshake_and_login_sequence(self) -> None:
        openid = "cfdg_e2e_test_openid"
        uid = 7116277387
        sock = socket.create_connection(("127.0.0.1", self.game_port), timeout=6)
        sock.settimeout(6)
        buf = bytearray()
        try:
            syn_frame = gcloud.encode(
                gcloud.Header(11, 12, gcloud.CMD_SYN, 0, 1), self._syn_union(openid), b""
            )
            sock.sendall(syn_frame)

            ack = self._recv_frame(sock, buf)
            self.assertEqual(ack.header.cmd, gcloud.CMD_ACK)
            self.assertEqual(ack.header.seq, 0)
            self.assertEqual(ack.head_union[0], 2)  # key_mode static
            self.assertEqual(ack.head_union[1], 16)
            key = ack.head_union[2:18]
            self.assertEqual(len(key), 16)

            auth_body = gcloud.encrypt(key, b"\x00" * 3, filler=b"\x11")
            sock.sendall(
                gcloud.encode(gcloud.Header(11, 12, gcloud.CMD_AUTH_REQ, 0, 2), b"", auth_body)
            )
            auth_rsp = self._recv_frame(sock, buf)
            ready = self._recv_frame(sock, buf)
            self.assertEqual(auth_rsp.header.cmd, gcloud.CMD_AUTH_RSP)
            self.assertEqual(auth_rsp.header.seq, 1)
            self.assertEqual(ready.header.cmd, gcloud.CMD_READY)
            self.assertEqual(ready.header.seq, 2)
            self.assertEqual(len(ready.body), 65)
            self.assertTrue(ready.body.endswith(bytes(32)))

            def request(msg_type: int, seq: int, body: bytes = b"") -> game_protocol.GameFrame:
                self._c2s_data(sock, key, msg_type, seq, body)
                data = self._recv_frame(sock, buf)
                self.assertEqual(data.header.cmd, gcloud.CMD_DATA, f"after C2S type {msg_type}")
                return game_protocol.decode_game_frame(data.body)

            # Directory service.
            rsp = request(100, 1, proto.string(1, openid) + proto.vint(2, 1))
            self.assertEqual(rsp.header_type, 101)
            self.assertEqual(rsp.seq_id, 1)
            svr = proto.as_dict(proto.first_bytes(proto.as_dict(rsp.body), 1))
            self.assertEqual(proto.first_bytes(svr, 4), str(self.game_port).encode())

            for c2s, s2c in ((2648, 2649), (1521, 1522), (2091, 2092)):
                rsp = request(c2s, 2, b"")
                self.assertEqual(rsp.header_type, s2c)
                self.assertEqual(rsp.body, b"")

            # Login: the server pushes RootAttrNtf (seq 0) before Login_S2C.
            login_body = proto.string(1, openid) + proto.vint(3, uid)
            self._c2s_data(sock, key, 108, 4, login_body)
            root = self._recv_frame(sock, buf)
            self.assertEqual(root.header.cmd, gcloud.CMD_DATA)
            root_msg = game_protocol.decode_game_frame(root.body)
            self.assertEqual(root_msg.header_type, 552)
            self.assertEqual(root_msg.seq_id, 0)
            root_attr = proto.as_dict(proto.first_bytes(proto.as_dict(root_msg.body), 1))
            user_attr = proto.as_dict(proto.first_bytes(root_attr, 1))
            world_info = proto.as_dict(proto.first_bytes(user_attr, 6))
            self.assertEqual(proto.first_varint(world_info, 23), 1)  # bornProvince
            self.assertTrue(proto.first_varint(proto.as_dict(proto.first_bytes(user_attr, 38)), 3))

            # Round 57（D8 根因）：官方登录在 552 之后下发 MilestoneNtf(682)，
            # 客户端 PlayerBaseInfoMgr.OnMilestoneNtf 用它初始化
            # playerBaseInfo.milestoneInfo。
            ms_frame = self._recv_frame(sock, buf)
            ms_msg = game_protocol.decode_game_frame(ms_frame.body)
            self.assertEqual(ms_msg.header_type, 682)
            self.assertEqual(ms_msg.seq_id, 0)
            ms = proto.as_dict(ms_msg.body)
            self.assertEqual(proto.first_varint(ms, 1), 14)
            self.assertEqual(len(ms.get(2, [])), 16)
            self.assertEqual(proto.first_varint(ms, 3), 1)
            self.assertEqual(len(ms.get(4, [])), 44)

            # Round 95（F5）：登录在 682 后追加 MarqueeNtf(551，GM 跑马灯 simpleText)
            mq_frame = self._recv_frame(sock, buf)
            mq_msg = game_protocol.decode_game_frame(mq_frame.body)
            self.assertEqual(mq_msg.header_type, 551)
            self.assertEqual(mq_msg.seq_id, 0)
            mq = proto.as_dict(proto.first_bytes(proto.as_dict(mq_msg.body), 1) or b"")
            self.assertEqual(proto.first_varint(mq, 1), 1)  # MarqueeType.MT_GM
            self.assertIn("重返帝国", (proto.first_bytes(mq, 5) or b"").decode("utf-8"))

            login_rsp_frame = self._recv_frame(sock, buf)
            login_rsp = game_protocol.decode_game_frame(login_rsp_frame.body)
            self.assertEqual(login_rsp.header_type, 109)
            self.assertEqual(login_rsp.seq_id, 4)
            login_d = proto.as_dict(login_rsp.body)
            self.assertEqual(proto.first_varint(login_d, 8), uid)
            self.assertEqual(len(login_d[22]), 10)
            self.assertEqual(proto.first_varint(proto.as_dict(proto.first_bytes(login_d, 23)), 1), 1004)

            # Login also pushes the starter mail list (SyncMailListNtf 182, seq 0).
            mail_frame = self._recv_frame(sock, buf)
            mail_msg = game_protocol.decode_game_frame(mail_frame.body)
            self.assertEqual(mail_msg.header_type, 182)
            self.assertEqual(mail_msg.seq_id, 0)
            mail_d = proto.as_dict(mail_msg.body)
            self.assertEqual(len(mail_d.get(4, [])), 3)  # 3 starter mails
            self.assertEqual(proto.first_varint(mail_d, 2), 3)  # unreadCnt

            # Round 64（D7）：登录附带 ActivityConfigureUpdateNtf(1379) 内联热更
            # story-1004 HeroRecruitGeneralPool_replace.pbin（赛季卡包 201/202/203 行）。
            hf_frame = self._recv_frame(sock, buf)
            hf_msg = game_protocol.decode_game_frame(hf_frame.body)
            self.assertEqual(hf_msg.header_type, 1379)
            hf = proto.as_dict(hf_msg.body)
            hf_cfg = proto.as_dict(proto.first_bytes(hf, 1) or b"")
            self.assertEqual(
                proto.first_bytes(hf_cfg, 1), b"HeroRecruitGeneralPool_replace.pbin"
            )

            # Post-login session init: birth state, heartbeat, selection.
            rsp = request(1279, 5, b"\x08\x00")
            self.assertEqual(rsp.header_type, 1280)
            self.assertEqual(len(proto.as_dict(rsp.body)[1]), 10)

            rsp = request(183, 6, b"")
            self.assertEqual((rsp.header_type, rsp.body), (184, b""))

            rsp = request(1293, 7, b"\x08\x01\x10\x01\x18\x00")
            self.assertEqual(rsp.header_type, 1294)
            self.assertEqual(proto.first_varint(proto.as_dict(rsp.body), 1), 1)

            # Unknown-request fallback: CreateRaidScene (996) -> 997 keeps the
            # stock client from timing out while it is not needed.
            rsp = request(996, 8, b"\x08\x56")
            self.assertEqual(rsp.header_type, 997)
            self.assertEqual(rsp.body, b"")

            # Inner-city building upgrade (141): deduct resources, level +1 and
            # push a fresh RootAttrNtf.
            self._c2s_data(sock, key, 141, 9, proto.vint(1, 1) + proto.vint(2, 1) + proto.vint(3, 18))
            upg_rsp = self._recv_frame(sock, buf)
            upg_msg = game_protocol.decode_game_frame(upg_rsp.body)
            self.assertEqual(upg_msg.header_type, 142)
            self.assertEqual(upg_msg.error_code, 0)
            upg_ntf = self._recv_frame(sock, buf)
            upg_root = proto.as_dict(proto.first_bytes(proto.as_dict(game_protocol.decode_game_frame(upg_ntf.body).body), 1))
            upg_ua = proto.as_dict(proto.first_bytes(upg_root, 1))
            upg_city = proto.as_dict(proto.first_bytes(upg_ua, 5))
            self.assertEqual(proto.first_varint(proto.as_dict(upg_city[2][0]), 3), 11)
            upg_scene = proto.as_dict(proto.first_bytes(upg_root, 9))
            upg_res = proto.as_dict(proto.first_bytes(upg_scene, 6))
            stocks = {proto.first_varint(proto.as_dict(r), 1): proto.first_varint(proto.as_dict(r), 11) for r in upg_res[3]}
            self.assertEqual(stocks[1], 1_200_000)  # wood: 1.5M - 300k

            # Scheduled upgrade on a queue slot (no one-click): 141 -> 142 + 552,
            # the response state carries an idle/busy slot pair and the event.
            self._c2s_data(sock, key, 141, 11, proto.vint(1, 4))
            q_rsp = game_protocol.decode_game_frame(self._recv_frame(sock, buf).body)
            self.assertEqual(q_rsp.header_type, 142)
            self.assertEqual(q_rsp.error_code, 0)
            q_ntf = game_protocol.decode_game_frame(self._recv_frame(sock, buf).body)
            self.assertEqual(q_ntf.header_type, 552)
            q_root = proto.as_dict(proto.first_bytes(proto.as_dict(q_ntf.body), 1))
            q_ua = proto.as_dict(proto.first_bytes(q_root, 1))
            q_queue = proto.as_dict(proto.first_bytes(q_ua, 28))
            # The build queue slots are CQT_Building(1); cityQueue also carries
            # CQT_BuildingReady(72) appointment slots.
            slots = [
                s for s in (proto.as_dict(q) for q in q_queue[1])
                if proto.first_varint(s, 2) == 1
            ]
            self.assertEqual(len(slots), 2)
            self.assertEqual(proto.first_varint(slots[0], 4), 4)  # occupiedBuildingId
            self.assertEqual(proto.first_varint(slots[1], 3), 0)  # CityQueueState.Idle = 0
            self.assertEqual(proto.first_varint(slots[1], 2), 1)  # slot type = CQT_Building
            events = [proto.as_dict(e) for e in q_queue[2]]
            self.assertEqual(len(events), 1)
            common = proto.as_dict(proto.first_bytes(events[0], 2))
            self.assertEqual(proto.first_varint(common, 5), 4)
            self.assertGreater(proto.first_varint(common, 3), proto.first_varint(common, 1))
            q_city = proto.as_dict(proto.first_bytes(q_ua, 5))
            mill = proto.as_dict(q_city[2][3])
            self.assertEqual(proto.first_varint(mill, 3), 10)
            self.assertEqual(proto.first_varint(mill, 9), 1)  # tmpLevel = pending "+N" level

            # Finish the queued upgrade immediately: 145 -> 146 + RootAttrNtf.
            self._c2s_data(sock, key, 145, 12, proto.vint(1, 1))
            fin_rsp = game_protocol.decode_game_frame(self._recv_frame(sock, buf).body)
            self.assertEqual(fin_rsp.header_type, 146)
            self.assertEqual(fin_rsp.error_code, 0)
            fin_ntf = game_protocol.decode_game_frame(self._recv_frame(sock, buf).body)
            self.assertEqual(fin_ntf.header_type, 552)
            fin_root = proto.as_dict(proto.first_bytes(proto.as_dict(fin_ntf.body), 1))
            fin_ua = proto.as_dict(proto.first_bytes(fin_root, 1))
            fin_city = proto.as_dict(proto.first_bytes(fin_ua, 5))
            self.assertEqual(proto.first_varint(proto.as_dict(fin_city[2][3]), 3), 11)

            # Creating a new building (143) returns its id (144) and pushes state.
            pos = proto.float32(1, 5.0) + proto.float32(2, 0.0) + proto.float32(3, 6.0)
            create_body = proto.vint(1, 202) + proto.message(2, pos) + proto.vint(3, 0)
            self._c2s_data(sock, key, 143, 13, create_body)
            cr_rsp = game_protocol.decode_game_frame(self._recv_frame(sock, buf).body)
            self.assertEqual(cr_rsp.header_type, 144)
            self.assertEqual(proto.first_varint(proto.as_dict(cr_rsp.body), 1), 11)
            self._recv_frame(sock, buf)  # RootAttrNtf

            # Client-side heartbeat keeps the connection alive.
            rsp = request(183, 14, b"")
            self.assertEqual(rsp.header_type, 184)
        finally:
            sock.close()


if __name__ == "__main__":
    unittest.main()
