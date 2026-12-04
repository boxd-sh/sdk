import type { Transport } from "./_rpc.js";
import {
  BillingActivityGranularity as WireBillingActivityGranularity,
  BoxdApiDefinition,
} from "./_generated/definitions.js";
import { BoxdError } from "./errors.js";
import { parseSize, toUnixSeconds, type TimeBound } from "./utils.js";
import {
  toCreatedOrg,
  toInvitedOrgMember,
  toOrg,
  toOrgDomain,
  toBillingActivityPage,
  toOrgIdleIgnoreOutboundDefault,
  toOrgIdleIgnoreOutboundDefaultResult,
  toOrgBotProtectionDefault,
  toOrgBotProtectionDefaultResult,
  toMachineLimitRequest,
  toOrgMachineDefaults,
  toOrgMachineLimit,
  toOrgMembers,
  toOrgProxyAuthDefault,
  toOrgRdpDefault,
  toOrgRdpDefaultResult,
  toOrgSnapshotVersionsKeep,
  toOrgSnapshotVersionsKeepResult,
  toOrgUsage,
  toRegion,
  type BillingActivityEntry,
  type BillingActivityGranularity,
  type BillingActivityPage,
  type BotProtectionMode,
  type CreatedOrg,
  type Org,
  type OrgBotProtectionDefault,
  type OrgBotProtectionDefaultResult,
  type OrgDomain,
  type OrgIdleIgnoreOutboundDefault,
  type OrgIdleIgnoreOutboundDefaultResult,
  type OrgInvite,
  type MachineLimitRequest,
  type OrgMachineDefaults,
  type OrgMachineLimit,
  type OrgMembers,
  type OrgProxyAuthDefault,
  type OrgRdpDefault,
  type OrgRdpDefaultResult,
  type OrgSnapshotVersionsKeep,
  type OrgSnapshotVersionsKeepResult,
  type OrgUsage,
  type Region,
} from "./models.js";
import type { RegionOption } from "./regions.js";
import type {
  ClearOrgDomainRequest,
  ClearOrgDomainResponse,
  GetOrgDomainRequest,
  GetOrgDomainResponse,
  GetOrgMachineDefaultsRequest,
  GetOrgMachineDefaultsResponse,
  ListOrgsRequest,
  ListOrgsResponse,
  SetOrgDomainRequest,
  SetOrgDomainResponse,
  SetOrgMachineDefaultsRequest,
  SetOrgMachineDefaultsResponse,
} from "./_generated/definitions.js";

/**
 * Either field names a whole size class, so one of them is enough. Passing
 * neither would clear the default on the wire, which `clearMachineDefaults`
 * says out loud — so `setMachineDefaults` refuses it instead.
 */
export interface OrgMachineDefaultsParams {
  vcpu?: number;
  /** One of the supported sizes: `"4G"`, `"8G"`, `"16G"`, `"32G"`. */
  memory?: string;
}

/**
 * `keep` is required: leaving it out would clear the setting on the wire,
 * which `clearSnapshotVersionsKeep` says out loud, so
 * `setSnapshotVersionsKeep` refuses it instead.
 */
export interface OrgSnapshotVersionsKeepParams {
  /**
   * Versions of each snapshot to keep, the current one included: from 1 to
   * the `maxKeep` that `getSnapshotVersionsKeep` reports.
   */
  keep: number;
  /**
   * Check the request and count what it would delete (`versionsDeleted`),
   * and change nothing. Ask this before lowering the count.
   */
  dryRun?: boolean;
}

/**
 * `enabled` is required: leaving it out would clear the default on the wire,
 * which `clearIdleIgnoreOutboundDefault` says out loud, so
 * `setIdleIgnoreOutboundDefault` refuses it instead.
 */
export interface OrgIdleIgnoreOutboundDefaultParams {
  /** What new machines in the org start with when their create does not say. */
  enabled: boolean;
  /**
   * Leave existing machines as they are: only machines created from now on
   * start with it. Without it, `enabled` is also set on the org's existing
   * machines and snapshots you can manage.
   */
  newMachinesOnly?: boolean;
  /**
   * Accepted from code written before existing machines changed by default;
   * changes nothing. `true` together with `newMachinesOnly: true` is refused.
   */
  applyExisting?: boolean;
}

/**
 * `enabled` is required: leaving it out would clear the default on the wire,
 * which `clearRdpDefault` says out loud, so `setRdpDefault` refuses it
 * instead.
 */
export interface OrgRdpDefaultParams {
  /** Whether new Windows machines in the org start with RDP on when their create does not say. */
  enabled: boolean;
  /**
   * Leave existing machines as they are: only machines created from now on
   * start with it. Without it, `enabled` is also set on the org's existing
   * machines and snapshots you can manage.
   */
  newMachinesOnly?: boolean;
}

/**
 * `enabled` is required: leaving it out would send `false` and turn the
 * default off, so `setProxyAuthDefault` refuses it instead.
 */
export interface OrgProxyAuthDefaultParams {
  /** Whether the org's proxies that inherit require a boxd sign-in. */
  enabled: boolean;
}

/** Which org's usage, and over what window. */
/** `requestMachineLimit`'s optional parts. */
export interface OrgMachineLimitRequestParams {
  /** Why you need them; at most 1000 characters. */
  message?: string;
  /** Name or id; empty = your home org (an API key's own org). */
  org?: string;
}

export interface OrgUsageParams {
  /** Org name or id. Omit for your default org (with an API key: the key's org). */
  org?: string;
  /** Window start. Omit for the 28 days before `until`. */
  since?: TimeBound;
  /** Window end, exclusive. Omit for now. At most 366 days after `since`. */
  until?: TimeBound;
}

/** Which org's billing activity, over what window, and which page. */
export interface OrgBillingActivityParams {
  /** Org name or id. Omit for your default org (with an API key: the key's org). */
  org?: string;
  /** Window start (inclusive). Omit both bounds for the whole history. */
  since?: TimeBound;
  /** Window end (exclusive). */
  until?: TimeBound;
  /** Entries per page: default 500, at most 1000. */
  pageSize?: number;
  /** Usage charge granularity: `"day"` (default, one per UTC day) or `"15m"`. */
  granularity?: BillingActivityGranularity;
}

function wireGranularity(g: BillingActivityGranularity | undefined): WireBillingActivityGranularity {
  if (g === undefined) return WireBillingActivityGranularity.BILLING_ACTIVITY_GRANULARITY_UNSPECIFIED;
  if (g === "day") return WireBillingActivityGranularity.BILLING_ACTIVITY_GRANULARITY_DAY;
  if (g === "15m") return WireBillingActivityGranularity.BILLING_ACTIVITY_GRANULARITY_FIFTEEN_MINUTES;
  throw new BoxdError(`granularity must be "day" or "15m", got ${JSON.stringify(g)}`);
}

/**
 * Organizations. There is one org type — your own org is a normal org,
 * selected by name like any other.
 */
export class Orgs {
  constructor(private readonly transport: Transport) {}

  /** The orgs you are a member of, plus your default org's id. */
  async list(): Promise<Org[]> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.listOrgs,
      {},
    );
    // `defaultOrgId` used to ride along beside the array; it is now a flag on
    // each org, so the return stays a plain array.
    return (resp.orgs ?? []).map((o) => toOrg(o, resp.defaultOrgId));
  }

  /**
   * Create a new org. You become its owner and admin.
   *
   * Unlike every other org method here, this takes no `org` parameter —
   * there's nothing to scope to yet.
   */
  async create(name: string): Promise<CreatedOrg> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.createOrg, { name });
    return toCreatedOrg(resp);
  }

  /** Rename an org. Requires org admin. `org` defaults to your home org. */
  async rename(name: string, org = ""): Promise<void> {
    await this.transport.unary(BoxdApiDefinition.methods.renameOrg, { orgId: org, name });
  }

  /**
   * The org's roster, plus pending invites. Invites are populated for org
   * admins only — a plain member always sees an empty invite list, matching
   * the console. `org` defaults to your home org.
   */
  async getMembers(org = ""): Promise<OrgMembers> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.getOrgMembers, { orgId: org });
    return toOrgMembers(resp);
  }

  /**
   * Invite someone to the org by email. Requires org admin.
   *
   * Best-effort emails the invite link (when the cluster has email
   * configured) — `acceptUrl` on the result always works regardless, so
   * delivery failing (or not being configured) never loses the invite.
   * `emailStatus` on the result says whether the email went out.
   * `org` defaults to your home org.
   */
  async invite(email: string, params: { role?: string; org?: string } = {}): Promise<OrgInvite> {
    const role = params.role ?? "member";
    const resp = await this.transport.unary(BoxdApiDefinition.methods.inviteOrgMember, {
      orgId: params.org ?? "",
      email,
      role,
    });
    return toInvitedOrgMember(resp, email, role);
  }

  /** Revoke a pending invite. Requires org admin of the invite's org. */
  async revokeInvite(token: string): Promise<void> {
    await this.transport.unary(BoxdApiDefinition.methods.revokeOrgInvite, { token });
  }

  /**
   * Remove a plain member from the org. Requires org admin.
   *
   * Refused for an org owner/admin (only the platform can remove those). A
   * member who still owns machines this org pays for (shared or private,
   * `OrgMember.machines`) is refused too, with the machines named, unless
   * `deleteMachines` deletes them with the removal. Deleting is permanent.
   * `org` defaults to your home org. Resolves to the names of the machines
   * deleted.
   */
  async removeMember(userId: string, org = "", params: { deleteMachines?: boolean } = {}): Promise<string[]> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.removeOrgMember, {
      orgId: org,
      userId,
      deleteMachines: params.deleteMachines ?? false,
    });
    return resp.deletedMachines ?? [];
  }

  /**
   * Promote a member to `"admin"` or demote an admin to `"member"`.
   *
   * Requires org admin. Demoting another admin is owner-only (you can
   * always demote yourself). Refused for the org owner, whose ownership is
   * transferred by the platform instead. `org` defaults to your home org.
   */
  async setMemberRole(userId: string, role: "admin" | "member", org = ""): Promise<void> {
    await this.transport.unary(BoxdApiDefinition.methods.setOrgMemberRole, { orgId: org, userId, role });
  }

  /**
   * Set the org's wildcard apex (e.g. "preview.mysaas.com").
   *
   * Requires org admin. Starts verification immediately — call this only
   * after delegation is actually live: a whole domain ("mysaas.com") gets
   * boxd's cluster nameservers set at its registrar, a subdomain
   * ("preview.mysaas.com") gets NS records for them in its parent domain's
   * DNS. Checking before delegation is live risks a public resolver caching
   * the "no records" answer, delaying propagation once delegation is
   * actually there. A control loop then verifies delegation, issues certs,
   * and flips it to `active`.
   *
   * An org has at most one domain in each region: `region` picks it (default:
   * the client's), and the domain is delegated to that region's nameservers.
   */
  async setDomain(org: string, domain: string, opts: RegionOption = {}): Promise<OrgDomain> {
    // `region: ""` is the region the call is sent to, which `opts.region` picks.
    const resp = await this.transport.unary(
      BoxdApiDefinition.methods.setOrgDomain,
      { orgId: org, domain, region: "" },
      { region: opts.region },
    );
    return toOrgDomain(resp.domain!);
  }

  /** The org's current wildcard domain in a region, or `null` if unset. */
  async getDomain(org: string, opts: RegionOption = {}): Promise<OrgDomain | null> {
    const resp = await this.transport.unary(
      BoxdApiDefinition.methods.getOrgDomain,
      { orgId: org, region: "" },
      { region: opts.region },
    );
    return resp.domain ? toOrgDomain(resp.domain) : null;
  }

  /** Remove the org's wildcard domain in a region. Requires org admin. */
  async clearDomain(org: string, opts: RegionOption = {}): Promise<void> {
    await this.transport.unary(
      BoxdApiDefinition.methods.clearOrgDomain,
      { orgId: org, region: "" },
      { region: opts.region },
    );
  }

  /**
   * Set the size machines in this org are born at. Requires org admin.
   *
   * Name either dimension and the server resolves the whole size class
   * (1 vCPU/4 GiB, 2/8 GiB, 4/16 GiB); it must sit at or under the org quota.
   * This is a preference below the quota, not the quota itself — the quota
   * stays the operator-owned ceiling and the per-request maximum.
   *
   * Only machines created afterwards are affected. Every existing machine
   * keeps the size it was created with; use `machines.resize` to move one.
   *
   * `org` defaults to your default org, the one a list with no `org` shows.
   */
  async setMachineDefaults(org = "", params: OrgMachineDefaultsParams = {}): Promise<void> {
    if (params.vcpu === undefined && params.memory === undefined) {
      throw new BoxdError(
        "setMachineDefaults needs vcpu or memory - either one names a size class. " +
          "To drop the default, call clearMachineDefaults",
      );
    }
    await this.transport.unary(BoxdApiDefinition.methods.setOrgMachineDefaults,
      {
        orgId: org,
        // `optional` on the wire, and absence is what clears the default — so
        // an unset field must stay undefined rather than become 0.
        vcpu: params.vcpu,
        memoryBytes: params.memory === undefined ? undefined : parseSize(params.memory),
      },
    );
  }

  /**
   * The org's default machine size, and the quota above it. Readable by any
   * member. `isSet` false means no explicit default is stored and the
   * effective size is simply the quota ceiling.
   */
  async getMachineDefaults(org = ""): Promise<OrgMachineDefaults> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.getOrgMachineDefaults, { orgId: org });
    return toOrgMachineDefaults(resp);
  }

  /**
   * Drop the org's default size, so new machines are born at the org quota
   * again. Requires org admin. Existing machines are untouched.
   */
  async clearMachineDefaults(org = ""): Promise<void> {
    await this.transport.unary(BoxdApiDefinition.methods.setOrgMachineDefaults,
      { orgId: org, vcpu: undefined, memoryBytes: undefined },
    );
  }

  /**
   * Set how many versions of each of its snapshots this org keeps. Requires
   * org admin.
   *
   * Saving over a snapshot's name makes a new version. The org keeps the
   * current one and the newest ones before it, up to `keep`, and older ones
   * are deleted. It applies to every snapshot of the org.
   *
   * Lowering the count permanently deletes the versions beyond it, within a
   * minute. Pass `dryRun: true` first to learn how many (`versionsDeleted`)
   * without changing anything. Raising it keeps more from the next save on:
   * a version already deleted does not come back.
   *
   * `org` defaults to your home org.
   */
  async setSnapshotVersionsKeep(
    org = "",
    params: OrgSnapshotVersionsKeepParams,
  ): Promise<OrgSnapshotVersionsKeepResult> {
    if (typeof params?.keep !== "number") {
      throw new BoxdError(
        "setSnapshotVersionsKeep needs keep, a number of versions. " +
          "To drop the org's setting, call clearSnapshotVersionsKeep",
      );
    }
    const resp = await this.transport.unary(BoxdApiDefinition.methods.setOrgSnapshotVersionsKeep, {
      orgId: org,
      keep: params.keep,
      dryRun: params.dryRun ?? false,
    });
    return toOrgSnapshotVersionsKeepResult(resp);
  }

  /**
   * How many versions of each of its snapshots the org keeps. Readable by
   * any member. `isSet` false means the org stores no setting and `keep` is
   * the platform's count.
   */
  async getSnapshotVersionsKeep(org = ""): Promise<OrgSnapshotVersionsKeep> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.getOrgSnapshotVersionsKeep, {
      orgId: org,
    });
    return toOrgSnapshotVersionsKeep(resp);
  }

  /**
   * Drop the org's setting, so its snapshots follow the platform's count
   * again. Requires org admin.
   *
   * When the platform keeps fewer versions than the org did, the older ones
   * are permanently deleted within a minute: pass `dryRun: true` first to
   * learn how many without changing anything.
   */
  async clearSnapshotVersionsKeep(
    org = "",
    params: { dryRun?: boolean } = {},
  ): Promise<OrgSnapshotVersionsKeepResult> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.setOrgSnapshotVersionsKeep, {
      // `keep` is `optional` on the wire, and absence is what clears the
      // setting.
      orgId: org,
      keep: undefined,
      dryRun: params.dryRun ?? false,
    });
    return toOrgSnapshotVersionsKeepResult(resp);
  }

  /**
   * Set whether machines in this org run with `idleIgnoreOutbound` on: only
   * connections opened TO a machine reset its idle clock, so its own outbound
   * traffic no longer keeps it awake. Requires org admin.
   *
   * It is also set at once on the org's existing machines and snapshots you
   * can manage (your own and the shared ones), and running machines pick it
   * up without a restart. Pass `newMachinesOnly: true` to leave existing
   * machines as they are. Other members' private machines are never changed.
   * A create that names `config.idleIgnoreOutbound` itself still wins, and a
   * fork or a restore keeps its source's value. The result counts what
   * changed and what was left alone.
   *
   * `org` defaults to your home org.
   */
  async setIdleIgnoreOutboundDefault(
    org = "",
    params: OrgIdleIgnoreOutboundDefaultParams,
  ): Promise<OrgIdleIgnoreOutboundDefaultResult> {
    if (typeof params?.enabled !== "boolean") {
      throw new BoxdError(
        "setIdleIgnoreOutboundDefault needs enabled: true or false. " +
          "To drop the default, call clearIdleIgnoreOutboundDefault",
      );
    }
    const newMachinesOnly = params.newMachinesOnly ?? false;
    if (newMachinesOnly && params.applyExisting) {
      throw new BoxdError(
        "applyExisting: true and newMachinesOnly: true contradict each other: " +
          "existing machines change unless newMachinesOnly is true",
      );
    }
    const resp = await this.transport.unary(BoxdApiDefinition.methods.setOrgIdleIgnoreOutboundDefault, {
      orgId: org,
      enabled: params.enabled,
      newMachinesOnly,
      // An older server reads only `applyExisting`; sent as the
      // opposite of `newMachinesOnly`, it does the same there.
      applyExisting: !newMachinesOnly,
    });
    return toOrgIdleIgnoreOutboundDefaultResult(resp);
  }

  /**
   * The org's default for `idleIgnoreOutbound`. Readable by any member.
   * `isSet` false means the org stores no default and `enabled` is the
   * platform's setting.
   */
  async getIdleIgnoreOutboundDefault(org = ""): Promise<OrgIdleIgnoreOutboundDefault> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.getOrgIdleIgnoreOutboundDefault,
      { orgId: org },
    );
    return toOrgIdleIgnoreOutboundDefault(resp);
  }

  /**
   * Drop the org's `idleIgnoreOutbound` default, so new machines follow the
   * platform's setting again unless their create says otherwise. Requires org
   * admin. Existing machines keep their value.
   */
  async clearIdleIgnoreOutboundDefault(org = ""): Promise<void> {
    await this.transport.unary(BoxdApiDefinition.methods.setOrgIdleIgnoreOutboundDefault,
      // `enabled` is `optional` on the wire, and absence is what clears the
      // default. An older server refuses `applyExisting` without it.
      { orgId: org, enabled: undefined, applyExisting: false, newMachinesOnly: false },
    );
  }

  /**
   * Set whether new Windows machines in this org start with RDP on. Requires
   * org admin.
   *
   * It is also set at once on the org's existing machines and snapshots you
   * can manage (your own and the shared ones); turning it off closes their
   * open RDP connections. Pass `newMachinesOnly: true` to leave existing
   * machines as they are. Other members' private machines are never changed.
   * A create that names `config.rdp` itself still wins, and a restore keeps
   * its snapshot's setting. The result counts what changed and what was left
   * alone.
   *
   * `org` defaults to your home org.
   */
  async setRdpDefault(org = "", params: OrgRdpDefaultParams): Promise<OrgRdpDefaultResult> {
    if (typeof params?.enabled !== "boolean") {
      throw new BoxdError(
        "setRdpDefault needs enabled: true or false. To drop the default, call clearRdpDefault",
      );
    }
    const resp = await this.transport.unary(BoxdApiDefinition.methods.setOrgRdpDefault, {
      orgId: org,
      enabled: params.enabled,
      newMachinesOnly: params.newMachinesOnly ?? false,
    });
    return toOrgRdpDefaultResult(resp);
  }

  /**
   * The org's default for RDP on new Windows machines. Readable by any
   * member. `isSet` false means the org stores no default, so new machines
   * have RDP on.
   */
  async getRdpDefault(org = ""): Promise<OrgRdpDefault> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.getOrgRdpDefault, {
      orgId: org,
    });
    return toOrgRdpDefault(resp);
  }

  /**
   * Drop the org's RDP default, so new Windows machines have RDP on again
   * unless their create says otherwise. Requires org admin. Existing machines
   * keep their setting.
   */
  async clearRdpDefault(org = ""): Promise<void> {
    await this.transport.unary(BoxdApiDefinition.methods.setOrgRdpDefault,
      // `enabled` is `optional` on the wire, and absence is what clears the default.
      { orgId: org, enabled: undefined, newMachinesOnly: false },
    );
  }

  /**
   * Set the bot protection mode machines in this org start with. Requires
   * org admin.
   *
   * `"on"` checks visitors in every state, `"sleep_only"` only when a request
   * would wake the machine, `"off"` never; see `machines.setBotProtection`.
   *
   * It is also set at once on the org's existing machines and snapshots you
   * can manage (your own and the shared ones), except machines whose bot
   * protection is off. Pass `{ newMachinesOnly: true }` to leave existing
   * machines as they are. Other members' private machines are never changed,
   * and a fork or a restore keeps its source's mode. The result counts what
   * changed and what was left alone.
   *
   * Pass `""` as `org` for your home org.
   */
  async setBotProtectionDefault(
    org: string,
    mode: BotProtectionMode,
    opts: { newMachinesOnly?: boolean } = {},
  ): Promise<OrgBotProtectionDefaultResult> {
    // An empty mode CLEARS the default on the wire, so a missing or mistyped
    // one from untyped code is refused here rather than sent.
    if (mode !== "on" && mode !== "sleep_only" && mode !== "off") {
      throw new BoxdError(
        `mode must be "on", "sleep_only" or "off", not ${JSON.stringify(mode)}. ` +
          "To drop the default, call clearBotProtectionDefault",
      );
    }
    const resp = await this.transport.unary(BoxdApiDefinition.methods.setOrgBotProtectionDefault, {
      orgId: org,
      mode,
      newMachinesOnly: opts.newMachinesOnly ?? false,
    });
    return toOrgBotProtectionDefaultResult(resp);
  }

  /**
   * The bot protection mode new machines in the org start with. Readable by
   * any member. `isSet` false means the org stores no default and `mode` is
   * the platform's setting.
   */
  async getBotProtectionDefault(org = ""): Promise<OrgBotProtectionDefault> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.getOrgBotProtectionDefault, { orgId: org });
    return toOrgBotProtectionDefault(resp);
  }

  /**
   * Drop the org's default bot protection, so new machines follow the
   * platform's setting again. Requires org admin. Existing machines keep
   * their mode.
   */
  async clearBotProtectionDefault(org = ""): Promise<void> {
    await this.transport.unary(BoxdApiDefinition.methods.setOrgBotProtectionDefault, {
      orgId: org,
      mode: "",
      newMachinesOnly: false,
    });
  }

  /**
   * Set whether the proxies of the org's machines require a boxd sign-in,
   * unless a proxy has a setting of its own. Requires org admin.
   *
   * Every proxy follows this default until someone sets its own (see
   * `machines.proxies.setAuth`). It is not copied onto proxies: a change
   * reaches every proxy that inherits it at once, and a proxy with its own
   * setting keeps it. It starts off.
   *
   * `org` defaults to your home org.
   */
  async setProxyAuthDefault(org = "", params: OrgProxyAuthDefaultParams): Promise<void> {
    if (typeof params?.enabled !== "boolean") {
      throw new BoxdError("setProxyAuthDefault needs enabled: true or false");
    }
    await this.transport.unary(BoxdApiDefinition.methods.setOrgProxyAuthDefault, {
      orgId: org,
      enabled: params.enabled,
    });
  }

  /** Whether the org's proxies that inherit require a boxd sign-in. Readable by any member. */
  async getProxyAuthDefault(org = ""): Promise<OrgProxyAuthDefault> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.getOrgProxyAuthDefault, {
      orgId: org,
    });
    return toOrgProxyAuthDefault(resp);
  }

  /**
   * What each machine in the org used and cost over a window, most expensive
   * first, including machines deleted since. Costs are estimates at the org's
   * current rates; {@link Orgs.billingActivity} is what was actually charged.
   *
   * Org owners and admins only. Works with an API key issued for the org.
   */
  /**
   * The org's machine limit, how many machines count against it, and the
   * open request for a higher one. Readable by any member, with a login or
   * an API key issued for the org; not from a token minted inside a machine.
   */
  async getMachineLimit(org = ""): Promise<OrgMachineLimit> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.getOrgMachineLimit, { orgId: org });
    return toOrgMachineLimit(resp);
  }

  /**
   * Ask boxd for a higher machine limit. The org's owner only, with their
   * login or an API key of theirs issued for the org.
   *
   * `maxVms` is the new total wanted: above the current limit, at most 1000.
   * The owner gets an email when the limit changes; until then the request
   * stays open and another one throws `ConflictError`. Anyone else gets
   * `PermissionDeniedError`; an out-of-range limit or message an `APIStatusError`
   * whose `grpcCode` is 3 (INVALID_ARGUMENT), with the reason as its message.
   */
  async requestMachineLimit(maxVms: number, params: OrgMachineLimitRequestParams = {}): Promise<MachineLimitRequest> {
    if (!Number.isInteger(maxVms) || maxVms < 1) {
      throw new BoxdError(`maxVms must be a whole number above 0, not ${String(maxVms)}`);
    }
    const resp = await this.transport.unary(BoxdApiDefinition.methods.requestOrgMachineLimit, {
      orgId: params.org ?? "",
      maxVms,
      message: params.message ?? "",
    });
    return toMachineLimitRequest(resp);
  }

  /**
   * Every region, and where the org stands with each: `orgState` is
   * `"enabled"` (it can use it; its home region always is), `"requested"` or
   * `"available"`. Readable by any member. `org` defaults to your default org, the one a list with no `org` shows.
   */
  async regions(org = ""): Promise<Region[]> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.listRegions, { orgId: org });
    return (resp.regions ?? []).map(toRegion);
  }

  /**
   * Ask boxd to enable a region for the org. Org admins only, with their
   * login or an API key of theirs issued for the org.
   *
   * Resolves to `"requested"`, or `"enabled"` when the org has it already.
   * boxd enables a requested region; until then a call that names it throws
   * `RegionNotEnabledError`.
   */
  async requestRegion(region: string, org = ""): Promise<string> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.requestOrgRegion, {
      orgId: org,
      region,
    });
    return resp.state;
  }

  /**
   * The org's default region for new machines and disks; `null` = not set.
   * The SDK does not pick a region from it: a client goes where its `region`
   * (or `BOXD_REGION`) says. Other tools may use it.
   */
  async getDefaultRegion(org = ""): Promise<string | null> {
    return (await this.getMachineDefaults(org)).region;
  }

  /**
   * Set the org's default region: its home region or one it has enabled.
   * Requires org admin. Leaves the default size as it is.
   */
  async setDefaultRegion(region: string, org = ""): Promise<void> {
    if (!region) {
      throw new BoxdError(
        "setDefaultRegion needs a region. To drop the default, call clearDefaultRegion",
      );
    }
    // The region alone leaves the size as it is.
    await this.transport.unary(BoxdApiDefinition.methods.setOrgMachineDefaults, {
      orgId: org,
      region,
    });
  }

  /** Drop the org's default region. Requires org admin. */
  async clearDefaultRegion(org = ""): Promise<void> {
    await this.transport.unary(BoxdApiDefinition.methods.setOrgMachineDefaults, {
      orgId: org,
      region: "",
    });
  }

  async usage(params: OrgUsageParams = {}): Promise<OrgUsage> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.getOrgUsage, {
      org: params.org ?? "",
      since: toUnixSeconds(params.since),
      until: toUnixSeconds(params.until),
    });
    return toOrgUsage(resp);
  }

  /**
   * One page of the org's billing activity, newest first: top-ups, grants and
   * usage charges. `granularity` defaults to `"day"` (one `usage_charge` entry
   * per UTC day); pass `"15m"` for individual 15-minute charges. Daily entries
   * for the current UTC day grow until `chargedThrough` passes the end of that
   * day — replace entries by `id` when polling rather than adding amounts.
   * Pass the returned `nextPageToken` as `pageToken` for the next page, or
   * iterate every entry with {@link Orgs.billingActivity}.
   *
   * Org owners and admins only. Works with an API key issued for the org.
   */
  async billingActivityPage(params: OrgBillingActivityParams & { pageToken?: string } = {}): Promise<BillingActivityPage> {
    const resp = await this.transport.unary(BoxdApiDefinition.methods.listBillingActivity, {
      org: params.org ?? "",
      since: toUnixSeconds(params.since),
      until: toUnixSeconds(params.until),
      pageToken: params.pageToken ?? "",
      pageSize: params.pageSize ?? 0,
      granularity: wireGranularity(params.granularity),
    });
    return toBillingActivityPage(resp);
  }

  /**
   * Every billing activity entry in the window, newest first, fetching pages as you
   * go:
   *
   * ```ts
   * for await (const e of boxd.orgs.billingActivity({ since: new Date("2026-09-01") })) {
   *   console.log(e.createdAt, e.kind, e.amountMicro / 1e6);
   * }
   * ```
   */
  async *billingActivity(params: OrgBillingActivityParams = {}): AsyncGenerator<BillingActivityEntry, void, undefined> {
    let pageToken = "";
    do {
      const page = await this.billingActivityPage({ ...params, pageToken });
      yield* page.entries;
      pageToken = page.nextPageToken ?? "";
    } while (pageToken !== "");
  }
}
