import type { TranslationOverrides } from './define-locale'

// The boot screen's copy, composed by ru.ts.
export const ruBoot = {
  boot: {
    ready: 'OPEN-VERSE Desktop готов',
    loadingDesktopHeadline: 'OPEN-VERSE',
    loadingSubtitle: 'BY CN2',
    statusLine: 'ИНИЦИАЛИЗАЦИЯ CN2...',
    statusDetail: 'ИНИЦИАЛИЗАЦИЯ CN2...',
    statusDetailConnecting: 'ПОДКЛЮЧЕНИЕ К ЛОКАЛЬНОМУ ШЛЮЗУ • ЗАГРУЗКА ПАМЯТИ И MCP ИНСТРУМЕНТОВ • v{version}',
    statusDetailConnected: 'ШЛЮЗ ПОДКЛЮЧЕН • ИНИЦИАЛИЗАЦИЯ AI ОС... • v{version}',
    statusDetailError: 'ОШИБКА ШЛЮЗА • ПОВТОРНАЯ ПОПЫТКА ПОДКЛЮЧЕНИЯ • v{version}',
    // The brand splash's gateway status line and the Get Started control.
    gatewayStatusConnecting: 'Подключение к локальному шлюзу...',
    gatewayStatusConnected: 'Шлюз подключён.',
    gatewayStatusUnavailable: 'Шлюз недоступен — повторная попытка.',
    getStarted: 'Начать',
    continueAnyway: 'Продолжить',
    // The workspace banner that replaces the splash when the gateway is late.
    gatewayPendingTitle: 'Всё ещё подключаемся к локальному шлюзу',
    gatewayPendingMessage:
      'Рабочая область открыта, пока OPEN-VERSE завершает подключение. Повторите попытку, если подключение не началось.',
    desktopBootFailedWithMessage: message => `Не удалось запустить приложение: ${message}`,
    // Экран загрузки для пользователя, который уже вошёл в систему.
    loadingInitializing: 'ИНИЦИАЛИЗАЦИЯ CN2...',
    loadingMemories: 'ЗАГРУЗКА ПАМЯТИ И РАБОЧЕЙ ОБЛАСТИ',
    loadingGatewayReady: 'ШЛЮЗ ГОТОВ',
    loadingGatewayConnecting: 'ПОДКЛЮЧЕНИЕ К ШЛЮЗУ',
    loadingSecureInstance: 'БЕЗОПАСНЫЙ ЛОКАЛЬНЫЙ ЭКЗЕМПЛЯР',
    // Обязательный вход через Google при первой установке.
    googleSignInTitle: 'Войдите в OPEN-VERSE',
    googleSignInBody:
      'Используйте учётную запись Google. Браузер откроет собственный выбор аккаунтов Google — выберите любой аккаунт, уже выполнивший вход на этом устройстве, или добавьте другой.',
    googleSignInContinue: 'Продолжить с Google',
    googleSignInOpening: 'Открываем вход через Google в браузере...',
    googleSignInWaiting: 'Ожидание входа через Google в браузере...',
    googleSignInReopen: 'Открыть браузер снова',
    googleSignInCancel: 'Отмена',
    googleSignInContinueLocally: 'Продолжить без входа в аккаунт',
    googleSignInConfigTitle: 'Вход через Google ещё не настроен',
    googleSignInConfigBody:
      'Администратор должен один раз задать OAuth Desktop Client ID для этой установки:',
    googleSignInFootnote:
      'OPEN-VERSE никогда не запрашивает пароль Google. Вход выполняется на странице Google в вашем браузере.',
    googleSignOut: 'Выйти',
    steps: {
      connectingGateway: 'Подключение к шлюзу',
      loadingSettings: 'Загрузка настроек OPEN-VERSE',
      loadingSessions: 'Загрузка последних сеансов',
      retryingRemoteBackend: 'Переподключение к удалённому бэкенду OPEN-VERSE…',
      startingDesktopConnection: 'Запуск подключения приложения',
      startingHermesDesktop: 'Запуск OPEN-VERSE Desktop…'
    },
    // Тексты запуска Webapp: вкладка браузера не называет десктопное приложение (lib/boot-copy).
    webapp: {
      ready: 'OPEN-VERSE готов',
      loadingHeadline: 'Загрузка веб-приложения…',
      steps: {
        startingConnection: 'Запуск подключения',
        startingHermes: 'Запускаем OPEN-VERSE…'
      }
    },
    errors: {
      backgroundExited: 'Фоновый процесс OPEN-VERSE завершён.',
      backgroundExitedDuringStartup: 'Фоновый процесс OPEN-VERSE завершился при запуске.',
      backendStopped: 'Бэкенд остановлен',
      desktopBootFailed: 'Не удалось запустить приложение',
      gatewayConnectionLost: 'Соединение с шлюзом потеряно',
      gatewaySignInRequired: 'Требуется вход в шлюз',
      ipcBridgeUnavailable: 'IPC-мост приложения недоступен.'
    },
    failure: {
      title: 'OPEN-VERSE не удалось запустить',
      description:
        'Фоновый шлюз не запустился. Попробуйте один из шагов восстановления ниже. Ничто из этого не удаляет ваши чаты и настройки.',
      remoteTitle: 'Требуется вход в удалённый шлюз',
      remoteDescription:
        'Сессия удалённого шлюза истекла. Войдите снова, чтобы переподключиться. Ничто из этого не удаляет ваши чаты и настройки.',
      retry: 'Повторить',
      repairInstall: 'Восстановить установку',
      useLocalGateway: 'Использовать локальный шлюз',
      gatewaySettings: 'Настройки шлюза',
      back: 'Назад',
      openLogs: 'Открыть журналы',
      repairHint: 'Восстановление перезапускает установщик — на чистой машине это может занять несколько минут.',
      remoteSignInHint: signInLabel =>
        `Выход из сохранённой сессии удалённого браузера, затем открытие ${signInLabel}. Чтобы перейти на встроенный бэкенд, используйте локальный шлюз.`,
      signOutAndSignIn: 'Выйти и войти',
      remoteFailureHint: 'Проверьте URL шлюза и вход в настройках шлюза или переключитесь на локальный шлюз.',
      hideRecentLogs: 'Скрыть недавние журналы',
      showRecentLogs: 'Показать недавние журналы',
      signedInTitle: 'Вы вошли в систему',
      signedInMessage: 'Переподключение к удалённому шлюзу…',
      signInIncompleteTitle: 'Вход не завершён',
      signInIncompleteMessage: 'Окно входа закрылось до завершения аутентификации.',
      signInFailed: 'Не удалось войти',
      signInToRemoteGateway: 'Войти в удалённый шлюз',
      signInWithProvider: provider => `Войти через ${provider}`,
      identityProvider: 'вашему провайдеру аутентификации'
    }
  }
} satisfies Pick<TranslationOverrides, 'boot'>
