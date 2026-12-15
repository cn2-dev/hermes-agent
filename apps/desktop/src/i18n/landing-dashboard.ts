import { useI18n } from './context'
import type { BundledLocale } from './types'

export interface LandingDashboardCopy {
  hero: {
    welcome: string
    welcomeDesc: string
    welcomeBack: string
    welcomeBackDesc: string
    newTask: string
    connectApps: string
  }
  capabilities: {
    title: string
    research: { title: string; description: string }
    coding: { title: string; description: string }
    analysis: { title: string; description: string }
    automation: { title: string; description: string }
  }
  telemetry: {
    label: string
    tasksCompleted: string
    agentsActive: string
    routinesRunning: string
    uptime: string
  }
  activeTasks: {
    title: string
    newTask: string
    noTasks: string
    createFirst: string
  }
}

const en: LandingDashboardCopy = {
  hero: {
    welcome: 'Welcome to OPEN-VERSE',
    welcomeDesc: 'Your personal AI operating system. Assign a task to begin.',
    welcomeBack: 'Welcome back',
    welcomeBackDesc: 'Your tasks and agents are ready. What would you like to work on?',
    newTask: 'New Task',
    connectApps: 'Connect Apps'
  },
  capabilities: {
    title: 'CAPABILITIES',
    research: {
      title: 'Research',
      description: 'Deep research, competitive analysis, literature reviews with citations'
    },
    coding: {
      title: 'Coding',
      description: 'Write, refactor, debug, and ship code across any language or framework'
    },
    analysis: {
      title: 'Analysis',
      description: 'Data analysis, visualization, pattern detection, and insights'
    },
    automation: {
      title: 'Automation',
      description: 'Workflows, routines, scheduled tasks, and app integrations'
    }
  },
  telemetry: {
    label: 'System Telemetry',
    tasksCompleted: 'Tasks Completed',
    agentsActive: 'Agents Active',
    routinesRunning: 'Routines Running',
    uptime: 'Uptime'
  },
  activeTasks: {
    title: 'ACTIVE TASKS',
    newTask: 'New Task',
    noTasks: 'No active tasks yet. Create your first task to get started.',
    createFirst: 'Create First Task'
  }
}

const fr: LandingDashboardCopy = {
  hero: {
    welcome: 'Bienvenue dans OPEN-VERSE',
    welcomeDesc: 'Votre système d\'exploitation IA personnel. Assignez une tâche pour commencer.',
    welcomeBack: 'Bon retour',
    welcomeBackDesc: 'Vos tâches et agents sont prêts. Sur quoi voulez-vous travailler ?',
    newTask: 'Nouvelle tâche',
    connectApps: 'Connecter les apps'
  },
  capabilities: {
    title: 'CAPACITÉS',
    research: {
      title: 'Recherche',
      description: 'Recherche approfondie, analyse concurrentielle, revues de littérature avec citations'
    },
    coding: {
      title: 'Codage',
      description: 'Écrire, refactorer, déboguer et livrer du code dans n\'importe quel langage'
    },
    analysis: {
      title: 'Analyse',
      description: 'Analyse de données, visualisation, détection de patterns et insights'
    },
    automation: {
      title: 'Automatisation',
      description: 'Workflows, routines, tâches planifiées et intégrations d\'apps'
    }
  },
  telemetry: {
    label: 'Télémétrie Système',
    tasksCompleted: 'Tâches terminées',
    agentsActive: 'Agents actifs',
    routinesRunning: 'Routines en cours',
    uptime: 'Temps d\'activité'
  },
  activeTasks: {
    title: 'TÂCHES ACTIVES',
    newTask: 'Nouvelle tâche',
    noTasks: 'Aucune tâche active pour l\'instant. Créez votre première tâche pour commencer.',
    createFirst: 'Créer la première tâche'
  }
}

const de: LandingDashboardCopy = {
  hero: {
    welcome: 'Willkommen bei OPEN-VERSE',
    welcomeDesc: 'Dein persönliches KI-Betriebssystem. Weise eine Aufgabe zu, um zu beginnen.',
    welcomeBack: 'Willkommen zurück',
    welcomeBackDesc: 'Deine Aufgaben und Agenten sind bereit. Woran möchtest du arbeiten?',
    newTask: 'Neue Aufgabe',
    connectApps: 'Apps verbinden'
  },
  capabilities: {
    title: 'FÄHIGKEITEN',
    research: {
      title: 'Recherche',
      description: 'Tiefe Recherche, Wettbewerbsanalyse, Literaturreviews mit Zitaten'
    },
    coding: {
      title: 'Codieren',
      description: 'Code schreiben, refactoren, debuggen und in jeder Sprache/Framework bereitstellen'
    },
    analysis: {
      title: 'Analyse',
      description: 'Datenanalyse, Visualisierung, Mustererkennung und Insights'
    },
    automation: {
      title: 'Automatisierung',
      description: 'Workflows, Routinen, geplante Aufgaben und App-Integrationen'
    }
  },
  telemetry: {
    label: 'System-Telemetrie',
    tasksCompleted: 'Abgeschlossene Aufgaben',
    agentsActive: 'Aktive Agenten',
    routinesRunning: 'Laufende Routinen',
    uptime: 'Betriebszeit'
  },
  activeTasks: {
    title: 'AKTIVE AUFGABEN',
    newTask: 'Neue Aufgabe',
    noTasks: 'Noch keine aktiven Aufgaben. Erstelle deine erste Aufgabe, um zu starten.',
    createFirst: 'Erste Aufgabe erstellen'
  }
}

const es: LandingDashboardCopy = {
  hero: {
    welcome: 'Te damos la bienvenida a OPEN-VERSE',
    welcomeDesc: 'Tu sistema operativo de IA personal. Asigna una tarea para comenzar.',
    welcomeBack: 'Hola de nuevo',
    welcomeBackDesc: 'Tus tareas y agentes están listos. ¿En qué quieres trabajar?',
    newTask: 'Nueva tarea',
    connectApps: 'Conectar apps'
  },
  capabilities: {
    title: 'CAPACIDADES',
    research: {
      title: 'Investigación',
      description: 'Investigación profunda, análisis competitivo, revisiones bibliográficas con citas'
    },
    coding: {
      title: 'Programación',
      description: 'Escribir, refactorizar, depurar y entregar código en cualquier lenguaje'
    },
    analysis: {
      title: 'Análisis',
      description: 'Análisis de datos, visualización, detección de patrones e insights'
    },
    automation: {
      title: 'Automatización',
      description: 'Workflows, rutinas, tareas programadas e integraciones de apps'
    }
  },
  telemetry: {
    label: 'Telemetría del Sistema',
    tasksCompleted: 'Tareas completadas',
    agentsActive: 'Agentes activos',
    routinesRunning: 'Rutinas en ejecución',
    uptime: 'Tiempo activo'
  },
  activeTasks: {
    title: 'TAREAS ACTIVAS',
    newTask: 'Nueva tarea',
    noTasks: 'No hay tareas activas aún. Crea tu primera tarea para comenzar.',
    createFirst: 'Crear primera tarea'
  }
}

const ja: LandingDashboardCopy = {
  hero: {
    welcome: 'OPEN-VERSE へようこそ',
    welcomeDesc: 'あなた専用の AI オペレーティングシステム。タスクを割り当てて始めましょう。',
    welcomeBack: 'おかえりなさい',
    welcomeBackDesc: 'タスクとエージェントの準備ができています。何に取り組みますか？',
    newTask: '新しいタスク',
    connectApps: 'アプリを接続'
  },
  capabilities: {
    title: '機能',
    research: {
      title: 'リサーチ',
      description: '深層リサーチ、競合分析、引用付き文献レビュー'
    },
    coding: {
      title: 'コーディング',
      description: 'あらゆる言語・フレームワークでコードの作成、リファクタ、デバッグ、リリース'
    },
    analysis: {
      title: '分析',
      description: 'データ分析、可視化、パターン検出、インサイト'
    },
    automation: {
      title: '自動化',
      description: 'ワークフロー、ルーチン、スケジュールタスク、アプリ連携'
    }
  },
  telemetry: {
    label: 'システムテレメトリ',
    tasksCompleted: '完了タスク',
    agentsActive: 'アクティブなエージェント',
    routinesRunning: '実行中のルーチン',
    uptime: '稼働時間'
  },
  activeTasks: {
    title: 'アクティブなタスク',
    newTask: '新しいタスク',
    noTasks: 'まだアクティブなタスクはありません。最初のタスクを作成して始めましょう。',
    createFirst: '最初のタスクを作成'
  }
}

const zh: LandingDashboardCopy = {
  hero: {
    welcome: '欢迎使用 OPEN-VERSE',
    welcomeDesc: '你的个人 AI 操作系统。分配一个任务即可开始。',
    welcomeBack: '欢迎回来',
    welcomeBackDesc: '你的任务和智能体已就绪。想要处理什么工作？',
    newTask: '新建任务',
    connectApps: '连接应用'
  },
  capabilities: {
    title: '能力',
    research: {
      title: '研究',
      description: '深度研究、竞争分析、带引用的文献综述'
    },
    coding: {
      title: '编程',
      description: '在任何语言或框架中编写、重构、调试和交付代码'
    },
    analysis: {
      title: '分析',
      description: '数据分析、可视化、模式检测和洞察'
    },
    automation: {
      title: '自动化',
      description: '工作流、例程、定时任务和应用集成'
    }
  },
  telemetry: {
    label: '系统遥测',
    tasksCompleted: '已完成任务',
    agentsActive: '活跃智能体',
    routinesRunning: '运行中例程',
    uptime: '运行时间'
  },
  activeTasks: {
    title: '活跃任务',
    newTask: '新建任务',
    noTasks: '暂无活跃任务。创建你的第一个任务以开始。',
    createFirst: '创建第一个任务'
  }
}

const zhHant: LandingDashboardCopy = {
  hero: {
    welcome: '歡迎使用 OPEN-VERSE',
    welcomeDesc: '你的個人 AI 作業系統。分配一項任務即可開始。',
    welcomeBack: '歡迎回來',
    welcomeBackDesc: '你的任務和代理已就緒。想要處理什麼工作？',
    newTask: '新建任務',
    connectApps: '連接應用'
  },
  capabilities: {
    title: '能力',
    research: {
      title: '研究',
      description: '深度研究、競爭分析、帶引用的文獻綜述'
    },
    coding: {
      title: '編程',
      description: '在任何語言或框架中編寫、重構、調試和交付代碼'
    },
    analysis: {
      title: '分析',
      description: '數據分析、可視化、模式檢測和洞察'
    },
    automation: {
      title: '自動化',
      description: '工作流、例程、定時任務和應用集成'
    }
  },
  telemetry: {
    label: '系統遙測',
    tasksCompleted: '已完成任務',
    agentsActive: '活躍代理',
    routinesRunning: '執行中例程',
    uptime: '運行時間'
  },
  activeTasks: {
    title: '活躍任務',
    newTask: '新建任務',
    noTasks: '暫無活躍任務。創建你的第一個任務以開始。',
    createFirst: '創建第一個任務'
  }
}

const ru: LandingDashboardCopy = {
  hero: {
    welcome: 'Добро пожаловать в OPEN-VERSE',
    welcomeDesc: 'Ваша персональная ИИ-операционная система. Назначьте задачу, чтобы начать.',
    welcomeBack: 'С возвращением',
    welcomeBackDesc: 'Ваши задачи и агенты готовы. Над чем хотите поработать?',
    newTask: 'Новая задача',
    connectApps: 'Подключить приложения'
  },
  capabilities: {
    title: 'ВОЗМОЖНОСТИ',
    research: {
      title: 'Исследование',
      description: 'Глубокое исследование, конкурентный анализ, обзоры литературы с цитированием'
    },
    coding: {
      title: 'Программирование',
      description: 'Написание, рефакторинг, отладка и развертывание кода на любом языке'
    },
    analysis: {
      title: 'Анализ',
      description: 'Анализ данных, визуализация, обнаружение паттернов и инсайты'
    },
    automation: {
      title: 'Автоматизация',
      description: 'Рабочие процессы, рутины, запланированные задачи и интеграции приложений'
    }
  },
  telemetry: {
    label: 'Телеметрия системы',
    tasksCompleted: 'Выполненные задачи',
    agentsActive: 'Активные агенты',
    routinesRunning: 'Запущенные рутины',
    uptime: 'Время работы'
  },
  activeTasks: {
    title: 'АКТИВНЫЕ ЗАДАЧИ',
    newTask: 'Новая задача',
    noTasks: 'Пока нет активных задач. Создайте свою первую задачу, чтобы начать.',
    createFirst: 'Создать первую задачу'
  }
}

const ar: LandingDashboardCopy = {
  hero: {
    welcome: 'مرحباً بك في OPEN-VERSE',
    welcomeDesc: 'نظام التشغيل الذكي الشخصي الخاص بك. أوكل مهمة للبدء.',
    welcomeBack: 'أهلاً بعودتك',
    welcomeBackDesc: 'مهامك ووكلاؤك جاهزون. ما الذي تود العمل عليه؟',
    newTask: 'مهمة جديدة',
    connectApps: 'ربط التطبيقات'
  },
  capabilities: {
    title: 'القدرات',
    research: {
      title: 'البحث',
      description: 'البحث العميق، التحليل التنافسي، مراجعات الأدبيات مع الاستشهادات'
    },
    coding: {
      title: 'البرمجة',
      description: 'كتابة، إعادة هيكلة، تصحيح، وشحن الكود عبر أي لغة أو إطار عمل'
    },
    analysis: {
      title: 'التحليل',
      description: 'تحليل البيانات، التصور، اكتشاف الأنماط، والرؤى'
    },
    automation: {
      title: 'الأتمتة',
      description: 'سير العمل، الروتين، المهام المجدولة، وتكامل التطبيقات'
    }
  },
  telemetry: {
    label: 'قياس النظام عن بعد',
    tasksCompleted: 'المهام المكتملة',
    agentsActive: 'الوكلاء النشطون',
    routinesRunning: 'الروتينات الجارية',
    uptime: 'وقت التشغيل'
  },
  activeTasks: {
    title: 'المهام النشطة',
    newTask: 'مهمة جديدة',
    noTasks: 'لا توجد مهام نشطة بعد. أنشئ مهمتك الأولى للبدء.',
    createFirst: 'إنشاء أول مهمة'
  }
}

export const landingDashboardCopy: Record<BundledLocale, LandingDashboardCopy> = {
  en, fr, de, es, ja, zh, 'zh-hant': zhHant, ru, ar
}

/** Hook to access landing dashboard copy with full type safety. */
export function useLandingDashboardCopy(): LandingDashboardCopy {
  const { locale } = useI18n()
  return landingDashboardCopy[locale as BundledLocale] ?? en
}