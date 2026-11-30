import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'

const resources = {
  fr: { translation: { dashboard: { placeholder: 'Tableau de bord — livré en Phase 1 (J2).' } } },
  en: { translation: { dashboard: { placeholder: 'Dashboard — delivered in Phase 1 (J2).' } } },
}

void i18n.use(initReactI18next).init({
  resources,
  lng: 'fr',
  fallbackLng: 'en',
  interpolation: { escapeValue: false },
})

export default i18n
