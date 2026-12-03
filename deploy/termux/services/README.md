# Services runit PhoneNAS

La version actuelle intègre le collecteur au lifespan API. Installer uniquement
`phonenas-api`, avec un worker, après recette et accord sur le téléphone.

Les unités `phonenas-collector` et `phonenas-scheduler` sont des placeholders
historiques pour des processus autonomes non implémentés. **Ne pas les activer** :
cela provoquerait des erreurs répétées et non un déploiement fonctionnel.

Voir `docs/INSTALLATION_TERMUX.md` pour les prérequis, migrations, secret,
HTTPS et le retour arrière. Aucun service n’est activé par les tests PC/mock.

Actualisation Phase 2 : `app.scheduler` existe comme boucle intégrée au lifespan
API, **pas comme point d’entrée autonome**. Le script runit séparé reste à ne pas
activer. Les jobs sont off par défaut ; les profils ajustent seulement PhoneNAS.
