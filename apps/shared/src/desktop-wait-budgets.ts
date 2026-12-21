/**
 * Waits that Desktop's main process and its renderer must agree on.
 *
 * Both ends import these (main via a relative path: esbuild bundles electron/ without tsconfig
 * paths), so the main-process work that has to finish inside a renderer wait is checked against
 * the same number the renderer waits for, not a copy of it.
 */

/**
 * The primary backend's cold-boot wait. Main's spawn budget (DEFAULT_BACKEND_READY_TIMEOUT_MS in
 * electron/backend-health.ts) and the renderer's boot await (src/lib/with-timeout.ts) are both
 * this value: the renderer must out-wait main, or it flips to "not connected" and re-drives boot
 * while main is still mid-wait (#63454).
 *
 * It must also out-wait main's `hermes gateway ensure` budget
 * (GATEWAY_ENSURE_COLD_START_TIMEOUT_SECONDS in electron/local-gateway.ts) PLUS that client's
 * grace (GATEWAY_ENSURE_CLIENT_GRACE_MS) and the ticket mint + socket dial after it. A packaged
 * Windows cold start measured ~170 s, so the ensure budget is 240 s and this wait is 300 s: the
 * renderer is still waiting when main's ensure verdict lands, which is the whole point.
 */
export const BACKEND_BOOT_WAIT_TIMEOUT_MS = 300_000

/**
 * The renderer's wait for each bounded step of a source switch, sized for the cold dial of an SSH
 * source (see src/lib/with-timeout.ts). Main's SSH gateway attach flow ends inside it
 * (SSH_GATEWAY_CONNECT_DEADLINE_MS in electron/ssh-gateway-attach.ts).
 */
export const SOURCE_SWITCH_DIAL_TIMEOUT_MS = 135_000

/**
 * The longest a user's own open of a scale-to-zero Hermes Cloud machine waits for its cold start, on
 * both shells: the Webapp relay's wake read (src/lib/browser-cloud-open.ts) and Desktop's dial and
 * ticket mint (src/store/gateway.ts, electron/oauth-rest-request.ts). A background read never waits.
 */
export const CLOUD_WAKE_TIMEOUT_MS = 120_000
