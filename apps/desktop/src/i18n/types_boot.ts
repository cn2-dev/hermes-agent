// The boot screen's string surface (including the update-hold screen); `Translations.boot`.
export interface BootTranslations {
  ready: string
  /** The one line the loading screen leads with while the app boots (native Desktop). */
  loadingDesktopHeadline: string
  /** The quiet line under the loading screen's headline, native Desktop and Webapp alike. */
  loadingSubtitle: string
  /** CN2 Infinity splash: main status line (e.g., "INITIALIZING YOUR AI OS..."). */
  statusLine: string
  /** CN2 Infinity splash: dynamic detail line with version (fallback). */
  statusDetail: string
  /** CN2 Infinity splash: connecting state detail with version placeholder. */
  statusDetailConnecting: string
  /** CN2 Infinity splash: connected state detail with version placeholder. */
  statusDetailConnected: string
  /** CN2 Infinity splash: error state detail with version placeholder. */
  statusDetailError: string
  /** The brand splash's gateway status line while the gateway is coming up. */
  gatewayStatusConnecting: string
  /** The brand splash's gateway status line once the gateway answered. */
  gatewayStatusConnected: string
  /** The brand splash's gateway status line when the gateway dropped. */
  gatewayStatusUnavailable: string
  /** The brand splash's control over the artwork's own Get Started button. */
  getStarted: string
  /** The brand splash's way out of a first-run check that outlasted its budget. */
  continueAnyway: string
  /** The workspace banner that replaces the splash when the gateway is late. */
  gatewayPendingTitle: string
  /** The workspace banner's explanation. */
  gatewayPendingMessage: string
  /** The returning-user loading screen's lead status line. */
  loadingInitializing: string
  /** The returning-user loading screen's quiet line under the status. */
  loadingMemories: string
  /** The loading screen's bottom-left readout once the gateway answered. */
  loadingGatewayReady: string
  /** The loading screen's bottom-left readout while the gateway is coming up. */
  loadingGatewayConnecting: string
  /** The loading screen's bottom-right instance label. */
  loadingSecureInstance: string
  /** The first-launch Google sign-in card's heading. */
  googleSignInTitle: string
  /** The first-launch Google sign-in card's explanation. */
  googleSignInBody: string
  /** The one control that starts the Google sign-in. */
  googleSignInContinue: string
  /** The sign-in card's line while the browser is being opened. */
  googleSignInOpening: string
  /** The sign-in card's line while the browser round trip is in flight. */
  googleSignInWaiting: string
  /** The sign-in card's "open the browser again" control. */
  googleSignInReopen: string
  /** The sign-in card's "give up on this attempt" control. */
  googleSignInCancel: string
  /** The sign-in card's local-mode escape hatch (run without a Google account). */
  googleSignInContinueLocally: string
  /** The sign-in card's heading when no OAuth client id is configured. */
  googleSignInConfigTitle: string
  /** The sign-in card's explanation of the missing configuration. */
  googleSignInConfigBody: string
  /** The sign-in card's footnote (the password never reaches OPEN-VERSE). */
  googleSignInFootnote: string
  /** The sidebar's account control. */
  googleSignOut: string
  /**
   * The first-run Welcome screen (step 1 of the first-launch gate): the
   * promise under the infinity emblem.
   */
  welcome: {
    headline: string
    body: string
  }
  desktopBootFailedWithMessage: (message: string) => string
  steps: {
    connectingGateway: string
    loadingSettings: string
    loadingSessions: string
    retryingRemoteBackend: string
    startingDesktopConnection: string
    startingHermesDesktop: string
  }
  /**
   * Boot/loading copy for the browser-hosted renderer (the Webapp): a browser tab runs the same
   * cold-boot flow but is not the Desktop app, so its steps and ready message never name one.
   * `lib/boot-copy` selects these under `hostHas('webappCopy')`; native Desktop keeps the
   * `steps`/`ready` copy above.
   */
  webapp: {
    ready: string
    /** The loading screen's headline in a browser tab: never names the Desktop app. */
    loadingHeadline: string
    steps: {
      startingConnection: string
      startingHermes: string
    }
  }
  errors: {
    backgroundExited: string
    backgroundExitedDuringStartup: string
    backendStopped: string
    restartHermes: string
    openLogs: string
    desktopBootFailed: string
    gatewayConnectionLost: string
    gatewayConnectionLostDetail: string
    reconnectNow: string
    connectionSettings: string
    gatewaySignInRequired: string
    gatewaySignInRequiredDetail: string
    signInAgain: string
    ipcBridgeUnavailable: string
  }
  causes: {
    exitedEarly: string
    timedOut: string
    permission: string
    diskFull: string
    portInUse: string
    installMissing: string
  }
  failure: {
    title: string
    description: string
    details: string
    remoteTitle: string
    remoteDescription: string
    webappTitle: string
    webappDescription: string
    retry: string
    repairInstall: string
    useLocalGateway: string
    gatewaySettings: string
    back: string
    openLogs: string
    repairHint: string
    bundledReinstallHint: string
    reinstallApp: string
    remoteSignInHint: (signInLabel: string) => string
    signOutAndSignIn: string
    remoteFailureHint: string
    cloudDownTitle: string
    cloudDownDescription: string
    cloudDownHint: string
    cloudDownCheckPortal: string
    cloudDownDiscord: string
    hideRecentLogs: string
    showRecentLogs: string
    signedInTitle: string
    signedInMessage: string
    signInIncompleteTitle: string
    signInIncompleteMessage: string
    browserSignInIncompleteMessage: string
    signInFailed: string
    signInToRemoteGateway: string
    signInWithProvider: (provider: string) => string
    identityProvider: string
  }
  // The blocked boot screen while an earlier update still holds the install (R8 D3).
  updateHold: {
    title: string
    titleUnverified: string
    description: string
    heldByProcess: (pid: number) => string
    heldUnknown: string
    unverified: string
    since: (time: string) => string
    lastChecked: (time: string) => string
    recoveryHint: string
    checkAgain: string
    quit: string
    openLogs: string
    startAnyway: string
    confirmTitle: string
    confirmBody: string
    confirmKeepWaiting: string
    confirmStart: string
    startAnywayRefused: string
  }
}
