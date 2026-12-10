"""`boxd.integrations` — what your machines are signed in to.

Today: the coding agents' sign-ins, ``"claude"`` (Claude Code; ``"claude-code"``
works too), ``"codex"``, and ``"antigravity"`` (``"agy"`` works too). A sign-in
is yours, kept in one organization: every private machine of yours there uses
it, and the platform keeps it fresh. It is the same sign-in as Integrations in
the console and ``boxd manage integrations connect`` on the command line::

    start = boxd.integrations.connect("codex")
    print(f"Open {start.url} and enter {start.user_code}")
    login = boxd.integrations.wait("codex", start)

    start = boxd.integrations.connect("claude")
    print(f"Open {start.url}, approve, and paste the code it shows you")
    login = boxd.integrations.complete("claude", code=input("Code: "))

    start = boxd.integrations.connect("antigravity")
    print(f"Open {start.url}, approve, and paste the code it shows you")
    login = boxd.integrations.complete("antigravity", code=input("Code: "))

With Claude Code's Remote Control on, every private machine of yours in the
organization shows up in the Claude apps (claude.ai, the desktop app and the
mobile app). It's off by default: turn it on with the sign-in
(``complete("claude", code=..., remote_control=True)``) or at any time::

    boxd.integrations.set_remote_control("claude", True)
    boxd.integrations.set_remote_control("claude", False)

`org` (a name or id) picks the organization. Without it: your default
organization, or the one your API key is for. A sign-in belongs to a person,
so an organization API key can't make or read one. A shared or isolated
machine never gets anyone's sign-in: give it an API key as a secret instead.
"""

from __future__ import annotations

import asyncio
import time

from .. import _mappers as m
from .._generated import api_pb2
from ..models import AgentLogin, AgentLoginResult, AgentLoginStart
from . import Namespace
from .agents import _LoginWait


def _start(name: str, org: str | None) -> api_pb2.StartAgentLoginRequest:
    return api_pb2.StartAgentLoginRequest(harness=name, org=org or "")


def _complete(
    name: str,
    org: str | None,
    *,
    code: str | None,
    handle: str | None,
    remote_control: bool,
) -> api_pb2.CompleteAgentLoginRequest:
    return api_pb2.CompleteAgentLoginRequest(
        harness=name,
        org=org or "",
        code=code or "",
        handle=handle or "",
        remote_control=remote_control,
    )


def _wait(name: str, start: AgentLoginStart, timeout: float | None) -> _LoginWait:
    return _LoginWait(
        name,
        start,
        timeout,
        start_call="connect()",
        complete_call="complete(code=...)",
        wait_call="wait()",
    )


class Integrations(Namespace):
    """Your sign-ins to the coding agents: ``"claude"``, ``"codex"``, and ``"antigravity"``."""

    def connect(self, name: str, *, org: str | None = None) -> AgentLoginStart:
        """Start signing `name` in (``"claude"``, ``"codex"``, or ``"antigravity"``): where to go.

        Claude Code and Antigravity (``"paste_code"``): open ``url``, approve,
        and pass the code the page then shows you to :meth:`complete`. Codex
        (``"device_code"``): open ``url``, enter ``user_code``, and
        :meth:`wait`.
        """
        return m.agent_login_start(self._transport.call("StartAgentLogin", _start(name, org)))

    def complete(
        self,
        name: str,
        *,
        code: str | None = None,
        handle: str | None = None,
        remote_control: bool = False,
        org: str | None = None,
    ) -> AgentLoginResult:
        """Finish a sign-in :meth:`connect` began, in one call. Claude Code /
        Antigravity: `code` is the code the page showed you after you approved,
        and you're signed in. Codex: `handle` is the start's, and the result is
        ``pending`` until you've approved; :meth:`wait` asks again for you.

        `remote_control` (Claude Code only) also turns Remote Control on with
        the sign-in, as :meth:`set_remote_control` does. False leaves it as it
        is: off for a new sign-in."""
        return m.agent_login_result(
            self._transport.call(
                "CompleteAgentLogin",
                _complete(name, org, code=code, handle=handle, remote_control=remote_control),
            )
        )

    def wait(
        self,
        name: str,
        start: AgentLoginStart,
        *,
        timeout: float | None = None,
        org: str | None = None,
    ) -> AgentLogin:
        """Wait until you've approved a Codex (``"device_code"``) sign-in:
        asks with the start's ``handle`` every ``interval_secs`` until it's no
        longer pending, and returns the login. Raises :class:`TimeoutError`
        once the code expires (``expires_at``), or after `timeout` seconds
        when that comes first (None: until it expires).

        A Claude Code (``"paste_code"``) sign-in can't be waited on
        (:class:`ValueError`): pass the code its page shows you to
        :meth:`complete`.
        """
        wait = _wait(name, start, timeout)
        while True:
            result = self.complete(name, handle=wait.handle, org=org)
            if not result.pending:
                return wait.login(result)
            time.sleep(wait.pause())

    def get(self, name: str, *, org: str | None = None) -> AgentLogin:
        """Whether you're signed in to `name`, and as whom."""
        return m.agent_login(
            self._transport.call(
                "GetAgentLogin", api_pb2.GetAgentLoginRequest(harness=name, org=org or "")
            )
        )

    def set_remote_control(
        self, name: str, enabled: bool, *, org: str | None = None
    ) -> AgentLogin:
        """Claude Code only: turn Remote Control on or off for your sign-in
        (`name` is ``"claude"``), and return the sign-in.

        While it's on, every private machine of yours in the organization
        shows up in the Claude apps (claude.ai, the desktop app and the mobile
        app), so you can start Claude Code sessions on it from there. Such a
        machine doesn't go to sleep on its own: it keeps running until you
        stop it or turn Remote Control off. It's off by default, and signing
        out (:meth:`disconnect`) turns it off. Refused when you aren't signed
        in to Claude Code in the organization."""
        return m.agent_login(
            self._transport.call(
                "SetAgentLoginRemoteControl",
                api_pb2.SetAgentLoginRemoteControlRequest(
                    harness=name, org=org or "", remote_control=enabled
                ),
            )
        )

    def disconnect(self, name: str, *, org: str | None = None) -> None:
        """Forget your sign-in to `name`: your private machines in the
        organization stop getting it. Signing out of Claude Code also turns
        Remote Control off. It isn't revoked at Anthropic, OpenAI, or Google;
        do that from your account there."""
        self._transport.call(
            "DeleteAgentLogin", api_pb2.DeleteAgentLoginRequest(harness=name, org=org or "")
        )


class AsyncIntegrations(Namespace):
    """Async twin of :class:`Integrations`."""

    async def connect(self, name: str, *, org: str | None = None) -> AgentLoginStart:
        """Start signing `name` in. See :meth:`Integrations.connect`."""
        return m.agent_login_start(
            await self._transport.call("StartAgentLogin", _start(name, org))
        )

    async def complete(
        self,
        name: str,
        *,
        code: str | None = None,
        handle: str | None = None,
        remote_control: bool = False,
        org: str | None = None,
    ) -> AgentLoginResult:
        """Finish a sign-in, in one call. See :meth:`Integrations.complete`."""
        return m.agent_login_result(
            await self._transport.call(
                "CompleteAgentLogin",
                _complete(name, org, code=code, handle=handle, remote_control=remote_control),
            )
        )

    async def wait(
        self,
        name: str,
        start: AgentLoginStart,
        *,
        timeout: float | None = None,
        org: str | None = None,
    ) -> AgentLogin:
        """Wait until you've approved a Codex sign-in. See
        :meth:`Integrations.wait`."""
        wait = _wait(name, start, timeout)
        while True:
            result = await self.complete(name, handle=wait.handle, org=org)
            if not result.pending:
                return wait.login(result)
            await asyncio.sleep(wait.pause())

    async def get(self, name: str, *, org: str | None = None) -> AgentLogin:
        """Whether you're signed in to `name`. See :meth:`Integrations.get`."""
        return m.agent_login(
            await self._transport.call(
                "GetAgentLogin", api_pb2.GetAgentLoginRequest(harness=name, org=org or "")
            )
        )

    async def set_remote_control(
        self, name: str, enabled: bool, *, org: str | None = None
    ) -> AgentLogin:
        """Claude Code only: turn Remote Control on or off. See
        :meth:`Integrations.set_remote_control`."""
        return m.agent_login(
            await self._transport.call(
                "SetAgentLoginRemoteControl",
                api_pb2.SetAgentLoginRemoteControlRequest(
                    harness=name, org=org or "", remote_control=enabled
                ),
            )
        )

    async def disconnect(self, name: str, *, org: str | None = None) -> None:
        """Forget your sign-in to `name`. See :meth:`Integrations.disconnect`."""
        await self._transport.call(
            "DeleteAgentLogin", api_pb2.DeleteAgentLoginRequest(harness=name, org=org or "")
        )
