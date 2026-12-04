import type { Transport } from "./_rpc.js";
import type { RegionOption } from "./regions.js";
import { BoxdApiDefinition } from "./_generated/definitions.js";
import { BoxdError } from "./errors.js";
import {
  toCreatedProxy,
  toProxy,
  toProxyAuth,
  type CreatedProxy,
  type Proxy,
  type ProxyAuth,
  type ProxyAuthSetting,
} from "./models.js";
import type {
  CreateProxyRequest,
  CreateProxyResponse,
  DeleteProxyRequest,
  DeleteProxyResponse,
  ListProxiesRequest,
  ListProxiesResponse,
  SetProxyAuthRequest,
  SetProxyAuthResponse,
  SetProxyPortRequest,
  SetProxyPortResponse,
} from "./_generated/definitions.js";

/** A proxy's sign-in setting, checked before it is sent (untyped callers too). */
export function checkProxyAuth(auth: ProxyAuthSetting): ProxyAuthSetting {
  if (auth !== "on" && auth !== "off" && auth !== "inherit") {
    throw new BoxdError(`auth must be "on", "off" or "inherit", not ${JSON.stringify(auth)}`);
  }
  return auth;
}

/** `setAuth`'s optional parts. */
export interface ProxySetAuthParams extends RegionOption {
  /** The route. Omit it for the machine's default route. */
  name?: string;
  /**
   * Have the proxy answer CORS preflights from the machine's other addresses
   * itself, without a sign-in. Omit it to leave it as it is.
   */
  allowPreflight?: boolean;
}

/**
 * HTTPS routes into a machine: `<name>.<machine>.<zone>` (or
 * `<machine>.<zone>` for the default one).
 *
 * The `machine` argument takes an id or a name, like everything else on
 * `machines`. A listed route echoes its `machineId` back.
 */
export class MachineProxies {
  constructor(private readonly transport: Transport) {}

  /**
   * Add the route `<name>.<machine>.<zone>` and point it at `port` inside the
   * machine.
   *
   * `name` is a subdomain label: lowercase letters, digits and hyphens, not
   * starting or ending with one. It cannot be empty — every machine already
   * has its default route, and this call only ever adds a named one beside it.
   *
   * `auth` sets whether the route requires a boxd sign-in from the start, see
   * {@link MachineProxies.setAuth}. Omitted, it is `"inherit"`: the org's
   * default. A cluster that doesn't support sign-in yet creates the route
   * without one; an `auth` of `"on"` or `"off"` then throws a `BoxdError`,
   * after the route was created.
   */
  async create(
    machine: string,
    name: string,
    port: number,
    opts: { auth?: ProxyAuthSetting } & RegionOption = {},
  ): Promise<CreatedProxy> {
    const auth = opts.auth === undefined ? "" : checkProxyAuth(opts.auth);
    const resp = await this.transport.unary(
      BoxdApiDefinition.methods.createProxy,
      { name, vm: machine, vmName: "", port, auth },
      { region: opts.region },
    );
    // A server from before sign-in on proxies ignores `auth` and answers
    // without an `authSetting`: the route it made requires no sign-in. Only
    // "on" asked for more than that.
    if (auth === "on" && !resp.authSetting) {
      throw new BoxdError(
        `proxy ${JSON.stringify(name)} was created, but this cluster doesn't support proxy ` +
          `sign-in yet: auth ${JSON.stringify(auth)} was not applied and the proxy requires no ` +
          "sign-in. Delete it (machines.proxies.delete) if it must not be public",
      );
    }
    return toCreatedProxy(resp);
  }

  async list(machine: string, opts: RegionOption = {}): Promise<Proxy[]> {
    const resp = await this.transport.unary(
      BoxdApiDefinition.methods.listProxies,
      { vm: machine, vmName: "" },
      { region: opts.region },
    );
    return (resp.proxies ?? []).map(toProxy);
  }

  async delete(machine: string, name: string, opts: RegionOption = {}): Promise<void> {
    await this.transport.unary(
      BoxdApiDefinition.methods.deleteProxy,
      { name, vm: machine, vmName: "" },
      { region: opts.region },
    );
  }

  /**
   * Point a route at a different port, or pass `"auto"` to have the port
   * discovered inside the machine instead.
   *
   * `"auto"` re-detects for as long as the route stays in auto mode — not
   * just once at boot — by watching the guest's own `listen()` calls, so it
   * follows the app if its listener moves to a different port later (e.g. a
   * restart that binds a new port). Right after boot, a higher-priority
   * well-known port (say `:80` over `:3000`) wins outright so two services
   * racing to come up don't flap the route. After that, a candidate new
   * port has to hold steady — the most recently observed well-known port,
   * with no other well-known port contending — for a short quiet period
   * before the route switches to it, so multiple services racing or a
   * crash-looping app flapping between ports won't churn the route — but a
   * real listener move is still picked up within a few seconds. Passing a
   * concrete port switches the route out of auto mode and stops this
   * re-detection.
   *
   * Omit `name` to address the machine's default route. `"auto"` is only
   * available there — a named route must be pinned to a port.
   */
  async setPort(
    machine: string,
    port: number | "auto",
    params: { name?: string } & RegionOption = {},
  ): Promise<void> {
    await this.transport.unary(
      BoxdApiDefinition.methods.setProxyPort,
      { name: params.name ?? "", vm: machine, vmName: "", port: String(port) },
      { region: params.region },
    );
  }

  /**
   * Choose whether a route requires a boxd sign-in: a visitor has to be
   * signed in to boxd, and able to reach the machine, before the route
   * forwards anything.
   *
   * `"on"` requires one and `"off"` doesn't. `"inherit"`, where every route
   * starts, follows the org's default (`orgs.getProxyAuthDefault`), so a
   * change to the default reaches the route at once. A browser without a
   * sign-in is sent to sign in; a script or an agent can send
   * `Authorization: Bearer` with a member API key or a machine token instead,
   * and any other request gets a 401. A request that gets through carries
   * `X-Boxd-User-Id` and, when the account has one, `X-Boxd-User-Email`.
   *
   * `allowPreflight: true` makes the proxy answer a CORS preflight (an
   * OPTIONS with `Origin` and `Access-Control-Request-Method`) itself,
   * without a sign-in, for a page on another address of the same machine
   * (`web.<machine>` calling `api.<machine>`). The preflight never reaches
   * the app. It is off until set, and has no org default.
   *
   * Pass `auth`, `allowPreflight`, or both (`setAuth(machine, { allowPreflight })`
   * changes only that); what is left out stays as it is. Omit `name` to
   * address the machine's default route, which also answers on
   * `www.<machine>`. Returns the route's sign-in as it now resolves.
   */
  setAuth(machine: string, auth: ProxyAuthSetting, params?: ProxySetAuthParams): Promise<ProxyAuth>;
  setAuth(machine: string, params: ProxySetAuthParams): Promise<ProxyAuth>;
  async setAuth(
    machine: string,
    authOrParams?: ProxyAuthSetting | ProxySetAuthParams,
    more: ProxySetAuthParams = {},
  ): Promise<ProxyAuth> {
    const [auth, params] =
      typeof authOrParams === "object" && authOrParams !== null
        ? [undefined, authOrParams]
        : [authOrParams, more];
    const { allowPreflight } = params;
    // An empty `auth` and an absent `allowPreflight` each leave the route's
    // value as it is, so a call that gives neither would change nothing.
    if (auth === undefined && allowPreflight === undefined) {
      throw new BoxdError("setAuth needs auth, allowPreflight, or both");
    }
    if (allowPreflight !== undefined && typeof allowPreflight !== "boolean") {
      throw new BoxdError(`allowPreflight must be true or false, not ${JSON.stringify(allowPreflight)}`);
    }
    const resp = await this.transport.unary(
      BoxdApiDefinition.methods.setProxyAuth,
      {
        vm: machine,
        name: params.name ?? "",
        auth: auth === undefined ? "" : checkProxyAuth(auth),
        allowPreflight,
      },
      { region: params.region },
    );
    return toProxyAuth(resp);
  }
}
