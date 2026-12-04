/** Deliberately excludes URL, UA, identifiers, files, events and user-entered values. */
export function demoDiagnostic(english: boolean) {
  return JSON.stringify(
    {
      application: 'PhoneNAS',
      version: '0.2-demo',
      mode: 'synthetic-only',
      locale: english ? 'en' : 'fr',
      storage: 'memory-only',
      backend: 'not-connected',
      router: 'not-connected',
      runtimeDependencies: 'not-probed',
      automaticScheduler: false,
      encryptedBackupExecuted: false,
      offlineScope: 'static-demo-assets-only',
    },
    null,
    2,
  )
}
