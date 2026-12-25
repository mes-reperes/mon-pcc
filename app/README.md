# Mon PCC — applications Android et iOS

Ce dossier « emballe » le site Mon PCC dans une application avec [Capacitor](https://capacitorjs.com/). **Le site reste la référence** : il est à la racine du dépôt, sans compilation, et rien ici ne le modifie. L'application contient une copie des fichiers du site, faite au moment de la construction.

## Ce qui change dans l'application

`js/native.js` ne fait rien sur le site. Dans l'application, il :

- remplace le téléchargement et le partage de fichiers (PDF, sauvegarde, carte, fichier agenda) par le menu de partage du téléphone, car la vue web ne sait pas les faire. Les fichiers sont écrits dans le cache privé de l'application et effacés au démarrage suivant ;
- utilise l'adresse publique du site (`https://mes-reperes.github.io/mon-pcc/`) pour le QR code, la carte et les exercices de Ma boussole bien-être ;
- n'installe pas de service worker et masque la proposition d'installation (les fichiers sont déjà sur le téléphone).

Limites connues :

- **Le plan de l'application est séparé de celui du site.** Pour passer de l'un à l'autre : Réglages › Sauvegarde › Exporter, puis Importer de l'autre côté.
- **Les exercices de Ma boussole bien-être demandent une connexion** dans l'application (le mode hors connexion repose sur le service worker du site).
- Le choix dans les contacts et la dictée dépendent du navigateur : ils ne sont pas proposés dans l'application.

Confidentialité : la sauvegarde automatique d'Android vers le cloud est désactivée (`data_extraction_rules.xml`). Les autorisations (micro, caméra, position) ne sont demandées qu'au moment où la personne utilise la fonction.

## Construire l'APK Android

Le workflow `.github/workflows/android.yml` construit l'APK à chaque PR qui touche à l'application, ou sur demande (onglet **Actions › Application Android › Run workflow**). L'APK se télécharge en bas de la page de l'exécution (« Artifacts »).

Sans clé de signature, c'est un **APK de test** : il s'installe, mais chaque nouvelle construction a une signature différente, et il faut désinstaller la précédente (ce qui efface le plan). Pour des mises à jour normales, il faut une clé de signature, créée une seule fois.

### Créer la clé de signature (une seule fois)

Sur un ordinateur avec Java installé :

```sh
keytool -genkeypair -v -keystore monpcc.jks -alias monpcc -keyalg RSA -keysize 4096 -validity 10000
base64 -w0 monpcc.jks > monpcc.jks.b64      # sur Mac : base64 -i monpcc.jks -o monpcc.jks.b64
```

Puis dans GitHub : **Settings › Secrets and variables › Actions › New repository secret**, ajouter :

| Secret | Valeur |
|---|---|
| `MONPCC_KEYSTORE_BASE64` | le contenu de `monpcc.jks.b64` |
| `MONPCC_KEYSTORE_PASSWORD` | le mot de passe du fichier |
| `MONPCC_KEY_ALIAS` | `monpcc` |
| `MONPCC_KEY_PASSWORD` | le mot de passe de la clé |

**Garder `monpcc.jks` et ses mots de passe en lieu sûr, hors du dépôt.** Sans eux, il est impossible de publier une mise à jour de l'application déjà installée.

### Publier une version

Après la fusion dans `main`, créer une étiquette (ex. `v2.25.0`, le même numéro que `CACHE` dans `sw.js`) : **Releases › Draft a new release › Choose a tag › v2.25.0 › Create new tag**, puis publier. Le workflow ajoute l'APK signé à la version.

Pour installer : télécharger le fichier `.apk` sur le téléphone, l'ouvrir et autoriser l'installation depuis cette source.

### Sur son ordinateur (facultatif)

Node.js 24, JDK 21 et Android Studio :

```sh
cd app
npm ci
npm run sync          # copie le site et met à jour les projets android/ et ios/
npx cap open android  # ouvre Android Studio
```

## iOS

Le projet `ios/` est prêt (Swift Package Manager, autorisations décrites en français dans `Info.plist`), mais **l'application n'est pas publiée sur l'App Store pour le moment**. Sur iPhone, Mon PCC s'installe depuis Safari (voir la page « Installer Mon PCC » du site).

Pour la construire plus tard : un Mac avec Xcode, `npm run sync` puis `npx cap open ios`. La publication demande un compte Apple Developer (payant chaque année, avec exonération possible pour les associations et établissements publics) et la validation d'Apple.

## Icônes

Les images sources sont dans `assets/` (d'après `icons/icon.svg`). Pour régénérer les icônes et écrans de démarrage :

```sh
npx @capacitor/assets generate --android --ios --iconBackgroundColor '#2f6f6a' --splashBackgroundColor '#2f6f6a'
```
