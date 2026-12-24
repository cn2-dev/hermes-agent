import type { TranslationOverrides } from './define-locale'

// The boot screen's copy, composed by ja.ts.
export const jaBoot = {
  boot: {
    ready: 'OPEN-VERSE Desktop の準備ができました',
    loadingDesktopHeadline: 'OPEN-VERSE',
    loadingSubtitle: 'BY CN2',
    statusLine: 'CN2を初期化中...',
    statusDetail: 'CN2を初期化中...',
    statusDetailConnecting: 'ローカルゲートウェイに接続中 • メモリとMCPツールを読み込み中 • v{version}',
    statusDetailConnected: 'ゲートウェイ接続完了 • AI OSを初期化中... • v{version}',
    statusDetailError: 'ゲートウェイエラー • 再接続を試行中 • v{version}',
    // The brand splash's gateway status line and the Get Started control.
    gatewayStatusConnecting: 'ローカルゲートウェイに接続中...',
    gatewayStatusConnected: 'ゲートウェイ接続完了。',
    gatewayStatusUnavailable: 'ゲートウェイを利用できません — 再試行中。',
    getStarted: 'はじめる',
    continueAnyway: '続行',
    // The workspace banner that replaces the splash when the gateway is late.
    gatewayPendingTitle: 'ローカルゲートウェイに接続中です',
    gatewayPendingMessage:
      'OPEN-VERSE が接続を完了する間もワークスペースは開いています。始まらない場合は再試行してください。',
    desktopBootFailedWithMessage: message => `デスクトップの起動に失敗しました: ${message}`,
    // サインイン済みユーザー向けの読み込み画面。
    loadingInitializing: 'CN2 を初期化しています...',
    loadingMemories: 'メモリとワークスペースを読み込み中',
    loadingGatewayReady: 'ゲートウェイ準備完了',
    loadingGatewayConnecting: 'ゲートウェイに接続中',
    loadingSecureInstance: 'セキュアなローカルインスタンス',
    // 初回インストール時の必須 Google サインイン。
    googleSignInTitle: 'OPEN-VERSE にサインイン',
    googleSignInBody:
      'Google アカウントを使用します。ブラウザーが Google のアカウント選択画面を開きます。この端末でサインイン済みのアカウントを選ぶか、別のアカウントを追加してください。',
    googleSignInContinue: 'Google で続行',
    googleSignInOpening: 'ブラウザーで Google サインインを開いています...',
    googleSignInWaiting: 'ブラウザーでの Google サインインを待っています...',
    googleSignInReopen: 'ブラウザーをもう一度開く',
    googleSignInCancel: 'キャンセル',
    googleSignInContinueLocally: 'ログインせずに続行',
    googleSignInConfigTitle: 'Google サインインはまだ設定されていません',
    googleSignInConfigBody:
      'このインストール用に OAuth デスクトップクライアント ID を一度設定する必要があります:',
    googleSignInFootnote:
      'OPEN-VERSE が Google のパスワードを尋ねることは決してありません。サインインはブラウザーの Google のページで行われます。',
    googleSignOut: 'サインアウト',
    steps: {
      connectingGateway: 'ライブデスクトップゲートウェイに接続中',
      loadingSettings: 'OPEN-VERSE の設定を読み込み中',
      loadingSessions: '最近のセッションを読み込み中',
      retryingRemoteBackend: 'リモート OPEN-VERSE バックエンドに再接続中…',
      startingDesktopConnection: 'デスクトップ接続を開始中',
      startingHermesDesktop: 'OPEN-VERSE Desktop を起動中…'
    },
    // Webapp の起動時テキスト：ブラウザータブはデスクトップアプリを名乗らない（lib/boot-copy）。
    webapp: {
      ready: 'OPEN-VERSE の準備ができました',
      loadingHeadline: 'Web アプリを読み込み中…',
      steps: {
        startingConnection: '接続を開始中',
        startingHermes: 'OPEN-VERSE を起動中…'
      }
    },
    errors: {
      backgroundExited: 'OPEN-VERSE バックグラウンドプロセスが終了しました。',
      backgroundExitedDuringStartup: '起動中に OPEN-VERSE バックグラウンドプロセスが終了しました。',
      backendStopped: 'バックエンドが停止しました',
      desktopBootFailed: 'デスクトップの起動に失敗しました',
      gatewayConnectionLost: 'ゲートウェイへの接続が切断されました',
      gatewayConnectionLostDetail:
        'Still retrying in the background. You can keep reading and drafting — open Gateway settings if this persists.',
      gatewaySignInRequired: 'ゲートウェイへのサインインが必要です',
      ipcBridgeUnavailable: 'デスクトップ IPC ブリッジが利用できません。'
    },
    failure: {
      title: 'OPEN-VERSE を起動できませんでした',
      description:
        'バックグラウンドゲートウェイが起動しませんでした。以下の回復手順をお試しください。チャットや設定は削除されません。',
      remoteTitle: 'リモートゲートウェイへのサインインが必要です',
      remoteDescription:
        'リモートゲートウェイのセッションが期限切れです。再接続するにはもう一度サインインしてください。チャットや設定は削除されません。',
      retry: '再試行',
      repairInstall: 'インストールを修復',
      useLocalGateway: 'ローカルゲートウェイを使用',
      gatewaySettings: 'ゲートウェイ設定',
      back: '戻る',
      openLogs: 'ログを開く',
      repairHint: '修復はインストーラーを再実行します。新しいマシンでは数分かかる場合があります。',
      remoteSignInHint: signInLabel =>
        `保存済みのリモートブラウザセッションからサインアウトし、${signInLabel}を開きます。代わりにバンドルされたバックエンドに切り替えるには「ローカルゲートウェイを使用」を選択してください。`,
      signOutAndSignIn: 'サインアウトして再サインイン',
      remoteFailureHint:
        '「ゲートウェイ設定」でゲートウェイの URL とサインインを確認するか、ローカルゲートウェイに切り替えてください。',
      cloudDownTitle: 'Nous Cloud エージェントが停止しています',
      cloudDownDescription:
        'このゲートウェイが接続している Nous 管理のクラウドエージェントがサーバーエラーを返しています。ここから再起動することはできません。ステータスを確認するか、ローカルゲートウェイに切り替えるか、サポートに連絡してください。',
      cloudDownHint:
        '下のボタンから Nous Portal（インスタンスの状態と操作）を開くか、Discord でサポートを受けられます。',
      cloudDownCheckPortal: 'Portal のステータスを確認',
      cloudDownDiscord: 'Discord でサポートを受ける',
      hideRecentLogs: '最近のログを非表示',
      showRecentLogs: '最近のログを表示',
      signedInTitle: 'サインインしました',
      signedInMessage: 'リモートゲートウェイに再接続中…',
      signInIncompleteTitle: 'サインインが完了していません',
      signInIncompleteMessage: '認証が完了する前にログインウィンドウが閉じられました。',
      signInFailed: 'サインインに失敗しました',
      signInToRemoteGateway: 'リモートゲートウェイにサインイン',
      signInWithProvider: provider => `${provider} でサインイン`,
      identityProvider: 'ID プロバイダー'
    }
  }
} satisfies Pick<TranslationOverrides, 'boot'>
