# McDo Radar — veille quotidienne créative, RH et McDonald's

**Site public :** https://camillegasch-web.github.io/mcdo-radar/

## Nouveautés : sélection éditoriale et Top 10 hebdomadaire

- **✦ Les 10 pépites** : page d'accueil avec une sélection automatique renouvelée chaque jour sur les **7 derniers jours**, dans la limite de 10 sujets pertinents. Limites de diversité par rubrique et média ; si l'actualité ne contient pas 10 sujets pertinents, le nombre affiché peut être inférieur.
- **Filtres précis** dans la veille : rubrique, sélection éditoriale (toutes, newsletter, campagnes, chiffres/études RH, impact McDo), marque, média, période, format article/podcast et ordre de tri.
- **Classement à la source** : les actualités locales et RH McDo doivent nommer l'enseigne ; la concurrence doit nommer une enseigne suivie ; les annonces individuelles sont exclues des inspirations RH ; une actualité générale de social media n'est pas une campagne créative.
- **Anti-doublons** : regroupement des titres de presse répétés entre agrégateurs et flux directs quand c'est possible.
- **Contrôle automatique** : `python scripts/test_editorial.py` teste la pertinence avant chaque nouvelle collecte.
- La collecte publie `docs/data/weekly.json` et `docs/data/weekly.js`, ainsi que `docs/data/news.json` et `docs/data/news.js`.
- Les scores et angles éditoriaux sont indicatifs. L'outil travaille sur les titres et métadonnées, **pas sur la lecture du texte intégral**.

## Radar Présidentielle 2027

**Site :** https://camillegasch-web.github.io/mcdo-radar/presidentielles/

Un outil non partisan pour comprendre la présidentielle 2027 (1er tour le 18 avril, 2nd tour le 2 mai 2027, d'après la presse) et se faire son propre avis.

- **Commencer ici** : état de la course (daté, sourcé), méthode en 6 étapes pour se faire un avis, prochaines échéances.
- **Bords politiques** : 9 familles de l'extrême gauche aux souverainistes. Pour chacune : idées clés, arguments des partisans et des critiques, candidats, mesures **sourcées** par thème, actualités et vidéos du bord.
- **Qui propose quoi ?** : comparatif par thème (retraites, salaires, finances, immigration, sécurité, école, écologie, institutions, santé/logement) avec l'enjeu, ce qui fait débat et des questions à se poser.
- **Actualités** : « À la une » équilibrée (2 sujets max. par média et par bord) et fil filtrable par bord, rubrique, personnalité, média, période.
- **Podcasts & vidéos** : sélection d'émissions + derniers épisodes/vidéos collectés automatiquement (Apple Podcasts, flux YouTube publics).
- **Baromètre médiatique** : titres citant chaque personnalité sur 7/30 jours (**pas un sondage**).
- **Comprendre** : calendrier, lexique (49.3, CSG, capitalisation…), guide des médias par sensibilité et organismes de chiffrage/fact-checking.
- **Mon carnet** : notes par thème et articles gardés, stockés uniquement dans le navigateur, copiables.

**Fichiers :**
- `docs/presidentielles/data/guide.js` : fiches et mesures **rédigées à la main** à partir de la presse nationale (France 24, franceinfo, LCP, Public Sénat, Ouest-France…) et des sites officiels, chaque mesure avec sa source. À mettre à jour quand les programmes évoluent (date en tête de fichier).
- `docs/presidentielles/data/mesures.js` : les grandes mesures expliquées une par une (comment elles seraient mises en place, effets au quotidien, arguments pour et contre), rédigées à la main avec leurs sources.
- `scripts/update_presidentielles.py` : collecte quotidienne (actualités, podcasts, vidéos), classement par rubrique et par bord politique d'après le titre. Personnalités suivies : `PEOPLE`.
- `scripts/test_presidentielles.py` : tests hors-ligne, lancés avant chaque collecte.
- Un échec de cette collecte ne bloque pas McDo Radar.

## Contenu

- **France** — actualités de McDonald's France et de sa communication.
- **Local** — restaurants, franchises, recrutements et presse régionale.
- **RH McDo** — emplois, managers, formation, alternance et conditions de travail.
- **Concurrence** — Burger King, KFC, Quick et Five Guys.
- **Inspiration RH** — campagnes de recrutement, image employeur, tendances RH, études, expérience candidat, marque employeur dans tous les secteurs.
- **Campagnes créatives** — publicité, activations de marques, affichage, films, campagnes social media, tendances et idées de communication de tous secteurs.
- **Signaux sensibles** — retombées potentiellement sensibles, à vérifier humainement.
- **Sources suivies** — catalogue des médias spécialisés interrogés.
- **Ma sélection newsletter** — articles choisis et copiables avec leur date, leur média et le lien source.

## Médias ciblés

**Créa / publicité :** Creapills, L'ADN, Dans Ta Pub (fondé par Gabriel Teisson), Stratégies, CB News, J'ai un pote dans la com, La Réclame, INfluencia, Marketing Magazine, Les Gens d'Internet, Blog du Modérateur, Siècle Digital, The Drum, Adweek, Campaign.

**RH / emploi :** HelloWorkplace / HelloWork, Culture RH, Parlons RH, myRHline, Focus RH, RH Matin, Welcome to the Jungle, ANDRH, Apec, Liaisons Sociales, Courrier Cadres.

**LinkedIn :** recherches ciblées sur les publications **publiques éventuellement indexées**, notamment Gabriel Teisson et Dans Ta Pub. Un fil LinkedIn personnel, privé ou non indexé ne peut pas être suivi de façon exhaustive avec ce dispositif.

Ces médias sont ciblés par recherche Google Actualités avec filtre de domaine, ou par RSS direct quand celui-ci est disponible. **Cibler une source ne signifie pas que toutes ses publications sont récupérées** ; certains sites ne publient pas de flux ou bloquent la collecte automatisée.

## Collecte et publication

- GitHub Actions lance `scripts/update_news.py` chaque jour à **07:15 UTC**, soit environ **08:15 (hiver)** et **09:15 (été)** en France. Les horaires GitHub Actions ne sont pas garantis.
- Les résultats publics sont sauvegardés dans `docs/data/news.json` et `docs/data/news.js` sur une fenêtre maximale de **180 jours** (2300 articles maximum).
- Les données sont organisées par rubrique ; une campagne créative de recrutement peut se retrouver dans les rubriques **Campagnes créatives** et **Inspiration RH**.
- La page de collecte indique le nombre de requêtes disponibles et la dernière mise à jour.
- Le site est publié via GitHub Pages à chaque collecte réussie.
- Pour vérifier les exécutions : https://github.com/camillegasch-web/mcdo-radar/actions
- Pour configurer le site : https://github.com/camillegasch-web/mcdo-radar/settings/pages (source GitHub Actions).
- Les favoris sont conservés uniquement dans le navigateur où ils ont été choisis.

**Limites :** cette veille est large mais non exhaustive : elle n'inclut pas tous les abonnements presse, toutes les publications des plateformes sociales, les articles protégés par paywall ou les messages privés. Les titres et dates sont fournis par les flux ; lire et vérifier les articles avant de les utiliser dans une newsletter ou une recommandation. Le classement est automatisé, pas éditorialisé par un journaliste.


## Version « Sélection éditoriale & Podcasts » (octobre 2026)

Le radar permet d'utiliser cinq **filtres éditoriaux** indépendants des rubriques : « Toutes les actualités », « À mettre dans ma newsletter », « Campagnes inspirantes », « Chiffres & études RH » et « Impact potentiel pour McDo ».

La pertinence automatique est **indicative** : les scores /100 et les angles proposés sont des heuristiques calculées uniquement sur le titre, la rubrique, la date et le média. Le radar **ne lit pas le contenu intégral** et les scores ne mesurent ni véracité ni qualité journalistique. Les suggestions ne doivent être utilisées dans une newsletter qu'après vérification des sources.

Le classement des médias est en trois niveaux (priorité 1 = cœur des sujets McDo/RH/créa ; 2 = inspirations adjacentes ; 3 = veille complémentaire), et non un classement de fiabilité. Pour chaque article, le radar affiche sa priorité de source et une justification.

### Sources supplémentaires

- Restauration & franchise : France Snacking, L’Express Franchise, L’Hôtellerie Restauration, Le Journal des Entreprises, actu.fr, ici, LSA.
- Publicité et campagnes : Little Black Book, Marketing Dive, Creative Boom, Digiday, Social Media Today, Ads of the World, Cannes Lions.
- RH et travail : Maddyness, LinkedIn Talent Solutions, Dares, France Travail, Great Place To Work et ChooseMyCompany.
- Local : la collecte nationale complète toujours ces recherches avec la presse locale accessible dans Google Actualités.

### Podcasts & interviews

Le nouvel onglet « Podcasts & interviews » collecte des épisodes **publiés et datés** depuis les flux RSS publics des émissions retrouvées dans le répertoire Apple Podcasts : Passion DRH, Bougeons les lignes (si accessible), Le Super Daily, Le Talk Franchise, En toute franchise, Génération Do It Yourself et Marketing Mania. Les podcasts que le répertoire ne retrouve pas ou dont le RSS ne répond pas ne sont pas inventés ; ils apparaissent dans les erreurs de collecte. Des articles podcast de Parlons RH peuvent également être affichés quand le titre et le lien montrent qu'il s'agit d'un épisode.

**Limites :** l'accès à Spotify privé, à l'ensemble des épisodes historiques ou à des émissions non indexées n'est pas assuré. Le système renvoie vers les pages des épisodes plutôt que de télécharger leur audio.
