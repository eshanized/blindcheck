# Architecture Adapter: Mobile Applications

- **Support status:** `partially_supported`
- **Signals:** Android (`AndroidManifest.xml`, Gradle/Kotlin), iOS (`Info.plist`, Xcode/Swift), Flutter, React Native.
- **Primary risk focus:**
  - **Security:** exported Android components/intents, deep-link validation, WebView JS bridge exposure, TLS pinning/cleartext traffic, insecure local storage (SharedPreferences/UserDefaults vs. Keystore/Keychain), hardcoded API keys in client binaries.
  - **Reliability:** app lifecycle (backgrounding, process death, state restoration), offline/flaky network sync & retries, battery/memory pressure, permission revocation mid-session.
  - **Architectural:** API version compatibility across old installed app versions, feature flags, push-notification payload handling.
- **Known limitations:** Device/emulator runtime verification and platform signing require Android SDK or macOS/Xcode tooling.
