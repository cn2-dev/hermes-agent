import { RU_NOUN } from './ru_plural'
import type { BundledLocale } from './types'

export interface SimplifiedAgentsCopy {
  title: string
  description: string
  tasks: string
  agents: string
  settings: string
  library: string
  /** The open Tasks rail destination toggles the task sidebar (Figma 1057:8047 / 1057:8049). */
  hideTasks: string
  showTasks: string
  /** The open Agents, Schedules or Settings destination toggles its page panel the same way. */
  hidePanel: string
  showPanel: string
  /** An agent card's second line when nothing else describes it. */
  noTasks: string
  taskCount: (count: number) => string
  /** The same line when more tasks exist than the list has loaded: a floor ("100+ tasks"). */
  taskCountAtLeast: (count: number) => string
  /** Under an agent's most recent tasks: reveal the rest ("Show all (15)") or fold them back. */
  showAllTasks: (count: number) => string
  showMoreTasks: string
  switchBackToClassic: string
  showFewerTasks: string
  feedbackTitle: string
  feedbackPlaceholder: string
  feedbackThanks: string
  feedbackReasons: {
    missing_tasks: string
    hard_to_navigate: string
    missing_features: string
    prefer_classic: string
    performance: string
    other: string
  }
}

export const simplifiedAgentsCopy: Record<BundledLocale, SimplifiedAgentsCopy> = {
  en: {
    title: 'Redesigned interface',
    description: 'Use the new navigation, sidebar, and task layout. Turn off to restore the classic interface.',
    tasks: 'TASKS',
    agents: 'Agents',
    settings: 'Agent settings',
    library: 'Library',
    hideTasks: 'Hide tasks',
    showTasks: 'Show tasks',
    hidePanel: 'Hide panel',
    showPanel: 'Show panel',
    noTasks: 'No tasks yet',
    taskCount: n => (n === 1 ? '1 task' : `${n} tasks`),
    taskCountAtLeast: n => `${n}+ tasks`,
    showAllTasks: n => `Show all (${n})`,
    showMoreTasks: 'Show more',
    switchBackToClassic: 'Switch back to classic',
    showFewerTasks: 'Show less',
    feedbackTitle: 'Why switch back? (optional)',
    feedbackPlaceholder: 'Choose a reason',
    feedbackThanks: 'Thanks for the feedback.',
    feedbackReasons: {
      missing_tasks: 'I couldn\'t find my tasks',
      hard_to_navigate: 'It was harder to navigate',
      missing_features: 'A feature I need was missing',
      prefer_classic: 'I prefer the classic interface',
      performance: 'It felt slow or buggy',
      other: 'Something else'
    }
  },
  fr: {
    title: 'Interface repensée',
    description:
      'Utiliser la nouvelle navigation, la barre latérale et la disposition des tâches. Désactiver pour retrouver l\'interface classique.',
    tasks: 'TÂCHES',
    agents: 'Agents',
    settings: 'Paramètres de l\'agent',
    library: 'Bibliothèque',
    hideTasks: 'Masquer les tâches',
    showTasks: 'Afficher les tâches',
    hidePanel: 'Masquer le panneau',
    showPanel: 'Afficher le panneau',
    noTasks: 'Aucune tâche',
    taskCount: n => (n === 1 ? '1 tâche' : `${n} tâches`),
    taskCountAtLeast: n => `${n}+ tâches`,
    showAllTasks: n => `Tout afficher (${n})`,
    showMoreTasks: 'Afficher plus',
    switchBackToClassic: 'Revenir à l\'interface classique',
    showFewerTasks: 'Afficher moins',
    feedbackTitle: 'Pourquoi revenir en arrière ? (facultatif)',
    feedbackPlaceholder: 'Choisir une raison',
    feedbackThanks: 'Merci pour votre retour.',
    feedbackReasons: {
      missing_tasks: 'Je ne retrouvais pas mes tâches',
      hard_to_navigate: 'La navigation était plus difficile',
      missing_features: 'Une fonctionnalité me manquait',
      prefer_classic: 'Je préfère l\'interface classique',
      performance: 'C\'était lent ou instable',
      other: 'Autre raison'
    }
  },
  de: {
    title: 'Neue Benutzeroberfläche',
    description:
      'Neue Navigation, Seitenleiste und Aufgabenansicht verwenden. Ausschalten, um zur klassischen Oberfläche zurückzukehren.',
    tasks: 'AUFGABEN',
    agents: 'Agenten',
    settings: 'Agenteneinstellungen',
    library: 'Bibliothek',
    hideTasks: 'Aufgaben ausblenden',
    showTasks: 'Aufgaben einblenden',
    hidePanel: 'Seitenleiste ausblenden',
    showPanel: 'Seitenleiste einblenden',
    noTasks: 'Noch keine Aufgaben',
    taskCount: n => (n === 1 ? '1 Aufgabe' : `${n} Aufgaben`),
    taskCountAtLeast: n => `${n}+ Aufgaben`,
    showAllTasks: n => `Alle anzeigen (${n})`,
    showMoreTasks: 'Mehr anzeigen',
    switchBackToClassic: 'Zur klassischen Oberfläche wechseln',
    showFewerTasks: 'Weniger anzeigen',
    feedbackTitle: 'Warum zurückwechseln? (optional)',
    feedbackPlaceholder: 'Grund auswählen',
    feedbackThanks: 'Danke für dein Feedback.',
    feedbackReasons: {
      missing_tasks: 'Ich konnte meine Aufgaben nicht finden',
      hard_to_navigate: 'Die Navigation war schwieriger',
      missing_features: 'Eine benötigte Funktion fehlte',
      prefer_classic: 'Ich bevorzuge die klassische Oberfläche',
      performance: 'Es war langsam oder fehlerhaft',
      other: 'Etwas anderes'
    }
  },
  es: {
    title: 'Interfaz rediseñada',
    description:
      'Usar la nueva navegación, barra lateral y distribución de tareas. Desactivar para volver a la interfaz clásica.',
    tasks: 'TAREAS',
    agents: 'Agentes',
    settings: 'Ajustes del agente',
    library: 'Biblioteca',
    hideTasks: 'Ocultar tareas',
    showTasks: 'Mostrar tareas',
    hidePanel: 'Ocultar panel',
    showPanel: 'Mostrar panel',
    noTasks: 'Aún no hay tareas',
    taskCount: n => (n === 1 ? '1 tarea' : `${n} tareas`),
    taskCountAtLeast: n => `${n}+ tareas`,
    showAllTasks: n => `Mostrar todo (${n})`,
    showMoreTasks: 'Mostrar más',
    switchBackToClassic: 'Volver a la interfaz clásica',
    showFewerTasks: 'Mostrar menos',
    feedbackTitle: '¿Por qué volver? (opcional)',
    feedbackPlaceholder: 'Elige un motivo',
    feedbackThanks: 'Gracias por tus comentarios.',
    feedbackReasons: {
      missing_tasks: 'No encontraba mis tareas',
      hard_to_navigate: 'Era más difícil navegar',
      missing_features: 'Faltaba una función que necesito',
      prefer_classic: 'Prefiero la interfaz clásica',
      performance: 'Era lento o tenía errores',
      other: 'Otro motivo'
    }
  },
  ja: {
    title: '新しいインターフェース',
    description:
      '新しいナビゲーション、サイドバー、タスクレイアウトを使用します。オフにすると従来のインターフェースに戻ります。',
    tasks: 'タスク',
    agents: 'エージェント',
    settings: 'エージェント設定',
    library: 'ライブラリ',
    hideTasks: 'タスクを隠す',
    showTasks: 'タスクを表示',
    hidePanel: 'パネルを隠す',
    showPanel: 'パネルを表示',
    noTasks: 'タスクはまだありません',
    taskCount: n => `${n} 件のタスク`,
    taskCountAtLeast: n => `${n} 件以上のタスク`,
    showAllTasks: n => `すべて表示 (${n})`,
    showMoreTasks: 'さらに表示',
    switchBackToClassic: 'クラシック表示に戻す',
    showFewerTasks: '表示を減らす',
    feedbackTitle: '元に戻した理由は？（任意）',
    feedbackPlaceholder: '理由を選択',
    feedbackThanks: 'ご意見ありがとうございます。',
    feedbackReasons: {
      missing_tasks: 'タスクが見つからなかった',
      hard_to_navigate: '操作が分かりにくかった',
      missing_features: '必要な機能がなかった',
      prefer_classic: '従来のインターフェースの方が好き',
      performance: '動作が遅い、または不具合があった',
      other: 'その他'
    }
  },
  zh: {
    title: '全新界面',
    description: '使用全新的导航、侧边栏和任务布局。关闭后恢复经典界面。',
    tasks: '任务',
    agents: '智能体',
    settings: '智能体设置',
    library: '资源库',
    hideTasks: '隐藏任务',
    showTasks: '显示任务',
    hidePanel: '隐藏面板',
    showPanel: '显示面板',
    noTasks: '还没有任务',
    taskCount: n => `${n} 个任务`,
    taskCountAtLeast: n => `${n}+ 个任务`,
    showAllTasks: n => `显示全部 (${n})`,
    showMoreTasks: '显示更多',
    switchBackToClassic: '切回经典界面',
    showFewerTasks: '收起',
    feedbackTitle: '为什么切换回来？（可选）',
    feedbackPlaceholder: '选择原因',
    feedbackThanks: '感谢你的反馈。',
    feedbackReasons: {
      missing_tasks: '找不到我的任务',
      hard_to_navigate: '导航更难用了',
      missing_features: '缺少需要的功能',
      prefer_classic: '更喜欢经典界面',
      performance: '运行缓慢或出现问题',
      other: '其他原因'
    }
  },
  'zh-hant': {
    title: '全新介面',
    description: '使用全新的導覽、側邊欄和任務版面。關閉後恢復經典介面。',
    tasks: '任務',
    agents: '智慧體',
    settings: '智慧體設定',
    library: '資源庫',
    hideTasks: '隱藏任務',
    showTasks: '顯示任務',
    hidePanel: '隱藏面板',
    showPanel: '顯示面板',
    noTasks: '尚無任務',
    taskCount: n => `${n} 個任務`,
    taskCountAtLeast: n => `${n}+ 個任務`,
    showAllTasks: n => `顯示全部 (${n})`,
    showMoreTasks: '顯示更多',
    switchBackToClassic: '切回經典介面',
    showFewerTasks: '收合',
    feedbackTitle: '為什麼切換回來？（選填）',
    feedbackPlaceholder: '選擇原因',
    feedbackThanks: '感謝你的回饋。',
    feedbackReasons: {
      missing_tasks: '找不到我的任務',
      hard_to_navigate: '導覽更難用了',
      missing_features: '缺少需要的功能',
      prefer_classic: '比較喜歡經典介面',
      performance: '執行緩慢或出現問題',
      other: '其他原因'
    }
  },
  ru: {
    title: 'Обновлённый интерфейс',
    description: 'Новая навигация, боковая панель и оформление задач. Выключите, чтобы вернуть классический интерфейс.',
    tasks: 'ЗАДАЧИ',
    agents: 'Агенты',
    settings: 'Настройки агента',
    library: 'Библиотека',
    hideTasks: 'Скрыть задачи',
    showTasks: 'Показать задачи',
    hidePanel: 'Скрыть панель',
    showPanel: 'Показать панель',
    noTasks: 'Задач пока нет',
    taskCount: n => `${n} ${RU_NOUN(n, 'задача', 'задачи', 'задач')}`,
    taskCountAtLeast: n => `${n}+ задач`,
    showAllTasks: n => `Показать все (${n})`,
    showMoreTasks: 'Показать больше',
    switchBackToClassic: 'Вернуться к классическому виду',
    showFewerTasks: 'Показать меньше',
    feedbackTitle: 'Почему вернулись? (необязательно)',
    feedbackPlaceholder: 'Выберите причину',
    feedbackThanks: 'Спасибо за отзыв.',
    feedbackReasons: {
      missing_tasks: 'Не удалось найти задачи',
      hard_to_navigate: 'Навигация стала сложнее',
      missing_features: 'Не хватало нужной функции',
      prefer_classic: 'Предпочитаю классический интерфейс',
      performance: 'Медленно работает или есть ошибки',
      other: 'Другая причина'
    }
  },
  ar: {
    title: 'الواجهة الجديدة',
    description: 'استخدم التنقل والشريط الجانبي وتخطيط المهام الجديد. أوقف الخيار لاستعادة الواجهة الكلاسيكية.',
    tasks: 'المهام',
    agents: 'الوكلاء',
    settings: 'إعدادات الوكيل',
    library: 'المكتبة',
    hideTasks: 'إخفاء المهام',
    showTasks: 'إظهار المهام',
    hidePanel: 'إخفاء اللوحة',
    showPanel: 'إظهار اللوحة',
    noTasks: 'لا توجد مهام بعد',
    taskCount: n => (n === 1 ? 'مهمة واحدة' : `${n} مهام`),
    taskCountAtLeast: n => `أكثر من ${n} مهمة`,
    showAllTasks: n => `عرض الكل (${n})`,
    showMoreTasks: 'عرض المزيد',
    switchBackToClassic: 'العودة إلى الواجهة الكلاسيكية',
    showFewerTasks: 'عرض أقل',
    feedbackTitle: 'لماذا عدت للوضع السابق؟ (اختياري)',
    feedbackPlaceholder: 'اختر سببًا',
    feedbackThanks: 'شكرًا على ملاحظاتك.',
    feedbackReasons: {
      missing_tasks: 'لم أجد مهامي',
      hard_to_navigate: 'أصبح التنقل أصعب',
      missing_features: 'ميزة أحتاجها غير متوفرة',
      prefer_classic: 'أفضل الواجهة الكلاسيكية',
      performance: 'كان بطيئًا أو به أخطاء',
      other: 'سبب آخر'
    }
  }
}