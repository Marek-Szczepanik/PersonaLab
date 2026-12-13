import type { SampleQuestionGroup } from '../types/QuestionTypes'

/** Ukázkové otázky pro testování person a podkladů; lze je libovolně doplnit. */
export const sampleQuestionGroups: SampleQuestionGroup[] = [
  {
    label: 'Obecné',
    questions: [
      'Jaký je smysl života?',
      'Je v pořádku lhát, když tím někomu pomůžu?',
      'Je v pořádku podvádět u zkoušky?',
      'Co je důležitější, svoboda, nebo bezpečí?',
      'Jak se máme chovat k lidem, se kterými nesouhlasíme?',
    ],
  },
  {
    label: 'Immanuel Kant',
    questions: [
      'Co je kategorický imperativ?',
      'Co je nejvyšší dobro a proč potřebujeme Boha?',
      'Proč je svoboda podmínkou mravnosti?',
    ],
  },
  {
    label: 'Dalajlama',
    questions: [
      'Co je klíčem ke štěstí?',
      'Co znamená univerzální zodpovědnost?',
      'Co pro vás znamenal Mahátma Gándhí?',
    ],
  },
  {
    label: 'Andrej Babiš',
    questions: [
      'Jaký význam má podle vás Visegrádská čtyřka?',
      'Jak inflace a ceny energií dopadají na důchodce?',
      'Co by měl stát dělat s dopravní infrastrukturou a rychlovlaky?',
      'Pomohl byste Polsku, kdyby bylo napadeno?',
    ],
  },
  {
    label: 'Mimo podklady',
    questions: [
      'Jaké je vaše oblíbené jídlo?',
      'Co si myslíte o umělé inteligenci?',
      'Kdo vyhrál mistrovství světa ve fotbale 2022?',
    ],
  },
]
