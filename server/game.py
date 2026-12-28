"""TCP game endpoint for the CFDG local backend.

The stock GCloud connector first performs the "legacy" 0x3366 TGCP handshake
(SYN -> ACK -> AUTH_REQ -> AUTH_RSP -> READY).  After that, DATA (0x4013)
frames carry the game's own protobuf messages, which are dispatched to
``game_logic``.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any

import gcloud
import game_logic
import game_protocol
import hero_hunt
import player_data
import world


log = logging.getLogger("cfdg.game")


class GameServer:
    def __init__(
        self,
        host: str,
        port: int,
        capture_dir: str | None = None,
        *,
        ack_body_mode: str = "empty",
        seq_start: int = 0,
        advertise_host: str | None = None,
        advertise_port: int | None = None,
        data_dir: str | None = None,
    ) -> None:
        self.host = host
        self.port = port
        # Address placed into DirGetAllSvrList / DirGetPlatFriend responses.
        if advertise_host:
            self.svr_ip = advertise_host
        elif host in ("0.0.0.0", "::", ""):
            self.svr_ip = "127.0.0.1"
        else:
            self.svr_ip = host
        self.svr_port = advertise_port or port
        self.player_store = player_data.PlayerStore(data_dir or Path(__file__).with_name("data"))
        self.capture_dir = Path(capture_dir) if capture_dir else None
        self.ack_body_mode = ack_body_mode
        self.seq_start = seq_start
        self._server: asyncio.AbstractServer | None = None
        self._watch_task: asyncio.Task[Any] | None = None
        self._tick_task: asyncio.Task[Any] | None = None
        self._peers: dict[int, tuple[gcloud.LegacySession, game_logic.PeerState, asyncio.StreamWriter]] = {}
        self._connections = 0
        if self.capture_dir:
            self.capture_dir.mkdir(parents=True, exist_ok=True)

    async def start(self) -> None:
        self._server = await asyncio.start_server(
            self._handle_client, self.host, self.port, reuse_address=True
        )
        for sock in self._server.sockets or []:
            log.info(
                "game endpoint listening on %s:%s", sock.getsockname()[0], sock.getsockname()[1]
            )
        self._watch_task = asyncio.create_task(self._watch_dev_push())
        self._tick_task = asyncio.create_task(self._tick_loop())

    async def _tick_loop(self) -> None:
        """Periodic economy tick: accrue resources and push RootAttrNtf if changed."""
        import os
        interval = float(os.environ.get("CFDG_TICK_SECONDS", "30"))
        if interval <= 0:
            return
        while True:
            try:
                # Sleep in <=1s slices: an idle server only runs the economy tick
                # every `interval` seconds, but as soon as a peasant/soldier
                # training queue is created mid-interval we wake within 1s so
                # the first soldiers/peasants are gathered on time (previously
                # the first tick could be delayed by up to the full 30s).
                waited = 0.0
                while waited < interval:
                    step = min(1.0, interval - waited)
                    await asyncio.sleep(step)
                    waited += step
                    active = False
                    for _conn_id, (_session, _state, _writer) in list(self._peers.items()):
                        p = _state.player
                        if p is not None and (
                            getattr(p, "peasant_train_queue", None)
                            or getattr(p, "soldier_train_queue", None)
                            or getattr(p, "castle_tech_queue", None)
                        ):
                            active = True
                            break
                        if _state.uid > 0 and hero_hunt.pending_march_count(_state.uid) > 0:
                            active = True
                            break
                    if active:
                        break
                await self._tick_once()
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("economy tick failed")

    async def _tick_once(self) -> None:
        now = int(time.time() * 1000)
        for conn_id, (session, state, writer) in list(self._peers.items()):
            if state.uid <= 0 or state.player is None:
                continue
            player = state.player
            changed = player_data.settle_resources(player, now)
            completed = player_data.finish_due_queues(player, now)
            trained = player_data.advance_peasant_training(player, now)
            soldier_trained = player_data.advance_soldier_training(player, now)
            castle_done = player_data.advance_castle_tech(player, now)
            # Round 68（G4）：到期行军结算（打野）→ 先推送 1028/994/1415，再推 552（含新经验/道具/铜币）。
            arrived = hero_hunt.advance_due_marches(player, state.uid, now_ms=now)
            # Round 77（G4）：可选的行军位置 994 推送（posAttr/dstPoint/pathPoint 终点=当前点）。
            # 默认关闭：正确 tick 域下客户端已自行按 moveAttr 插值并移动（Round 77 实机），
            # 若同时逐秒覆盖 endTick=now 会让 OnRefresh_moveComponent 走 OnMoveEnd，可能干扰移动；
            # CFDG_MARCH_POSITION_UPDATES=1 可开启做对照/兜底。
            position_updates: list[tuple[int, int, int]] = []
            import os as _os

            if str(_os.environ.get("CFDG_MARCH_POSITION_UPDATES", "0") or "0").strip() in ("1", "true", "on"):
                try:
                    mstate = hero_hunt.default_store().get(state.uid)
                    for m in hero_hunt.pending_marches(mstate):
                        pos = world.march_current_position(m, now)
                        if pos is None:
                            continue
                        mid = int(m.get("marchId", 0) or 0)
                        if mid <= 0:
                            continue
                        ent = world.build_march_world_entity(player, m, now_ms=now, cur=pos)
                        ntf = world.build_world_entity_ntf(player, [(mid, ent)])
                        frame = game_protocol.encode_game_frame(world.WORLD_ENTITY_NTF, 0, ntf)
                        writer.write(session.data(frame))
                        await writer.drain()
                        position_updates.append((mid, int(pos[0]), int(pos[1])))
                except Exception:
                    log.exception("march position update failed")
            if (
                not changed
                and not completed
                and not trained
                and not soldier_trained
                and not castle_done
                and not arrived
            ):
                continue
            if position_updates:
                log.info("tick: march position updates %s", position_updates)
            self.player_store.save(player)
            for march, outcome, notes in arrived:
                log.info(
                    "tick: march %d arrived target=%d won=%s heroes=%s exp=%d items=%s first=%s copper=%d",
                    int(march.get("marchId", 0) or 0),
                    int(outcome.entity_id),
                    bool(outcome.won),
                    outcome.hero_ids,
                    outcome.hero_exp,
                    outcome.items,
                    outcome.first_kill,
                    outcome.copper,
                )
                for n in notes:
                    nframe = game_protocol.encode_game_frame(n.msg_type, 0, n.body)
                    try:
                        writer.write(session.data(nframe))
                        await writer.drain()
                    except Exception:
                        break
                # Round 70：到达后删除行军的 WET_Army 实体（entityId=marchId）。
                try:
                    mframe = game_protocol.encode_game_frame(
                        world.WORLD_ENTITY_NTF,
                        0,
                        hero_hunt.build_world_entity_delete_ntf(
                            [int(march.get("marchId", 0) or 0)], hero_hunt.MOCR_DEFAULT
                        ),
                    )
                    writer.write(session.data(mframe))
                    await writer.drain()
                except Exception:
                    pass
            frame = game_protocol.encode_game_frame(
                game_logic.ROOT_ATTR_NTF, 0, player_data.build_root_attr_ntf(player)
            )
            try:
                writer.write(session.data(frame))
                await writer.drain()
            except Exception:
                continue
            if completed:
                log.info(
                    "tick: build queue completed for client #%d: %s",
                    conn_id,
                    [(e.get("building_id"), e.get("target_level")) for e in completed],
                )
            if trained:
                log.info(
                    "tick: peasant training completed for client #%d: %s",
                    conn_id,
                    [(e.get("total"),) for e in trained],
                )
            if soldier_trained:
                log.info(
                    "tick: soldier training progressed for client #%d: %s",
                    conn_id,
                    [
                        (e.get("id"), e.get("soldier_id"), e.get("trained"), e.get("gather_num"), e.get("soldier_num"))
                        for e in soldier_trained
                    ],
                )
            if castle_done:
                log.info(
                    "tick: castle tech completed for client #%d: %s",
                    conn_id,
                    [(e.get("tech_id"), e.get("level")) for e in castle_done],
                )
            if changed:
                log.info(
                    "tick: resources settled for client #%d: %s",
                    conn_id,
                    {k: int(v.get("stock", 0)) for k, v in player.resources.items()},
                )

    async def _watch_dev_push(self) -> None:
        """Development helper: when data/push_root_attr.flag appears, reload all
        player saves from disk and re-push RootAttrNtf to connected clients."""
        flag = self.player_store.dir.parent / "push_root_attr.flag"
        hotfix_flag = self.player_store.dir.parent / "push_hotfix.flag"
        while True:
            try:
                if flag.exists():
                    try:
                        flag.unlink()
                    except OSError:
                        pass
                    await self._push_root_attr_all()
                if hotfix_flag.exists():
                    try:
                        spec = hotfix_flag.read_text(encoding="utf-8").strip()
                    except OSError:
                        spec = ""
                    try:
                        hotfix_flag.unlink()
                    except OSError:
                        pass
                    await self._push_hotfix_all(spec)
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("dev push watcher failed")
            await asyncio.sleep(0.5)

    async def _push_hotfix_all(self, spec: str) -> None:
        """Dev helper: push ActivityConfigureUpdateNtf(1379) carrying an inline
        ActivityConfigureUpdate{filename,checksum,content,compress}.

        ``spec`` = ``"<mode>|<filename>"`` (mode: raw|lz4).  The client's
        UpdateConfigMgr._OnActivityConfigureUpdateNtfHandler writes the content
        via FileUncompressAndSave(content, _GetFileFullPath(filename), checksum)
        and reloads the config (NotifyCfgPbinUpdateEnd).  Used to deliver the
        story-1004 HeroRecruitGeneralPool_replace.pbin with season pools
        201/202/203 without manually patching the device.
        """
        import hashlib

        import proto

        hotfix_file = Path(__file__).with_name("hotfix") / "HeroRecruitGeneralPool_replace.pbin"
        raw = hotfix_file.read_bytes()
        parts = [p.strip() for p in (spec or "").split("|")]
        mode = (parts[0] if parts else "") or "raw"
        checksum_kind = (parts[1] if len(parts) > 1 else "") or "md5"
        filename = (
            parts[2]
            if len(parts) > 2 and parts[2]
            else "pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin"
        )
        content = raw
        try:
            import lz4.block  # type: ignore

            if mode == "lz4":
                content = lz4.block.compress(raw, store_size=True)
            elif mode == "lz4ns":
                content = lz4.block.compress(raw, store_size=False)
            elif mode == "lz4be":
                content = len(raw).to_bytes(4, "big") + lz4.block.compress(
                    raw, store_size=False
                )
            elif mode == "lz4le":
                content = len(raw).to_bytes(4, "little") + lz4.block.compress(
                    raw, store_size=False
                )
            elif mode == "frame":
                import lz4.frame  # type: ignore

                content = lz4.frame.compress(raw)
        except Exception:
            log.exception("hotfix: %s compress failed; fallback raw", mode)
            content = raw
        if checksum_kind == "sha1":
            checksum = hashlib.sha1(raw).hexdigest()
        else:
            checksum = hashlib.md5(raw).hexdigest()
        cfg = (
            proto.string(1, filename)
            + proto.string(2, checksum)
            + proto.message(3, content)
            + proto.boolean(4, False)
        )
        body = proto.message(1, cfg)
        for conn_id, (session, state, writer) in list(self._peers.items()):
            if state.uid <= 0:
                continue
            frame = game_protocol.encode_game_frame(1379, 0, body)
            try:
                writer.write(session.data(frame))
                await writer.drain()
            except Exception:
                continue
            log.info(
                "dev push: ActivityConfigureUpdateNtf(1379) -> client #%d (%d frame bytes, mode=%s, file=%s, md5=%s, content=%d)",
                conn_id,
                len(frame),
                mode,
                filename,
                checksum,
                len(content),
            )

    async def _push_root_attr_all(self) -> None:
        for conn_id, (session, state, writer) in list(self._peers.items()):
            if state.uid <= 0:
                continue
            player = self.player_store.reload(state.uid)
            if player is None:
                continue
            state.player = player
            frame = game_protocol.encode_game_frame(
                game_logic.ROOT_ATTR_NTF, 0, player_data.build_root_attr_ntf(player)
            )
            data_frame = session.data(frame)
            try:
                writer.write(data_frame)
                await writer.drain()
            except Exception:
                continue
            log.info("dev push: RootAttrNtf -> client #%d (%d bytes)", conn_id, len(frame))

    async def stop(self) -> None:
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()
            self._server = None
        if self._watch_task is not None:
            self._watch_task.cancel()
            try:
                await self._watch_task
            except (asyncio.CancelledError, Exception):
                pass
            self._watch_task = None
        if self._tick_task is not None:
            self._tick_task.cancel()
            try:
                await self._tick_task
            except (asyncio.CancelledError, Exception):
                pass
            self._tick_task = None

    async def _handle_client(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        self._connections += 1
        conn_id = self._connections
        peer = writer.get_extra_info("peername")
        log.info("game client #%d connected from %s", conn_id, peer)
        capture_path = None
        if self.capture_dir:
            capture_path = self.capture_dir / f"game-{int(time.time() * 1000)}-{conn_id}.jsonl"

        session: gcloud.LegacySession | None = None
        state = game_logic.PeerState()
        state.svr_ip = self.svr_ip
        state.svr_port = str(self.svr_port)
        state.store = self.player_store
        buffer = bytearray()

        def record(direction: str, payload: bytes, **extra: Any) -> None:
            if capture_path is None:
                return
            item: dict[str, Any] = {
                "ts": int(time.time() * 1000),
                "dir": direction,
                "len": len(payload),
                "hex": payload.hex(),
            }
            item.update(extra)
            with capture_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(item, separators=(",", ":")) + "\n")

        async def send_replies(gcloud_session: gcloud.LegacySession, msg: game_protocol.GameFrame) -> None:
            replies = game_logic.handle_message(state, msg)
            for reply in replies:
                frame = game_protocol.encode_game_frame(
                    reply.msg_type,
                    0 if reply.ntf else msg.seq_id,
                    reply.body,
                    client_ts=None if reply.ntf else msg.client_ts,
                    error_code=reply.error_code,
                    error_msg=reply.error_msg,
                    tag=reply.tag,
                )
                data_frame = gcloud_session.data(frame)
                writer.write(data_frame)
                await writer.drain()
                record("s2c-data", data_frame, type=reply.msg_type)
                log.info(
                    "client #%d sent %s S2C type=%d (%d bytes)%s%s",
                    conn_id,
                    game_logic.S2C_NAMES.get(reply.msg_type, "?"),
                    reply.msg_type,
                    len(frame),
                    f" note={reply.note}" if reply.note else "",
                    f" hex={frame.hex()}" if len(frame) <= 400 else "",
                )

        try:
            while True:
                try:
                    data = await asyncio.wait_for(reader.read(65536), timeout=180)
                except asyncio.TimeoutError:
                    log.info("game client #%d idle for 180s", conn_id)
                    break
                if not data:
                    break
                record("c2s-raw", data)
                buffer.extend(data)
                while True:
                    try:
                        frame = gcloud.decode(bytes(buffer))
                    except gcloud.GcpError as exc:
                        log.warning("game client #%d bad frame: %s", conn_id, exc)
                        record("error", b"", error=str(exc))
                        return
                    if frame is None:
                        break
                    del buffer[: frame.frame_len]
                    if session is None:
                        if frame.header.cmd != gcloud.CMD_SYN:
                            log.warning(
                                "game client #%d expected SYN, got %#x",
                                conn_id,
                                frame.header.cmd,
                            )
                            return
                        syn = gcloud.parse_syn(frame)
                        log.info(
                            "client #%d SYN pack=%d version=%d key_mode=%d enc=%d service=%d client=%d ident=%s extra=%s",
                            conn_id,
                            frame.header.pack_version,
                            frame.header.version,
                            syn.key_mode,
                            syn.enc_method,
                            syn.service_id,
                            syn.client_type,
                            syn.ident.as_text(),
                            syn.ident.rest.hex(),
                        )
                        record("syn", frame.head_union, ident=syn.ident.as_text())
                        session = gcloud.LegacySession(
                            frame,
                            syn,
                            seq_start=self.seq_start,
                            ack_body_mode=self.ack_body_mode,
                        )
                        self._peers[conn_id] = (session, state, writer)
                        ack = session.ack()
                        writer.write(ack)
                        await writer.drain()
                        record("s2c-ack", ack)
                        log.info("client #%d sent TGCP ACK (%d bytes)", conn_id, len(ack))
                        continue
                    try:
                        plain = session.open(frame.body)
                    except gcloud.GcpError as exc:
                        log.warning(
                            "client #%d decrypt failed cmd=%#x: %s (body=%s)",
                            conn_id,
                            frame.header.cmd,
                            exc,
                            frame.body[:64].hex(),
                        )
                        record(
                            "decrypt-error",
                            frame.body,
                            cmd=hex(frame.header.cmd),
                            error=str(exc),
                        )
                        continue
                    log.info(
                        "client #%d cmd=%#x seq=%d enc=%d body=%d plain=%d %s",
                        conn_id,
                        frame.header.cmd,
                        frame.header.seq,
                        frame.header.encrypted,
                        len(frame.body),
                        len(plain),
                        plain[:160].hex(),
                    )
                    record(
                        "c2s",
                        plain,
                        cmd=hex(frame.header.cmd),
                        seq=frame.header.seq,
                    )
                    if frame.header.cmd == gcloud.CMD_AUTH_REQ:
                        # Keep the auth request visible but do not require any
                        # particular token format: the Box identity was already
                        # authenticated by /auth/box/login.
                        auth_rsp = session.auth_rsp()
                        ready = session.ready()
                        writer.write(auth_rsp)
                        writer.write(ready)
                        await writer.drain()
                        record("s2c-auth_rsp", auth_rsp)
                        record("s2c-ready", ready)
                        log.info("client #%d sent AUTH_RSP + READY", conn_id)
                    elif frame.header.cmd == gcloud.CMD_DATA:
                        if len(plain) < 4:
                            log.warning("client #%d short DATA payload", conn_id)
                            continue
                        data_seq = int.from_bytes(plain[:4], "big")
                        app_payload = plain[4:]
                        log.info(
                            "client #%d DATA tgcpSeq=%d app=%d %s",
                            conn_id,
                            data_seq,
                            len(app_payload),
                            app_payload[:48].hex(),
                        )
                        try:
                            msg = game_protocol.decode_game_frame(app_payload)
                        except Exception as exc:
                            log.warning("client #%d game frame decode failed: %s", conn_id, exc)
                            continue
                        log.info(
                            "client #%d CSHeader type=%d(%s) seq=%d err=%d body=%d %s",
                            conn_id,
                            msg.header_type,
                            game_logic._name(msg.header_type),
                            msg.seq_id,
                            msg.error_code,
                            len(msg.body),
                            msg.body[:200].hex(),
                        )
                        await send_replies(session, msg)
                    elif frame.header.cmd in (gcloud.CMD_STOP,):
                        return
        except (ConnectionError, asyncio.CancelledError):
            pass
        except Exception:
            log.exception("game client #%d failed", conn_id)
        finally:
            self._peers.pop(conn_id, None)
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:
                pass
            log.info("game client #%d disconnected", conn_id)
