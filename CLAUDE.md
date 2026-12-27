# Mon PCC — règles du projet

Ce fichier regroupe les décisions prises avec le porteur du projet. Il s'adresse à toute personne (ou assistant IA) qui modifie le dépôt. **À relire avant tout changement, à mettre à jour quand une nouvelle décision est prise.**

Mon PCC est une application web installable (PWA), gratuite et sans serveur, qui aide à rédiger un Plan de Crise Conjoint (PCC) d'après https://plandecriseconjoint.ch/. Le README décrit les fonctionnalités. Ce fichier décrit **ce qu'il faut respecter**.

## 1. Esprit et rédaction des contenus

- **Ne pas induire les réponses.** La saisie libre « avec mes mots » vient toujours en premier. Les exemples ne s'affichent que si la personne touche le bouton « Exemples ».
- **Ce que la personne a ajouté s'affiche en premier**, avant le champ de saisie et les exemples. Cela vaut pour les listes des étapes comme pour la boîte à outils.
- **Écrire à la première personne (« je »)** dans les questions, les conseils et les exemples, y compris dans la version ado.
- **Pas d'exemples paternalistes ou moralisateurs.** On ne restreint pas, on ne juge pas, on n'ajoute pas de « pas trop longtemps » ou de « avec modération ». Un exemple décrit ce que la personne fait, pas ce qu'elle devrait faire. Exemples corrigés : « Je joue à un jeu que j'aime » ; « Je continue mon traitement ».
- **Écriture inclusive avec le point médian** : professionnel·le, seul·e, étudiant·es.
- **Ne pas supposer de situation familiale**, surtout dans la version ado. La personne peut vivre en famille d'accueil ou en foyer, être suivie par l'ASE, ou avoir des parents absents. Les rôles proposés incluent famille d'accueil, éducateur·rice et le service de protection de l'enfance du pays (référent·e ASE en France, SAJ/SPJ en Belgique, DPJ au Québec… via `@aseRole`).
- **Questions officielles reprises telles quelles** : support PCC adulte V6 (2026) et support PCC Ado V1 « phase test » (Ferrari, Zambrano-Ovalle, Martino, 2026). L'ordre et le découpage des étapes suivent ces supports. Les conseils et les exemples sont propres à Mon PCC.
- **Citations** : n'attribuer une citation que si l'auteur est vérifié. Par exemple, la prière de la sérénité est de Reinhold Niebuhr, pas de Marc Aurèle. Pas de proverbes. Les traductions sont reformulées et les citations restent courtes.
- **Vérifier l'orthographe et les accents** dans les textes affichés (exemple d'erreur passée : « préférez », pas « préfèrez »).
- Ton général : simple, chaleureux, non médical, phrases courtes, accessible en période difficile.

## 2. Deux versions : adulte et ado

- Les deux versions sont dans `js/data.js` (adulte, 14 étapes) et `js/data-ado.js` (ado, 10 étapes). `setVersion()` met à jour les exports utilisés par toute l'application.
- **On peut changer de version à tout moment** dans Réglages › Version. Les réponses communes sont conservées. Les rubriques propres à l'autre version sont masquées, jamais effacées.
- Toute nouvelle fonctionnalité doit marcher dans les deux versions. Exemples : pour l'ado, les ressources sont ajoutées à `strategies.pros` ; pour l'adulte, à `aide.garde`. Sur la page Mon Espace Santé, une note s'adresse aux mineur·es. Elle s'affiche si la date de naissance indique moins de 18 ans, ou en version ado quand cette date n'est pas renseignée. Elle ne s'affiche jamais pour une personne majeure, et on peut la masquer (✕).

## 2 bis. Langues et pays

- **Deux langues, français et anglais.** Tout texte affiché s'écrit `tr('français', 'English')` (`js/i18n.js`) ; les valeurs bilingues des données s'écrivent `{ fr, en }` et se lisent avec `L()`. Aucun texte d'interface en dur dans une seule langue.
- Langue : celle du téléphone par défaut, changeable dans le menu et les Réglages, sans recharger. Les réponses de la personne ne sont **jamais traduites**.
- Version adulte anglaise : questions **reprises mot pour mot** du formulaire officiel anglais (V5). Version ado anglaise : **traduction non officielle**, à signaler partout où la source est citée.
- **Pays** (réglage séparé de la langue, déduit du fuseau horaire) : il décide des numéros d'urgence, des ressources, des exemples « services de garde » (`countrySuggestions`), des exemples propres à un pays et de la page dossier de santé. Dans les données françaises, **aucun service propre à un pays en dur** : on écrit `@clé` (ex. `@cmpRole`) et la valeur de chaque pays est dans `LOCAL` de `js/resources.js` ; `null` = exemple non proposé dans ce pays. Les numéros viennent des ressources vérifiées. Mon Espace Santé et la note pour les mineur·es ne concernent que la France.
- Exemples en anglais : neutres, valables dans tous les pays anglophones (pas de service propre à un pays) ; orthographe britannique, sauf dans les questions officielles.
- Toute nouvelle fonctionnalité est testée en français **et** en anglais. Avant de toucher au code, vérifier qu'en français l'affichage reste identique.
- Ma boussole bien-être en anglais : pages sous `/en/` ; hors connexion en anglais via le cache `mbb-pages-en` et `audios/offline-en.json`.

## 3. Confidentialité et sécurité (RGPD)

- **Aucune donnée ne quitte l'appareil sans action explicite de la personne.** Pas de compte, de serveur, de cookie, de mesure d'audience, de police ou de ressource externe.
- Stockage : le plan est dans `localStorage` (`monpcc.v1`) et les fichiers de la boîte à outils dans IndexedDB (`monpcc-media`). Les deux sont chiffrés avec le code personnel s'il existe (PBKDF2 + AES-GCM).
- **Politique de sécurité du contenu (CSP) stricte** dans `index.html`. Ne l'élargir qu'au strict nécessaire, et ajouter chaque domaine aux listes `FRAME_HOSTS` / `OEMBED_HOSTS` de `js/embed.js`.
- **Contenus externes (vidéos, musique)** : rien n'est chargé avant que la personne touche « Lire ici », après un avertissement. On utilise les versions sans cookies quand elles existent. YouTube passe par youtube-nocookie avec `referrerpolicy="strict-origin"`, faute de quoi on obtient l'erreur 153.
- **Envoi du plan** : PDF sans code par défaut, avec des conseils sur les canaux sûrs. Le code est proposé en option, avec un rappel des risques (illisible en crise sans le code, impossible à intégrer au dossier). Pour l'enregistrement, le code est recommandé. Le chiffrement PDF est en AES-256 R6, écrit à la main dans `js/pdf.js`, sans dépendance.
- **Signatures** : elles ne figurent sur l'export que si elles sont postérieures à la dernière modification du contenu (`contentUpdated`). Signer appelle `scheduleSave(false)`, ce qui n'invalide pas les signatures. Modifier la carte de crise ne les invalide pas non plus.
- L'export affiche toujours la date de dernière mise à jour.
- **Seule l'adresse de l'application est partagée** (QR, carte), jamais le plan.
- **Sauvegardes importées = fichiers non fiables** : `sanitizeImportedPlan()` (`app.js`) ne garde que les liens http(s) et n'accepte que les médias photo, vidéo ou son. Tout nouveau champ contenant une adresse doit y passer.
- **Dépôt GitHub** : tests avec droits en lecture seule, actions épinglées par empreinte (mises à jour par Dependabot), failles signalées en privé (`SECURITY.md`).
- **Avis des utilisateur·rices** : seul moyen de connaître l'usage (pas de mesure d'audience). Lien « Donner mon avis (anonyme) » en bas de page et dans À propos vers le formulaire Framaforms du porteur du projet (`AVIS_URL` dans `app.js`), ouvert seulement après un avertissement (anonyme, rien du plan n'est envoyé, ne rien écrire sur sa santé, renvoi vers Ressources). Ne pas l'afficher dans le menu ni en fin de plan.
- **Tout message masquable doit pouvoir être réaffiché.** Il faut l'ajouter à `hiddenWarnings()` et `resetWarnings()` dans `app.js`, qui alimentent Réglages › Messages et avertissements.

## 4. Choix techniques

- HTML, CSS et JavaScript natifs (modules ES), **sans compilation ni framework**. Routage par l'adresse (`#/etape/N`, `#/plan`, `#/boite-outils`…).
- **À chaque mise à jour, incrémenter `CACHE` dans `sw.js`**, et ajouter tout nouveau fichier à `FILES`.
- **Stockage partagé** : tous les sites d'une même adresse partagent caches et `localStorage`. Sur `mes-reperes.github.io`, Mon PCC et Ma boussole sont donc ensemble : ne pas y publier d'autre site sans raison, puisqu'il pourrait lire le plan. `sw.js` ne supprime que les caches `mon-pcc-*`, jamais ceux de Ma boussole. Ne jamais appeler `localStorage.clear()`.
- **Changement d'adresse** (`js/move.js`), fait le 25 décembre 2026 : de `rodtrip2.github.io` vers `mes-reperes.github.io` (organisation `mes-reperes`), pour isoler le plan des autres sites.
  - **Deux dépôts.** Le développement se fait dans `mes-reperes/mon-pcc`. L'ancien, `rodtrip2/mon-pcc`, reste en ligne avec `MOVED = true` : les QR codes diffusés y mènent. Ici, `MOVED` reste à `false`.
  - **Ancienne adresse, sans plan** : redirection automatique. **Avec un plan : jamais de redirection**, mais une proposition de transfert (direct entre deux pages, ou par fichier) ; « Ça ne va pas » reste accessible. Un plan chiffré est copié tel quel. L'ancienne copie n'est effacée que par la personne.
  - **Ne pas retirer `rodtrip2.github.io` de `js/move.js` ni des tests** : la nouvelle adresse n'accepte un plan que s'il vient de cette adresse. Les messages échangés (`pcc-pret`, `pcc-plan`, `pcc-recu`, `pcc-refus`) et `KEYS` doivent rester compatibles avec l'ancien dépôt : si l'un change ici, reporter le changement là-bas.
  - **Identifiant des applications** : `io.github.rodtrip2.monpcc` (Android et iOS) n'est pas une adresse. Le changer ferait une autre application, sans mise à jour possible de celle déjà installée ni de son plan.
- Mode compact / mode modification : l'ensemble `editing` dans `app.js` contient les listes en cours de modification. On y entre par l'icône ✏️ et on en sort par le bouton flottant « ✓ Terminé ».
- Dans la boîte à outils, chaque type d'ajout a son bouton dans la grille « Ajouter ». Les ajouts qui demandent une saisie (lien, citation) ouvrent une fenêtre.
- Les albums mêlent photos et vidéos : chaque élément de `photos` vaut `{ file }` ou `{ file, video: true }`. Toute fonction qui touche aux albums doit gérer les deux.
- **Thème** : « Comme mon appareil » par défaut, « Clair » ou « Sombre » dans les Réglages (demande du porteur du projet), gardé dans `monpcc.theme`. `js/early.js` pose `data-theme` sur `<html>` : écrire `[data-theme="dark"]`, jamais `prefers-color-scheme`. L'impression reste claire. Les exercices de Ma boussole prennent le même thème, donné par le nom du cadre (`theme-dark` ou `theme-light`) : ne pas le renommer sans modifier Ma boussole. Le fond d'écran de l'écran verrouillé a son propre choix.
- **Contrastes** : au moins 4,5:1 pour les textes, en clair et en sombre (vérifié par les tests). Sur un fond `--brand`, `--chip-on` ou `--danger`, le texte prend `--on-brand`, jamais `#fff` : ces couleurs deviennent claires en mode sombre.
- La règle globale `[hidden]{display:none!important}` est nécessaire parce que `.btn` impose un `display`.
- Fenêtres (`modal()`) : formulaire `method="dialog"`. Ne pas mettre `required` sur les champs, sinon « Annuler » est bloqué. On valide plutôt au clic sur OK.
- **Limites connues des navigateurs :**
  - Brave expose l'API Contact Picker mais elle ne fonctionne pas (brave-browser#18908). Le bouton y est masqué et un message propose Chrome.
  - Brave peut refuser le micro ou la caméra. On vérifie l'autorisation, on affiche un seul message d'aide, et on propose la capture native (`<input capture>`) en secours.
  - L'application Mon Espace Santé ne peut pas être ouverte depuis le web (lien intent:// testé, sans effet). On renvoie vers le site, avec des instructions.
- **Application Android et iOS** (dossier `app/`, Capacitor) : elle **emballe le site sans le modifier** ; le site reste sans compilation et reste la référence. `app/scripts/copy-www.mjs` copie le site dans `app/www` (sans `sw.js`) et ajoute Ma boussole aux cadres autorisés, **dans la copie seulement**. Tout ce qui diffère dans l'application passe par `js/native.js` (`isNative`, sans effet sur le site) : partage et « téléchargement » par le menu de partage natif (fichiers écrits dans le cache privé, effacés au démarrage), adresse publique du site (`siteBase()`) pour le QR code et Ma boussole, pas de service worker ni de bandeau d'installation, exercices en ligne seulement. Sauvegarde automatique Android vers le cloud désactivée ; autorisations demandées seulement à l'usage. Le plan de l'application est séparé de celui du site (sauvegarde à exporter/importer).
- **Publication** : APK Android construit par `.github/workflows/android.yml`, publié dans Releases sur une étiquette `vX.Y.Z` (même numéro que `CACHE`), signé avec la clé des secrets `MONPCC_KEYSTORE_*` (jamais dans le dépôt). **Pas de publication sur l'App Store pour le moment** (choix du porteur du projet) : le projet iOS est tenu prêt, l'iPhone passe par l'installation depuis Safari et le guide `#/installer`.
- **Guide d'installation** (`#/installer`) : la partie du téléphone utilisé s'affiche en premier, l'autre est repliée. Sur iPhone, prévenir qu'il faut exporter une sauvegarde avant d'installer si le plan a été commencé dans Safari.
- **Exercices de Ma boussole bien-être** (dépôt `mes-reperes/ma-boussole-bien-etre`, licence GPL-3) : ils sont **affichés dans un cadre, jamais copiés**, pour rester compatibles avec la licence. Ma boussole masque sa navigation (`.mbb-chrome`) quand elle est intégrée (`html[data-integre]`). Le mode hors connexion passe par le service worker de Ma boussole et le cache `mbb-audios`. Le `sw.js` de Mon PCC ne garde rien de Ma boussole (sinon sons en double et liste périmée). Les nouveaux sons sont signalés (`offlineNews()`) à qui avait préparé ce mode, **jamais téléchargés sans son accord** (forfait mobile) ; le message est masquable et réaffichable.

## 5. Licence et crédits

- Le projet est sous **CC BY-NC-SA 4.0**, comme le PCC dont il reprend les questions. Il faut citer la source PCC (Haute École de la Santé La Source) et indiquer les modifications. Projet indépendant, non validé par les auteur·es du PCC.
- **Pied de page** : la licence s'affiche avec le badge officiel CC BY-NC-SA (`icons/cc-by-nc-sa.svg`, fichier local), centré sur sa propre ligne, et non en texte.
- **Crédits** : « Roddy Ricart » apparaît dans la page À propos, le README et le LICENSE, **pas en pied de page**. **Pas de mention « Copyright » à son nom**, puisque le projet est sous Creative Commons.
- Composants tiers : seulement des licences compatibles, déclarées dans le README et le LICENSE (aujourd'hui, `js/vendor/qrcode.js`, licence MIT).

## 6. Ressources d'aide

- Les données sont dans `js/resources.js`, par pays, avec leur date de vérification (`checked`). Ne garder que des services vérifiés sur une source officielle (exemple : PAPYRUS, au Royaume-Uni, a fermé en septembre 2026). **Revérifier numéros et horaires sur les sites officiels** avant toute modification, et mettre la date à jour.
- La présentation actuelle des ressources est validée : ne pas la changer sans demande.

## 6 bis. Fonctions sensibles

- **Écran « Ça ne va pas » sans code** : uniquement si la personne l'active, plan protégé ; la copie lisible sans code (`monpcc.crisisSnap`) ne contient que stratégies, personnes à appeler, citations, liens et exercices. Ne jamais y ajouter d'autres données sans le dire dans l'avertissement.
- **Plan verrouillé** : les pages d'information, qui n'affichent rien du plan, restent ouvertes sans code (`PUBLIC_PAGES` dans `app.js` : ressources d'aide, professionnel·les, partager, à propos, installation, confidentialité). Les numéros d'aide ne doivent jamais dépendre du code. N'y ajouter une page qu'après avoir vérifié qu'elle ne montre rien du plan.
- **Notes « à aborder avec mon soignant »** : privées, jamais dans le plan imprimé ou envoyé, sans effet sur les signatures (`scheduleSave(false)`).
- **Voix** : lecture à voix haute seulement avec une voix locale (`localService`). Dictée désactivée par défaut ; mode « sur ce téléphone » refusé si le navigateur ne peut pas garantir le traitement local ; mode en ligne seulement après l'avertissement. Ne pas appeler `SpeechRecognition.available()` automatiquement (plantage de certains navigateurs) : seulement à la demande.
- **Mode entretien** : texte agrandi seulement pendant l'entretien (jamais enregistré), bandeau en haut avec « Terminer », arrêté au verrouillage ou à la fermeture.
- **Rappel de relecture** : rien n'est envoyé par Mon PCC. Google Agenda et Outlook reçoivent seulement le titre et la date, après une mention claire ; le titre est modifiable pour rester discret. Le rappel (`plan.data.rappel`) et les notes ne font pas partie du contenu signé (`contentData`). Un lien `intent:` vers l'agenda Android a été testé sur téléphone, sans effet (Chrome n'ouvre que les applications prévues pour le web) : ne pas le remettre. Le fichier .ics est toujours proposé en premier (choix du porteur du projet), puis Google Agenda et Outlook.
- **Rappels de sauvegarde et de nouvelle diffusion** (`remindersHTML()`, dates dans `plan.data.suivi`, hors contenu signé) : le premier après une signature, à partir de 3 étapes remplies ou 7 jours après la dernière sauvegarde si le plan a changé ; le second quand le contenu (`planPrint()`, sans boîte à outils ni destinataires) diffère de la version donnée ou signée. Envoyer le PDF ne clôt pas ce rappel : la personne touche « C’est fait », car il peut y avoir plusieurs destinataires. Mon PCC n’envoie rien lui-même.
- **Écran verrouillé** : un site ne peut ni s'afficher sur l'écran verrouillé, ni lire ou changer le fond d'écran. Mon PCC crée seulement une image (`js/lockscreen.js`) et un texte pour la fiche d'urgence du téléphone ; la personne choisit ce qui y figure, après un avertissement (visible sans code). Le retour au fond précédent se fait par le téléphone (instructions). Les réglages (`plan.data.ecranVerrouille`) ne font pas partie du contenu signé ; un message invite à refaire l'image quand le plan change.
- **Prévenir un proche** (`#/prevenir`, `plan.data.alerte`, hors contenu signé mais inclus dans `crisisSubset`) : Mon PCC n'envoie **jamais** rien lui-même ; il ouvre la messagerie (SMS, WhatsApp, menu de partage) avec le message écrit, et la personne touche « Envoyer ». Pas de bouton message pour les numéros courts (15, 112…). L'ouverture se fait directement au toucher, sans `await` avant, sinon le téléphone la bloque. **Position** : désactivée par défaut, demandée seulement sur l'écran de crise si l'option est activée, retirable à chaque fois, jamais enregistrée. Le message est cité dans l'avertissement « ouvrir sans le code ». Le raccourci « Ça ne va pas » du manifeste a sa propre icône (`icons/shortcut-crise-192.png`).
- **FALC** : la question officielle reste visible et c'est elle qui figure dans les documents.
- **Options d'accessibilité** (FALC, taille du texte, lecture à voix haute, dictée) : **désactivées par défaut**, regroupées dans Réglages › Accessibilité. Rien ne s'affiche tant que la personne ne les active pas.

## 7. Méthode de travail

- Vérifier la syntaxe des modules avec `node --input-type=module --check < js/fichier.js` (un simple `node --check` ne détecte pas toutes les erreurs).
- Tester chaque changement dans un navigateur à la taille d'un téléphone (Playwright, 390 × 844), en version adulte **et** ado, sans erreur dans la console. Lancer `tests/run_tests.py` (aussi exécuté par GitHub à chaque envoi) et y ajouter un test pour chaque nouvelle fonctionnalité.
- Messages de commit en français. **Ne jamais pousser sur `main`** : elle est protégée. Travailler sur une branche, puis ouvrir une demande de fusion (PR) vers `main`.
- Une PR ne peut être fusionnée que si les tests « e2e » réussissent. Le porteur du projet relit et fusionne lui-même, **uniquement en « Squash and merge »** : GitHub signe alors le changement (signature obligatoire sur `main`). Pas d'approbation exigée, puisqu'on ne peut pas approuver sa propre PR.
- Ne jamais demander ni utiliser la clé privée du porteur du projet : la signature vient de GitHub au moment de la fusion.
- GitHub Pages publie depuis la racine de `main`, donc le site n'est mis à jour qu'après la fusion.
- Mettre à jour le README quand une fonctionnalité change, et **ce fichier quand une décision est prise**.
