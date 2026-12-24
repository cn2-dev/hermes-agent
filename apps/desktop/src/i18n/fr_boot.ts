import type { TranslationOverrides } from './define-locale'

// The boot screen's copy (including the update-hold screen), composed by fr.ts.
export const frBoot = {
  boot: {
    ready: 'OPEN-VERSE Desktop est prêt',
    loadingDesktopHeadline: 'OPEN-VERSE',
    loadingSubtitle: 'BY CN2',
    statusLine: 'INITIALISATION DE CN2...',
    statusDetail: 'INITIALISATION DE CN2...',
    statusDetailConnecting: 'CONNEXION AU GATEWAY LOCAL • CHARGEMENT MÉMOIRES & OUTILS MCP • v{version}',
    statusDetailConnected: 'GATEWAY CONNECTÉ • INITIALISATION DE VOTRE OS IA... • v{version}',
    statusDetailError: 'ERREUR GATEWAY • RECONNEXION EN COURS • v{version}',
    // The brand splash's gateway status line and the Get Started control.
    gatewayStatusConnecting: 'Connexion au gateway local...',
    gatewayStatusConnected: 'Gateway connecté.',
    gatewayStatusUnavailable: 'Gateway indisponible — nouvelle tentative.',
    getStarted: 'Commencer',
    continueAnyway: 'Continuer',
    // The workspace banner that replaces the splash when the gateway is late.
    gatewayPendingTitle: 'Toujours en connexion au gateway local',
    gatewayPendingMessage:
      "L'espace de travail est ouvert pendant qu'OPEN-VERSE finit de se connecter. Réessayez si rien ne se passe.",
    desktopBootFailedWithMessage: message => `Échec du démarrage : ${message}`,
    // L'écran de chargement de l'utilisateur déjà connecté.
    loadingInitializing: 'INITIALISATION DE CN2...',
    loadingMemories: 'CHARGEMENT DE LA MÉMOIRE ET DE L’ESPACE DE TRAVAIL',
    loadingGatewayReady: 'GATEWAY PRÊT',
    loadingGatewayConnecting: 'CONNEXION AU GATEWAY',
    loadingSecureInstance: 'INSTANCE LOCALE SÉCURISÉE',
    // La connexion Google obligatoire à la première installation.
    googleSignInTitle: 'Connectez-vous à OPEN-VERSE',
    googleSignInBody:
      'Utilisez votre compte Google. Votre navigateur ouvre le sélecteur de comptes de Google : choisissez un compte déjà connecté sur cet appareil, ou ajoutez-en un autre.',
    googleSignInContinue: 'Continuer avec Google',
    googleSignInOpening: 'Ouverture de la connexion Google dans votre navigateur...',
    googleSignInWaiting: 'En attente de la connexion Google dans votre navigateur...',
    googleSignInReopen: 'Rouvrir le navigateur',
    googleSignInCancel: 'Annuler',
    googleSignInContinueLocally: 'Continuer sans se connecter',
    googleSignInConfigTitle: 'La connexion Google n’est pas encore configurée',
    googleSignInConfigBody:
      'Un administrateur doit définir une fois l’identifiant client OAuth Desktop pour cette installation :',
    googleSignInFootnote:
      'OPEN-VERSE ne demande jamais votre mot de passe Google. La connexion a lieu sur la page de Google, dans votre navigateur.',
    googleSignOut: 'Se déconnecter',
    steps: {
      connectingGateway: 'Connexion au gateway desktop',
      loadingSettings: 'Chargement des paramètres OPEN-VERSE',
      loadingSessions: 'Chargement des sessions récentes',
      retryingRemoteBackend: 'Reconnexion au backend OPEN-VERSE distant…',
      startingDesktopConnection: 'Démarrage de la connexion desktop',
      startingHermesDesktop: 'Démarrage de OPEN-VERSE Desktop…'
    },
    // Les textes de démarrage de la Webapp : un onglet de navigateur ne nomme pas l’app de bureau (lib/boot-copy).
    webapp: {
      ready: 'OPEN-VERSE est prêt',
      loadingHeadline: 'Chargement de l’app web…',
      steps: {
        startingConnection: 'Démarrage de la connexion',
        startingHermes: 'Démarrage de OPEN-VERSE…'
      }
    },
    errors: {
      backgroundExited: "Le processus en arrière-plan de OPEN-VERSE s'est arrêté.",
      backgroundExitedDuringStartup: "Le processus en arrière-plan de OPEN-VERSE s'est arrêté pendant le démarrage.",
      backendStopped: 'Backend arrêté',
      restartHermes: 'Redémarrer OPEN-VERSE',
      openLogs: 'Ouvrir les journaux',
      desktopBootFailed: 'Échec du démarrage',
      gatewayConnectionLost: 'Connexion au gateway perdue',
      gatewayConnectionLostDetail:
        'Nouvelle tentative en arrière-plan. Vous pouvez continuer à lire et rédiger — ouvrez les paramètres du gateway si le problème persiste.',
      reconnectNow: 'Se reconnecter maintenant',
      connectionSettings: 'Paramètres de connexion',
      gatewaySignInRequired: 'Connexion au gateway requise',
      gatewaySignInRequiredDetail:
        'Reconnectez-vous pour rétablir la connexion. Vos conversations et paramètres sont en sécurité.',
      signInAgain: 'Se reconnecter',
      ipcBridgeUnavailable: 'Le pont IPC du desktop est indisponible.'
    },
    causes: {
      exitedEarly: "Le service en arrière-plan de OPEN-VERSE s'est arrêté juste après son démarrage.",
      timedOut: "Le service en arrière-plan de OPEN-VERSE n'a pas répondu à temps.",
      permission: "OPEN-VERSE n'a pas pu écrire dans son dossier de données (problème d'autorisation).",
      diskFull: "Le disque est plein ; OPEN-VERSE n'a donc pas pu démarrer.",
      portInUse: 'Un autre programme utilise le port réseau nécessaire à OPEN-VERSE.',
      installMissing:
        "Une partie de l'installation de OPEN-VERSE est manquante. Choisissez Réparer l'installation pour la restaurer."
    },
    failure: {
      title: "OPEN-VERSE n'a pas pu démarrer",
      description:
        "Le gateway en arrière-plan n'a pas pu se lancer. Essayez l'une des étapes de récupération ci-dessous. Rien ici ne supprime vos conversations ou paramètres.",
      details: 'Détails',
      remoteTitle: 'Connexion au gateway distante requise',
      remoteDescription:
        'Votre session de gateway distante a expiré. Connectez-vous à nouveau pour vous reconnecter. Rien ici ne supprime vos conversations ou paramètres.',
      retry: 'Réessayer',
      repairInstall: "Réparer l'installation",
      useLocalGateway: 'Utiliser le gateway local',
      gatewaySettings: 'Paramètres du gateway',
      back: 'Retour',
      openLogs: 'Ouvrir les journaux',
      repairHint: "La réparation relance l'installateur et peut prendre quelques minutes sur une machine neuve.",
      remoteSignInHint: signInLabel =>
        `Déconnecte la session navigateur distante enregistrée, puis ouvre ${signInLabel}. Utilisez le gateway local pour passer au backend intégré.`,
      signOutAndSignIn: 'Se déconnecter et se reconnecter',
      remoteFailureHint:
        "Vérifiez l'URL du gateway et la connexion dans les paramètres du gateway, ou passez au gateway local.",
      cloudDownTitle: "L'agent Nous Cloud est indisponible",
      cloudDownDescription:
        "L'agent cloud géré par Nous auquel ce gateway se connecte renvoie une erreur serveur. Il ne peut pas être redémarré depuis ici — vérifiez son état, passez au gateway local ou contactez l'assistance.",
      cloudDownHint:
        "Les boutons ci-dessous ouvrent le portail Nous, pour consulter et contrôler l'instance, ainsi que notre Discord pour obtenir de l'aide.",
      cloudDownCheckPortal: "Vérifier l'état sur le portail",
      cloudDownDiscord: "Obtenir de l'aide sur Discord",
      hideRecentLogs: 'Masquer les journaux récents',
      showRecentLogs: 'Afficher les journaux récents',
      signedInTitle: 'Connecté',
      signedInMessage: 'Reconnexion au gateway distante…',
      signInIncompleteTitle: 'Connexion incomplète',
      signInIncompleteMessage: "La fenêtre de connexion s'est fermée avant la fin de l'authentification.",
      browserSignInIncompleteMessage: "La connexion n'a pas été terminée dans le navigateur.",
      signInFailed: 'Échec de la connexion',
      signInToRemoteGateway: 'Se connecter au gateway distante',
      signInWithProvider: provider => `Se connecter avec ${provider}`,
      identityProvider: "votre fournisseur d'identité"
    },
    updateHold: {
      title: 'Une mise à jour précédente bloque encore OPEN-VERSE',
      titleUnverified: 'OPEN-VERSE ne peut pas confirmer la fin de la dernière mise à jour',
      description:
        "OPEN-VERSE attend avant de démarrer pour ne pas charger des fichiers qu'une mise à jour modifie peut-être encore. Il démarre tout seul dès que le blocage cesse.",
      heldByProcess: pid =>
        `La mise à jour (processus ${pid}) s'est terminée, mais un processus qu'elle a lancé bloque encore l'installation de OPEN-VERSE.`,
      heldUnknown:
        "Une mise à jour s'est terminée, mais un processus qu'elle a lancé bloque encore l'installation de OPEN-VERSE.",
      unverified:
        "L'assistant de mise à jour n'a pas pu vérifier qui détient l'installation de OPEN-VERSE. OPEN-VERSE continue de vérifier.",
      since: time => `En attente depuis ${time}`,
      lastChecked: time => `Dernière vérification ${time}`,
      recoveryHint:
        "Cela se règle généralement en quelques minutes. Sinon : quittez OPEN-VERSE, arrêtez les processus git ou hermes restants (ou redémarrez l'ordinateur), puis rouvrez OPEN-VERSE.",
      checkAgain: 'Vérifier à nouveau',
      quit: 'Quitter OPEN-VERSE',
      openLogs: 'Ouvrir les journaux',
      startAnyway: 'Démarrer quand même…',
      confirmTitle: 'Démarrer OPEN-VERSE alors que la mise à jour le bloque encore ?',
      confirmBody:
        'Le processus de mise à jour restant modifie peut-être encore les fichiers de OPEN-VERSE. Démarrer maintenant peut charger une installation à moitié mise à jour, qui risque de ne pas fonctionner avant une nouvelle mise à jour. OPEN-VERSE consigne ce choix dans son journal et laisse le marqueur de mise à jour en place.',
      confirmKeepWaiting: 'Continuer à attendre',
      confirmStart: 'Démarrer quand même',
      startAnywayRefused:
        "Ce qui bloque l'installation a changé avant que OPEN-VERSE puisse démarrer. Vérifiez et réessayez."
    }
  }
} satisfies Pick<TranslationOverrides, 'boot'>
