"""Wire → model mappers.

proto3 cannot express "unset" for a scalar, so the generated messages hand back
`0` and `""` for both "absent" and "genuinely zero/empty". **A blanket
zero-to-null rule is wrong**: `ssh_port: 0` means "not allocated" while
`auto_suspend_timeout_secs: 0` means "disabled". Only the proto comments tell
them apart, which is why these are hand-written per resource.

Every function here is pure — the sync and async clients share all of it.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from . import spec as _spec

from .models import (
    Account,
    AgentCloseResult,
    AgentDelivery,
    AgentEvent,
    AgentFinishReason,
    AgentInterruptResult,
    AgentLogin,
    AgentLoginMethod,
    AgentLoginResult,
    AgentLoginStart,
    AgentMessage,
    AgentMessageDelta,
    AgentPlan,
    AgentPlanItem,
    AgentRun,
    AgentRunStartedBy,
    AgentRunUsage,
    AgentRunsPage,
    AgentSendResult,
    AgentSession,
    AgentSessionState,
    AgentThinkingDelta,
    AgentToolFinished,
    AgentToolKind,
    AgentToolOutput,
    AgentToolStarted,
    AgentTurnFinished,
    AgentTurnStarted,
    AgentUsage,
    AgentUserMessage,
    ApiKey,
    Backup,
    BackupSchedule,
    Billing,
    Checkpoint,
    ClusterConfig,
    ComputerActionResult,
    ComputerPoint,
    CreatedApiKey,
    CreatedCheckpoint,
    CreatedDisk,
    CreatedOrg,
    CreatedProxy,
    CreatedSnapshot,
    CustomDomain,
    Disk,
    DirEntry,
    DirListing,
    DiskAttachment,
    ElsewhereItem,
    EnvVar,
    ExposedPort,
    FsEntry,
    FsEntryType,
    Harness,
    BillingActivityEntry,
    BillingActivityPage,
    Machine,
    MachineToken,
    MachineAccess,
    MachineIdle,
    MachineNetworking,
    MachinePackage,
    MachineRdp,
    MachineSpecChange,
    MachineSpecUpdate,
    MachineRequirement,
    MachineResources,
    MachineSource,
    MachineUsage,
    MachineUsageReport,
    Org,
    OrgBotProtectionDefault,
    OrgBotProtectionDefaultResult,
    OrgDomain,
    OrgIdleIgnoreOutboundDefault,
    OrgIdleIgnoreOutboundDefaultResult,
    OrgInvite,
    MachineLimitRequest,
    OrgMachineDefaults,
    OrgMachineLimit,
    OrgMember,
    OrgMemberMachine,
    OrgMembers,
    OrgProxyAuthDefault,
    OrgRdpDefault,
    OrgRdpDefaultResult,
    OrgRef,
    OrgSnapshotVersionsKeep,
    OrgSnapshotVersionsKeepResult,
    OrgUsage,
    Proxy,
    ProxyAuth,
    RdpPassword,
    Region,
    RegionCount,
    ResizeResult,
    Screenshot,
    Secret,
    Snapshot,
    SnapshotCurrentVersion,
    SnapshotVersion,
    StateSeconds,
    Team,
    TeamMember,
    UsagePeriod,
    UsageRates,
)


def _text(value: str) -> str | None:
    """Empty string as absent."""
    return value or None


def _epoch(seconds: int) -> datetime | None:
    """Epoch seconds → aware datetime. 0 = never/unset."""
    if not seconds:
        return None
    return datetime.fromtimestamp(seconds, tz=timezone.utc)


def _epoch_always(seconds: int) -> datetime:
    """Epoch seconds → aware datetime, for fields the server always sets."""
    return datetime.fromtimestamp(seconds, tz=timezone.utc)


def _epoch_ms(millis: int) -> datetime | None:
    """Epoch MILLISECONDS → aware datetime. 0 = it never happened."""
    if not millis:
        return None
    return datetime.fromtimestamp(millis / 1000, tz=timezone.utc)


def _epoch_ms_always(millis: int) -> datetime:
    """Epoch MILLISECONDS → aware datetime, for fields the server always sets."""
    return datetime.fromtimestamp(millis / 1000, tz=timezone.utc)


# ── Machines ─────────────────────────────────────────────────────────


def _desktop_url(name: str, console_origin: str) -> str:
    """`<console>/desktop/<name>`, or "" when the console origin is unknown."""
    return f"{console_origin}/desktop/{name}" if console_origin else ""


def _machine_url(name: str, domain: str) -> str:
    """`https://<name>.<domain>`, or "" when the domain is not known yet."""
    return f"https://{name}.{domain}" if domain else ""


# The built-in account a Windows machine's RDP signs in as. `GetVm` does not
# carry it; `ResetRdpPassword` names it too.
_RDP_USER = "Administrator"


def machine_rdp(msg) -> MachineRdp | None:
    """A Windows machine's RDP connection details; None for any other machine.
    No password: the server never sends one here."""
    if msg.os != "windows":
        return None
    return MachineRdp(
        host=f"{msg.name}.{msg.access_domain}" if msg.access_domain else "",
        # 0 = not allocated, never a real port.
        port=msg.rdp_port or None,
        user=_RDP_USER,
        # Inverted on the wire, like `ssh_disabled`.
        enabled=not msg.rdp_disabled,
        password_set=msg.rdp_password_set,
    )


def rdp_password(msg) -> RdpPassword:
    return RdpPassword(password=msg.password, user=msg.user or _RDP_USER)


def machine_source(msg) -> MachineSource | None:
    """An unset `VmSource` is how the wire says "standalone" — not a kind."""
    if not msg.HasField("source_info"):
        return None
    src = msg.source_info
    return MachineSource(
        kind=src.kind,
        name=src.name,
        # A fork has no version; the wire sends 0 for it.
        version=src.version or None,
        id=_text(src.id),
    )


def machine(msg, console_origin: str = "", region: str | None = None) -> Machine:
    """`region` is where the machine was listed from, for a server that does
    not say (one that predates regions)."""
    # `billing_org`/`billing_org_id` name the machine's org whether or not it
    # is shared. `org`/`org_id` are the same org, blanked when it is private —
    # so they answer "is it shared", and nothing else.
    org_ref = (
        OrgRef(id=msg.billing_org_id, name=msg.billing_org)
        if (msg.billing_org or msg.billing_org_id)
        else None
    )
    return Machine(
        id=msg.vm_id,
        name=msg.name,
        status=msg.status,
        image_ref=msg.image_ref,
        restart_policy=_text(msg.restart_policy),
        created_at=_epoch(msg.created_at),
        # NOT nulled: the server's effective sizing, always concrete.
        resources=MachineResources(
            vcpu=msg.vcpu,
            memory_bytes=msg.memory_bytes,
            disk_bytes=msg.disk_bytes,
        ),
        org=org_ref,
        shared=bool(msg.org or msg.org_id),
        networking=MachineNetworking(
            networks=list(msg.networks), isolated=msg.isolated
        ),
        egress_allow=list(msg.egress_allow),
        labels=dict(msg.labels),
        access=MachineAccess(
            # 0 = not yet allocated, never a real port.
            ssh_port=msg.ssh_port or None,
            domain=msg.access_domain,
            url=_machine_url(msg.name, msg.access_domain),
            desktop_url=_desktop_url(msg.name, console_origin),
            custom_domains=[custom_domain(d) for d in msg.custom_domains],
        ),
        # 0 is MEANINGFUL here — disabled, not unset. Do not null it.
        idle=MachineIdle(
            suspend_after=msg.auto_suspend_timeout_secs,
            hibernate_after=msg.auto_hibernate_timeout_secs,
            destroy_after=msg.auto_destroy_timeout_secs,
        ),
        bot_protection=msg.bot_protection,
        # A server that predates the mode sends only the bool, whose true
        # only ever meant sleep-only.
        bot_protection_mode=msg.bot_protection_mode
        or ("sleep_only" if msg.bot_protection else "off"),
        idle_ignore_outbound=msg.idle_ignore_outbound,
        # Inverted on the wire, so a server that predates it reads as on.
        ssh=not msg.ssh_disabled,
        # A server from before Windows machines sends "": every machine it
        # has is Linux.
        os=msg.os or "linux",
        rdp=machine_rdp(msg),
        delete_at=_epoch_ms(msg.delete_at_ms),
        delete_after_cron=msg.delete_after_cron or None,
        source=machine_source(msg),
        hibernated_at=_epoch_ms(msg.hibernated_at_ms),
        last_connected_at=_epoch_ms(msg.last_connected_ms),
        boot_time_ms=msg.boot_time_ms or None,
        spec=_spec.from_wire(msg.spec, msg.HasField("spec")),
        created_spec=_spec.from_wire(msg.created_spec, msg.HasField("created_spec")),
        created_by=msg.created_by or None,
        created_by_name=msg.created_by_name or None,
        requirements=[machine_requirement(r) for r in msg.requirements],
        packages=[machine_package(p) for p in msg.packages],
        region=msg.region or region or None,
    )


def machine_package(msg) -> MachinePackage:
    return MachinePackage(
        command=msg.command,
        state=msg.state
        if msg.state in ("pending", "running", "done", "failed", "skipped")
        else "pending",
        exit_code=msg.exit_code if msg.HasField("exit_code") else None,
        output_tail=msg.output_tail,
        reason=msg.reason or None,
        started_at=_epoch_ms(msg.started_at_ms),
        finished_at=_epoch_ms(msg.finished_at_ms),
    )


def machine_requirement(msg) -> MachineRequirement:
    return MachineRequirement(
        kind="agent" if msg.kind == "agent" else "connection",
        name=msg.name,
        scope="shared" if msg.scope == "shared" else "personal",
        tag=msg.tag or None,
        met=msg.met,
        can_fix=msg.can_fix,
        reason=msg.reason or None,
    )


def machine_from_created(msg) -> Machine:
    """`CreateVmResponse` / `ForkVmResponse` → a partial :class:`Machine`.

    These responses answer before placement finishes and carry far fewer fields
    than `GetVmResponse`. `create`/`fork` re-read the machine to fill in the
    rest; this is the fallback for when that read fails.
    """
    return Machine(
        id=msg.vm_id,
        name=msg.name,
        status=msg.status,
        image_ref=msg.image,
        restart_policy=None,
        created_at=None,
        # Zeros here mean "not reported by this response", not "sized at zero".
        resources=MachineResources(vcpu=0, memory_bytes=0, disk_bytes=0),
        org=None,
        shared=False,
        # Not reported by these responses — `create`/`fork` re-read the
        # machine, so this fallback only shows when that read failed.
        networking=MachineNetworking(networks=[], isolated=False),
        egress_allow=[],
        # Not reported by these responses; the re-read fills them in.
        labels={},
        access=MachineAccess(
            ssh_port=None, domain="", url="", desktop_url="", custom_domains=[]
        ),
        idle=MachineIdle(suspend_after=0, hibernate_after=0, destroy_after=0),
        # Not reported by these responses. A new machine starts protected;
        # which mode is the cluster's choice, so it stays unknown here.
        bot_protection=True,
        bot_protection_mode=None,
        # Not reported by these responses either. False here means "not
        # known", not "off": the org default or the fork's source may have
        # set it.
        idle_ignore_outbound=False,
        # Not reported either. True here means "not known": the fork's
        # source or the snapshot may have had SSH off.
        ssh=True,
        # Not reported either: `os` keeps its default and `rdp` its None, so
        # a Windows machine shows as one only once it is read back.
        source=None,
        hibernated_at=None,
        last_connected_at=None,
        boot_time_ms=None,
    )


def exposed_port(msg) -> ExposedPort:
    return ExposedPort(
        machine_id=msg.vm_id,
        machine_name=msg.vm_name,
        dns=msg.dns,
        public_port=msg.public_port,
        machine_port=msg.vm_port,
        protocol=msg.protocol,
    )


def proxy(msg) -> Proxy:
    return Proxy(
        name=_text(msg.name),
        machine_id=msg.vm_id,
        machine_name=msg.vm_name,
        domain=msg.domain,
        # `effective_port` is what traffic lands on; `port` is only what is
        # stored, and reads 0 for an auto proxy that has been detected.
        port=msg.effective_port,
        port_mode=msg.port_mode,
        is_default=msg.is_default,
        **_proxy_sign_in(msg),
        auth_preflight=msg.auth_preflight,
    )


def _proxy_sign_in(msg) -> dict:
    """A proxy's `auth` / `auth_setting` / `auth_source`, from a `ProxyInfo`
    or a `CreateProxyResponse`. A server from before sign-in on proxies sends
    neither setting: all of its proxies serve without one, as an inheriting
    proxy does under an org default that is off."""
    return {
        "auth": msg.auth,
        "auth_setting": msg.auth_setting or "inherit",
        "auth_source": msg.auth_source or "org",
    }


def proxy_auth(msg) -> ProxyAuth:
    """`SetProxyAuthResponse`: the route's sign-in as it now resolves."""
    return ProxyAuth(
        auth=msg.auth,
        auth_setting=msg.auth_setting,
        auth_source=msg.auth_source,
        auth_preflight=msg.auth_preflight,
    )


def created_proxy(msg) -> CreatedProxy:
    """`CreateProxyResponse` confirms the subdomain, the port it points at and
    its sign-in."""
    return CreatedProxy(name=msg.name, port=msg.port, **_proxy_sign_in(msg))


def checkpoint(msg) -> Checkpoint:
    return Checkpoint(
        id=msg.checkpoint_id,
        name=msg.name,
        status=msg.status,
        size_bytes=msg.size_bytes,
        created_at=_epoch_ms_always(msg.created_at),
        created_by=_text(msg.created_by),
        available=msg.available,
    )


def created_checkpoint(msg) -> CreatedCheckpoint:
    return CreatedCheckpoint(id=msg.checkpoint_id, name=msg.name, status=msg.status)


# ── Backups (disaster recovery) ─────────────────────────────────────────


def backup_schedule(msg) -> BackupSchedule | None:
    """`GetBackupScheduleResponse` — `enabled=False` means no schedule (off)."""
    if not msg.enabled:
        return None
    return BackupSchedule(
        schedule_kind=msg.schedule_kind,
        schedule_value=msg.schedule_value,
        retention_secs=msg.retention_secs,
        next_backup_at=_epoch_ms_always(msg.next_backup_at),
        last_backup_at=_epoch_ms(msg.last_backup_at),
    )


def backup(msg) -> Backup:
    return Backup(
        id=msg.backup_id,
        status=msg.status,
        size_bytes=msg.size_bytes,
        checksum=_text(msg.checksum),
        points_to_backup_id=_text(msg.points_to_backup_id),
        created_at=_epoch_ms_always(msg.created_at),
        expires_at=_epoch_ms_always(msg.expires_at),
    )


# ── Snapshots ────────────────────────────────────────────────────────


def snapshot(msg, region: str | None = None) -> Snapshot:
    return Snapshot(
        id=msg.snapshot_id,
        name=msg.name,
        # 0 = nothing captured yet, which is not "version zero".
        version=msg.version or None,
        status=msg.status,
        size_bytes=msg.size_bytes,
        created_at=_epoch_ms(msg.created_at),
        updated_at=_epoch_ms(msg.updated_at),
        vcpu=msg.vcpu,
        memory_bytes=msg.memory_bytes,
        use_count=msg.use_count,
        # A server that predates archiving sends neither: on local disk.
        storage=msg.storage or "local",
        archived=msg.archived,
        region=msg.region or region or None,
        # A server from before Windows machines sends "": every snapshot it
        # has is Linux.
        os=msg.os or "linux",
    )


def snapshot_version(msg) -> SnapshotVersion:
    return SnapshotVersion(
        version=msg.version,
        current=msg.current,
        status=msg.status,
        staged=msg.staged,
        storage=msg.storage or "local",
        size_bytes=msg.size_bytes,
        created_at=_epoch_ms(msg.created_at),
        vcpu=msg.vcpu,
        memory_bytes=msg.memory_bytes,
        os=msg.os or "linux",
    )


def created_snapshot(msg, *, staged: bool = False) -> CreatedSnapshot:
    return CreatedSnapshot(
        id=msg.snapshot_id,
        name=msg.name,
        version=msg.version,
        status=msg.status,
        staged=staged,
        paused_automations=msg.paused_automations,
    )


def snapshot_current_version(msg) -> SnapshotCurrentVersion:
    return SnapshotCurrentVersion(
        id=msg.snapshot_id,
        name=msg.name,
        version=msg.version,
        previous_version=msg.previous_version,
        changed=msg.changed,
    )


# ── Disks ────────────────────────────────────────────────────────────


def disk_attachment(msg) -> DiskAttachment:
    return DiskAttachment(
        machine_id=msg.vm_id,
        machine_name=msg.vm_name,
        mount_path=msg.mount_path,
        mount_mode=msg.mount_mode,
    )


def disk(msg, region: str | None = None) -> Disk:
    return Disk(
        id=msg.disk_id,
        name=msg.name,
        size_bytes=msg.size_bytes,
        status=msg.status,
        created_at=_epoch_ms(msg.created_at),
        attachments=[disk_attachment(a) for a in msg.attachments],
        region=msg.region or region or None,
    )


def created_disk(msg) -> CreatedDisk:
    return CreatedDisk(
        id=msg.disk_id, name=msg.name, size_bytes=msg.size_bytes, status=msg.status
    )


# ── Domains ──────────────────────────────────────────────────────────


def custom_domain(msg) -> CustomDomain:
    return CustomDomain(
        domain=msg.domain,
        machine_id=msg.vm_id,
        machine_name=msg.vm_name,
        status=msg.status,
        last_error=msg.last_error,
    )


def spec_update(msg) -> MachineSpecUpdate:
    return MachineSpecUpdate(
        changes=[
            MachineSpecChange(
                field=c.field,
                apply=c.apply
                if c.apply in ("live", "reboot_recommended", "reboot", "refused")
                else "refused",
                added=list(c.added),
                removed=list(c.removed),
                changed=list(c.changed),
                before=c.before or None,
                after=c.after or None,
                note=c.note,
                warnings=list(c.warnings),
                skipped=list(c.skipped),
                unskipped=list(c.unskipped),
            )
            for c in msg.changes
        ],
        reboot_required=msg.reboot_required,
        reboot_recommended=msg.reboot_recommended,
        spec=_spec.from_wire(msg.spec, True),
        applied=msg.applied,
        rebooted=msg.rebooted,
        resize_error=msg.resize_error or None,
    )


def resize_result(msg) -> ResizeResult:
    return ResizeResult(
        vcpu=msg.vcpu, memory_bytes=msg.memory_bytes, rebooted=msg.rebooted
    )


def dir_entry(msg) -> DirEntry:
    return DirEntry(
        name=msg.name,
        is_dir=msg.is_dir,
        size_bytes=msg.size_bytes,
        permissions=msg.permissions,
        modified_at=_epoch_always(msg.modified_at),
        added_at=_epoch_always(msg.added_at),
    )


def dir_listing(msg) -> DirListing:
    return DirListing(
        entries=[dir_entry(e) for e in msg.entries],
        truncated=msg.truncated,
    )


def fs_text(raw: bytes) -> str:
    """A path off the wire. Bytes that aren't UTF-8 become surrogate escapes
    (what `os.fsdecode` does on Linux), so `_requests.fs_path` turns the result
    back into the same bytes."""
    return raw.decode("utf-8", "surrogateescape")


_FS_ENTRY_TYPES: dict[int, FsEntryType] = {
    1: "file",
    2: "directory",
    3: "symlink",
    4: "other",
}


def fs_entry(msg) -> FsEntry:
    # A type this SDK doesn't know yet is still *something*: "other". Only
    # an unset target_type (a dangling or looping link) is None.
    target = msg.target_type
    return FsEntry(
        name=fs_text(msg.name),
        path=fs_text(msg.path),
        type=_FS_ENTRY_TYPES.get(msg.type, "other"),
        target_type=_FS_ENTRY_TYPES.get(target, "other") if target else None,
        size=msg.size,
        mode=msg.mode,
        mtime_ns=msg.mtime_ns,
        uid=msg.uid,
        gid=msg.gid,
        symlink_target=fs_text(msg.symlink_target) if msg.symlink_target else None,
    )


def computer_action_result(msg) -> ComputerActionResult:
    # `screenshot` is a message field, so "not asked for" is truly unset.
    shot = msg.screenshot if msg.HasField("screenshot") else None
    return ComputerActionResult(
        screen_width=msg.screen_width,
        screen_height=msg.screen_height,
        screen_held=msg.screen_held,
        cursor=ComputerPoint(x=msg.cursor.x, y=msg.cursor.y),
        screenshot=Screenshot(
            data=shot.data,
            mime_type=shot.mime_type,
            width=shot.width,
            height=shot.height,
        )
        if shot is not None
        else None,
    )


# ── Coding agents ────────────────────────────────────────────────────

# The proto's enum numbers, by name. A number this SDK doesn't know (a value a
# newer server added) maps to "unknown", or to "other" for a tool kind, never
# to an error.
_AGENT_SESSION_STATES: dict[int, AgentSessionState] = {
    1: "idle",
    2: "running",
    3: "closed",
    4: "failed",
}
_AGENT_DELIVERIES: dict[int, AgentDelivery] = {
    1: "started",
    2: "queued",
    3: "joined",
    4: "queued_fallback",
}
_AGENT_TOOL_KINDS: dict[int, AgentToolKind] = {
    1: "shell",
    2: "edit",
    3: "read",
    4: "search",
    5: "web",
    6: "mcp",
    7: "computer",
    8: "other",
}
_AGENT_FINISH_REASONS: dict[int, AgentFinishReason] = {
    1: "done",
    2: "interrupted",
    3: "timeout",
    4: "max_steps",
    5: "max_tokens",
    6: "refused",
    7: "failed",
}
_AGENT_LOGIN_METHODS: dict[int, AgentLoginMethod] = {
    1: "paste_code",
    2: "device_code",
}


def agent_delivery(value: int) -> AgentDelivery:
    return _AGENT_DELIVERIES.get(value, "unknown")


def harness(msg) -> Harness:
    return Harness(
        id=msg.id,
        version=_text(msg.version),
        mid_turn_input=msg.mid_turn_input,
        models=list(msg.models),
        efforts=list(msg.efforts),
        api_key_env=_text(msg.api_key_env),
    )


def agent_session(msg) -> AgentSession:
    return AgentSession(
        id=msg.id,
        machine_id=msg.vm_id,
        harness=msg.harness,
        harness_version=msg.harness_version,
        model=_text(msg.model),
        effort=_text(msg.effort),
        cwd=msg.cwd,
        state=_AGENT_SESSION_STATES.get(msg.state, "unknown"),
        turn=msg.turn,
        queued=msg.queued,
        last_seq=msg.last_seq,
        created_at=_epoch_ms_always(msg.created_at_ms),
        error=_text(msg.error),
    )


# A string on the wire; one this SDK doesn't know (a newer server's) is
# "unknown".
_AGENT_RUN_STARTED_BY: dict[str, AgentRunStartedBy] = {
    "message": "message",
    "queued": "queued",
    "by_agent": "by_agent",
}


def agent_run(msg) -> AgentRun:
    usage = msg.usage
    return AgentRun(
        machine_id=msg.vm_id,
        machine_name=msg.vm_name,
        session_id=msg.session_id,
        harness=msg.harness,
        harness_version=msg.harness_version,
        # "" on the wire: the agent's own default, None as a session's.
        model=_text(msg.model),
        effort=_text(msg.effort),
        turn=msg.turn,
        started_by=_AGENT_RUN_STARTED_BY.get(msg.started_by, "unknown"),
        reason=_AGENT_FINISH_REASONS.get(msg.reason, "unknown"),
        error=_text(msg.error),
        started_at=_epoch_ms_always(msg.started_at_ms),
        ended_at=_epoch_ms_always(msg.ended_at_ms),
        steps=msg.steps,
        usage=AgentRunUsage(
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cache_read_tokens=usage.cache_read_tokens,
            cache_write_tokens=usage.cache_write_tokens,
        ),
    )


def agent_runs_page(msg) -> AgentRunsPage:
    return AgentRunsPage(
        runs=[agent_run(r) for r in msg.runs],
        next_page_token=msg.next_page_token or None,
    )


def agent_login_start(msg) -> AgentLoginStart:
    # The device fields are empty for a paste_code sign-in.
    return AgentLoginStart(
        method=_AGENT_LOGIN_METHODS.get(msg.method, "unknown"),
        url=msg.url,
        user_code=_text(msg.user_code),
        handle=_text(msg.handle),
        expires_at=_epoch_ms(msg.expires_at_ms),
        interval_secs=msg.interval_secs or None,
    )


def agent_login(msg) -> AgentLogin:
    return AgentLogin(
        harness=msg.harness,
        signed_in=msg.signed_in,
        account=_text(msg.account),
        org_id=msg.org_id,
        updated_at=_epoch_ms(msg.updated_at_ms),
        remote_control=msg.remote_control,
    )


def agent_login_result(msg) -> AgentLoginResult:
    return AgentLoginResult(
        pending=msg.pending,
        login=agent_login(msg.login) if msg.HasField("login") else None,
    )


def agent_send_result(msg) -> AgentSendResult:
    return AgentSendResult(turn=msg.turn, delivery=agent_delivery(msg.delivery))


def agent_interrupt_result(msg) -> AgentInterruptResult:
    # Turns are numbered from 1: 0 is "nothing was running".
    return AgentInterruptResult(turn=msg.turn or None)


def agent_close_result(msg) -> AgentCloseResult:
    # A server from before `when_done` answers an empty message: closed now.
    return AgentCloseResult(pending=msg.pending, background=msg.background)


def _tool_input(raw: str) -> Any:
    """A tool call's `input_json`: the JSON parsed, the text as it is when it
    isn't JSON, None when the agent sent none."""
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return raw


def agent_event(msg) -> AgentEvent | None:
    """An `AgentEvent`, or None for one whose kind this SDK doesn't know (a
    newer server's) or that has none: callers skip it."""
    kind = msg.WhichOneof("kind")
    base: dict[str, Any] = {
        "seq": msg.seq,
        "turn": msg.turn,
        "time": _epoch_ms_always(msg.time_ms),
    }
    if kind == "turn_started":
        return AgentTurnStarted(**base)
    if kind == "user_message":
        ev = msg.user_message
        return AgentUserMessage(
            **base, text=ev.text, delivery=agent_delivery(ev.delivery)
        )
    if kind == "message_delta":
        return AgentMessageDelta(**base, text=msg.message_delta.text)
    if kind == "message":
        return AgentMessage(**base, text=msg.message.text)
    if kind == "thinking_delta":
        return AgentThinkingDelta(**base, text=msg.thinking_delta.text)
    if kind == "tool_started":
        ev = msg.tool_started
        return AgentToolStarted(
            **base,
            call_id=ev.call_id,
            kind=_AGENT_TOOL_KINDS.get(ev.kind, "other"),
            name=ev.name,
            input=_tool_input(ev.input_json),
        )
    if kind == "tool_output":
        ev = msg.tool_output
        return AgentToolOutput(**base, call_id=ev.call_id, text=ev.text)
    if kind == "tool_finished":
        ev = msg.tool_finished
        return AgentToolFinished(
            **base, call_id=ev.call_id, is_error=ev.is_error, result=ev.result
        )
    if kind == "plan":
        return AgentPlan(
            **base,
            items=[
                AgentPlanItem(text=item.text, status=item.status)
                for item in msg.plan.items
            ],
        )
    if kind == "usage":
        ev = msg.usage
        return AgentUsage(
            **base,
            input_tokens=ev.input_tokens,
            output_tokens=ev.output_tokens,
            cache_read_tokens=ev.cache_read_tokens,
            cache_write_tokens=ev.cache_write_tokens,
        )
    if kind == "turn_finished":
        ev = msg.turn_finished
        return AgentTurnFinished(
            **base,
            reason=_AGENT_FINISH_REASONS.get(ev.reason, "unknown"),
            error=_text(ev.error),
        )
    return None


def org_domain(msg) -> OrgDomain:
    return OrgDomain(
        org_id=msg.org_id,
        domain=msg.domain,
        status=msg.status,
        last_error=msg.last_error,
        region=_text(msg.region),
    )


def env_var(msg) -> EnvVar:
    return EnvVar(name=msg.name, scope=msg.scope, value=msg.value)


def secret(msg) -> Secret:
    """`VarItem.value` is always empty for secrets — the model has no `value`."""
    return Secret(
        name=msg.name,
        scope=msg.scope,
        domains=list(msg.domains),
        bound_machines=msg.bound_machines,
        replace_in=list(msg.replace_in),
    )


# ── Orgs ─────────────────────────────────────────────────────────────


def org(msg, default_org_id: str = "") -> Org:
    return Org(
        id=msg.id,
        name=msg.name,
        slug=msg.slug,
        is_admin=msg.is_admin,
        is_default=msg.id == default_org_id,
    )


def org_machine_defaults(msg) -> OrgMachineDefaults:
    return OrgMachineDefaults(
        is_set=msg.set,
        vcpu=msg.vcpu,
        memory_bytes=msg.memory_bytes,
        ceiling_vcpu=msg.ceiling_vcpu,
        ceiling_memory_bytes=msg.ceiling_memory_bytes,
        region=_text(msg.region),
    )


def machine_limit_request(requested_at: int, max_vms: int) -> MachineLimitRequest | None:
    """`requested_at` 0 = no request open; `max_vms` 0 = it named no number."""
    if requested_at <= 0:
        return None
    return MachineLimitRequest(
        requested_at=_epoch_always(requested_at), max_vms=max_vms or None
    )


def opened_machine_limit_request(msg) -> MachineLimitRequest:
    """A `RequestOrgMachineLimit` answer: the request just opened."""
    return MachineLimitRequest(
        requested_at=_epoch_always(msg.requested_at),
        max_vms=msg.requested_max_vms or None,
    )


def org_machine_limit(msg) -> OrgMachineLimit:
    return OrgMachineLimit(
        org_id=msg.org_id,
        org_name=msg.org_name,
        max_vms=msg.max_vms,
        vm_count=msg.vm_count,
        is_owner=msg.is_owner,
        request=machine_limit_request(msg.requested_at, msg.requested_max_vms),
    )


def org_snapshot_versions_keep(msg) -> OrgSnapshotVersionsKeep:
    # `set` on the wire; `is_set` here, like `OrgMachineDefaults`.
    return OrgSnapshotVersionsKeep(
        is_set=msg.set,
        keep=msg.keep,
        platform_keep=msg.platform_keep,
        max_keep=msg.max_keep,
    )


def org_snapshot_versions_keep_result(msg) -> OrgSnapshotVersionsKeepResult:
    return OrgSnapshotVersionsKeepResult(
        is_set=msg.set,
        keep=msg.keep,
        platform_keep=msg.platform_keep,
        max_keep=msg.max_keep,
        versions_deleted=msg.versions_deleted,
    )


def org_idle_ignore_outbound_default(msg) -> OrgIdleIgnoreOutboundDefault:
    # `set` on the wire; `is_set` here, like `OrgMachineDefaults`.
    return OrgIdleIgnoreOutboundDefault(
        is_set=msg.set,
        enabled=msg.enabled,
        platform_enabled=msg.platform_enabled,
    )


def org_idle_ignore_outbound_default_result(
    msg,
) -> OrgIdleIgnoreOutboundDefaultResult:
    return OrgIdleIgnoreOutboundDefaultResult(
        machines_changed=msg.machines_changed,
        snapshots_changed=msg.snapshots_changed,
        machines_skipped=msg.machines_skipped,
    )


def org_rdp_default(msg) -> OrgRdpDefault:
    # `set` on the wire; `is_set` here, like `OrgMachineDefaults`.
    return OrgRdpDefault(is_set=msg.set, enabled=msg.enabled)


def org_rdp_default_result(msg) -> OrgRdpDefaultResult:
    return OrgRdpDefaultResult(
        machines_changed=msg.machines_changed,
        snapshots_changed=msg.snapshots_changed,
        machines_skipped=msg.machines_skipped,
    )


def org_bot_protection_default(msg) -> OrgBotProtectionDefault:
    return OrgBotProtectionDefault(
        is_set=msg.set, mode=msg.mode, platform_mode=msg.platform_mode or None
    )


def org_bot_protection_default_result(msg) -> OrgBotProtectionDefaultResult:
    return OrgBotProtectionDefaultResult(
        machines_changed=msg.machines_changed,
        snapshots_changed=msg.snapshots_changed,
        machines_off=msg.machines_off,
        machines_skipped=msg.machines_skipped,
    )


def org_proxy_auth_default(msg) -> OrgProxyAuthDefault:
    return OrgProxyAuthDefault(enabled=msg.enabled)


def created_org(msg) -> CreatedOrg:
    return CreatedOrg(id=msg.id, name=msg.name)


def org_member(msg) -> OrgMember:
    return OrgMember(
        user_id=msg.user_id,
        role=msg.role,
        display_name=msg.display_name,
        github_username=msg.github_username,
        machines=[
            OrgMemberMachine(id=vm.id, name=vm.name, shared=vm.shared)
            for vm in msg.machines
        ],
    )


def org_invite(msg) -> OrgInvite:
    return OrgInvite(
        token=msg.token,
        email=msg.email,
        accept_url=msg.accept_url,
        created_at=_epoch_always(msg.created_at),
        expires_at=_epoch_always(msg.expires_at),
        role=msg.role,
        email_status=msg.email_status,
    )


def org_members(msg) -> OrgMembers:
    return OrgMembers(
        members=[org_member(m) for m in msg.members],
        invites=[org_invite(i) for i in msg.invites],
    )


def invited_org_member(msg, email: str, role: str) -> OrgInvite:
    """`InviteOrgMemberResponse` doesn't echo `email`/`role` back (the caller
    already has them) — fold them in here so `Orgs.invite` returns the same
    `OrgInvite` shape `get_members` does."""
    return OrgInvite(
        token=msg.token,
        email=email,
        accept_url=msg.accept_url,
        created_at=_epoch_always(msg.created_at),
        expires_at=_epoch_always(msg.expires_at),
        role=role,
        email_status=msg.email_status,
    )


# ── Teams ────────────────────────────────────────────────────────────


def team_member(msg) -> TeamMember:
    return TeamMember(
        user_id=msg.user_id,
        role=msg.role,
        display_name=msg.display_name,
        github_username=msg.github_username,
        added_at=_epoch_ms_always(msg.added_at),
    )


def team(msg) -> Team:
    return Team(
        id=msg.id,
        org_id=msg.org_id,
        name=msg.name,
        created_by_user_id=msg.created_by_user_id,
        created_at=_epoch_ms_always(msg.created_at),
        is_admin=msg.is_admin,
        members=[team_member(m) for m in msg.members],
        default_snapshot_id=msg.default_snapshot_id or None,
    )



def api_key(msg) -> ApiKey:
    return ApiKey(
        id=msg.id,
        name=msg.name,
        key_prefix=msg.key_prefix,
        created_at=_epoch_always(msg.created_at),
        # 0 = never used / no expiry.
        last_used_at=_epoch(msg.last_used_at),
        expires_at=_epoch(msg.expires_at),
        org=msg.org,
        kind=msg.kind,
        created_by=msg.created_by,
        # An older server lists only the caller's own keys and
        # sends neither field.
        mine=msg.mine or not msg.created_by,
    )


def created_api_key(msg) -> CreatedApiKey:
    return CreatedApiKey(
        id=msg.id, api_key=msg.api_key, expires_at=_epoch(msg.expires_at)
    )


def machine_token(msg) -> MachineToken:
    return MachineToken(
        token=msg.token,
        id=msg.jti,
        expires_at=_epoch_always(msg.expires_at),
        machine_ids=list(msg.machine_ids),
    )



def billing(msg) -> Billing:
    return Billing(
        subscription_status=_text(msg.subscription_status),
        past_due_since=_epoch(msg.past_due_since),
        max_vms=msg.max_vms,
        vcpu=msg.vcpu,
        memory_bytes=msg.memory_bytes,
    )



def account(msg) -> Account:
    return Account(
        user_id=msg.user_id,
        display_name=_text(msg.display_name),
        pubkey_fingerprints=list(msg.pubkey_fingerprints),
        # An account that never upgraded still gets a BillingInfo, all zeros.
        billing=billing(msg.billing),
    )


def cluster_config(msg) -> ClusterConfig:
    return ClusterConfig(default_image=msg.default_image, zone=msg.zone)


# ── Regions ──────────────────────────────────────────────────────────


def region(msg) -> Region:
    return Region(
        id=msg.id,
        name=msg.name,
        zone=msg.zone,
        api_endpoint=msg.api_endpoint,
        console_endpoint=msg.console_endpoint,
        latitude=msg.latitude,
        longitude=msg.longitude,
        home=msg.home,
        org_state=msg.org_state,
    )


def region_counts(msgs) -> list[RegionCount]:
    return [RegionCount(region=c.region, count=c.count) for c in msgs]


def elsewhere_item(msg) -> ElsewhereItem:
    return ElsewhereItem(
        region=msg.region, name=msg.name, org_id=_text(msg.org_id), id=msg.id
    )


# ── Usage & cost ─────────────────────────────────────────────────────


def _usage_rates(msg) -> UsageRates:
    return UsageRates(
        vcpu_hour_micro=msg.vcpu_hour_micro,
        ram_gib_hour_micro=msg.ram_gib_hour_micro,
        disk_gib_hour_micro=msg.disk_gib_hour_micro,
    )


def _usage_period(start: int, end: int) -> UsagePeriod:
    return UsagePeriod(start=_epoch_always(start), end=_epoch_always(end))


def _machine_usage_fields(v) -> dict:
    return {
        "machine_id": v.vm_id,
        "name": v.name,
        "owner_id": v.owner or None,
        "owner_name": v.owner_name or None,
        "shared": v.sharing == "shared",
        "status": v.status,
        "resources": MachineResources(
            vcpu=v.vcpu, memory_bytes=v.memory_bytes, disk_bytes=v.disk_bytes
        ),
        "seconds": StateSeconds(
            running=v.seconds.running,
            standby=v.seconds.standby,
            hibernated=v.seconds.hibernated,
            stopped=v.seconds.stopped,
        ),
        "vcpu_hours": v.vcpu_hours,
        "ram_gib_hours": v.ram_gib_hours,
        "disk_gib_hours": v.disk_gib_hours,
        "cost_micro": v.cost_micro,
        "complete": v.complete,
    }


def machine_usage_report(msg) -> MachineUsageReport:
    return MachineUsageReport(
        **_machine_usage_fields(msg.usage),
        period=_usage_period(msg.period_start, msg.period_end),
        currency=msg.currency,
        rates=_usage_rates(msg.rates),
    )


def org_usage(msg) -> OrgUsage:
    return OrgUsage(
        org_id=msg.org_id,
        org=msg.org,
        period=_usage_period(msg.period_start, msg.period_end),
        currency=msg.currency,
        rates=_usage_rates(msg.rates),
        total_cost_micro=msg.total_cost_micro,
        complete=msg.complete,
        machines=[MachineUsage(**_machine_usage_fields(v)) for v in msg.vms],
    )


def billing_activity_page(msg) -> BillingActivityPage:
    return BillingActivityPage(
        currency=msg.currency,
        balance_micro=msg.balance_micro,
        comped=msg.comped,
        entries=[
            BillingActivityEntry(
                id=e.entry_id,
                kind=e.kind,
                amount_micro=e.amount_micro,
                created_at=_epoch_always(e.created_at),
                charges=e.charges,
            )
            for e in msg.entries
        ],
        next_page_token=msg.next_page_token or None,
        charged_through=_epoch_always(msg.charged_through) if msg.charged_through else None,
    )
