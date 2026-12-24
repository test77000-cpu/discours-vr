# Face au public – scène VR

Simulateur de prise de parole en public pour casque VR de smartphone (type Cardboard) : on se tient sur la scène d'un amphithéâtre face à près de 250 personnes animées pour s'entraîner à prononcer un discours. Écran partagé en stéréo, suivi des mouvements de tête, chronomètre et notes sur le pupitre, ambiance sonore, transcription de la parole et bilan de prestation.

Ouvrez la page sur votre téléphone via GitHub Pages (https://test77000-cpu.github.io/discours-vr/), touchez « Mode casque VR », puis placez le téléphone dans le casque. Le https est nécessaire pour le gyroscope, le micro et la caméra.

## Bras et mains

Les bras (épaule, coude, avant-bras, main et doigts) sont modélisés dans Blender par `blender/bras.py`, qui produit `blender/bras.glb` : une peau d'un seul tenant posée sur un squelette de 24 os par bras, avec des poids calculés automatiquement. Ce fichier est intégré à `index.html` (balise `armData`). Dans la scène, chaque os suit les points de la main repérés par la caméra (MediaPipe) ; le coude est placé par cinématique inverse depuis une épaule fixée sous la tête.

Pour régénérer le modèle après une modification du script (Blender 4.2 ou plus récent, ou le module Python `bpy`) :

    blender -b -P blender/bras.py -- blender/bras.glb

puis remplacer le contenu de la balise `<script id="armData">` par le fichier encodé en base64.

## Personnages du public

Les 12 types de spectateurs sont générés par `blender/personnages.py` (avec `blender/sdf.py`), qui produit `blender/personnages.glb`. Chaque partie du corps est sculptée comme une union lisse de volumes simples (ellipsoïdes et cônes arrondis) : visage avec arcades, paupières, nez, lèvres et oreilles ; yeux avec iris et pupille ; coiffures, barbes et lunettes ; vêtements avec cols, revers, cravate, poignets, ceinture et semelles. Le maillage est extrait par marching cubes, allégé, puis l'occlusion ambiante est cuite dans les couleurs de sommets. L'alpha des couleurs marque les vêtements dont la teinte varie d'un spectateur à l'autre. Chaque type a deux têtes : une détaillée (`Pxx_headHQ`, environ 6 000 triangles) pour les trois premiers rangs et une plus légère (`Pxx_head`) pour le reste de la salle.

    blender -b -P blender/personnages.py -- blender/personnages.glb

puis remplacer le contenu de la balise `<script id="glbData">` par le fichier encodé en base64. Comptez une dizaine de minutes.

## Humains réalistes (version 8.0)

Au menu, « Personnages du public » propose dès le départ les **humains réalistes** (par défaut) ou les **personnages actuels** (stylisés, ci-dessus). Les humains réalistes sont dans `humains.glb`, chargé à la demande (3,7 Mo) ; s'il ne peut pas être chargé, la page garde les personnages actuels.

Ils sont produits par `blender/humains.py` à partir du corps humain de MakeHuman, via l'extension MPFB2 (maillage de base, cibles de morphologie, squelette et poids : licence CC0) :

- morphologie par les cibles « macro » (sexe, âge, musculature, corpulence, taille, origine) ;
- vêtements dessinés sur le corps : zones couvertes gonflées le long de la normale (manches, cols en V, veste, ceinture, chaussures), tissu lissé sur le buste ;
- pose assise par les poids du squelette, puis découpe en pièces rigides (corps, tête et cou, bras, avant-bras et main, cuisse, jambe et pied) autour des articulations. À la hanche, le bassin garde sa forme debout et la cuisse tourne d'un bloc : debout, la jonction est parfaite ; assis, l'ouverture est derrière, contre le siège. Rotules aux genoux, épaules et coudes, et bouchon de cou dans la tête pour que le col ne s'ouvre pas quand elle tourne ;
- drapé : le haut tombe de la poitrine au lieu de l'épouser ; encolure posée sur une ligne nette ; les bords ouverts des pièces sont gardés à l'allègement pour qu'elles restent jointives ;
- cheveux (calotte et volumes : chignon, queue, afro, carré, cheveux longs), yeux, sourcils, lèvres et barbes ; occlusion ambiante cuite dans les couleurs.

Ils gardent les noms de pièces des personnages actuels, donc tout fonctionne de la même façon : se lever, lever la main, treillis, fusils et casques. Environ 6 600 triangles par personne (tête fine de 6 500 triangles pour les trois premiers rangs).

    python blender/humains.py chemin/vers/mpfb2/src/mpfb/data humains.glb

(module `bpy` de Blender, `numpy`, `scipy`, `scikit-image` ; une vingtaine de secondes.)

## Salles en photo 360°

Au départ, le menu « Salle » propose l'amphithéâtre 3D ou une vraie salle en photo 360° : un théâtre (`photos/theatre.jpg`) ou une salle de conférence (`photos/conference.jpg`). Ces photos viennent de [Poly Haven](https://polyhaven.com) (« Theater 01 » et « School Hall », domaine public CC0) et sont réduites à 4096 × 2048. La photo est plaquée sur une grande sphère centrée sur les yeux ; seuls le pupitre et le public animé restent en 3D. Les spectateurs sont assis sur les vrais sièges de la photo : leur position a été repérée sur l'image (distance et écartement des rangs, hauteur des dossiers, pente du sol), et des dossiers 3D invisibles cachent leurs jambes derrière les vrais dossiers. En mode photo, on reste à l'endroit où la photo a été prise. « Ma photo 360° » permet de charger sa propre photo équirectangulaire (deux fois plus large que haute, prise depuis l'estrade) ; elle reste sur le téléphone.

Deux plages complètent la liste : « Plage ensoleillée » (`photos/plage_mondello.jpg`, plage de Mondello en Sicile) et « Plage au lever du soleil » (`photos/plage_soleil_levant.jpg`, Umhlanga en Afrique du Sud), toutes deux de Poly Haven (CC0). Sur la plage, le public se tient debout en demi-cercle sur le sable (sur 180°, il faut tourner la tête à gauche et à droite), chacun avec une ombre douce, et l'orateur fait face à la mer. Il n'y a pas de pupitre : le chronomètre et les notes sont écrits sur deux feuilles, en bas à gauche et en bas à droite du champ de vision, qui suivent les mouvements de la tête.

Trois scènes en plein air s'y ajoutent, avec le même public debout sur 180° et les feuilles de notes à la place du pupitre : « En ville » (`photos/ville.jpg`, place devant la cathédrale de Palerme), « Dans un lotissement » (`photos/lotissement.jpg`, rue de maisons en brique au crépuscule) et « En forêt » (`photos/foret.jpg`, forêt d'automne au soleil) — dans la forêt, les personnages portent un casque militaire vert olive et un treillis bariolé (motif de camouflage calculé dans le shader des vêtements) et tiennent un fusil devant eux, canon vers le bas ; ils ne lancent pas de tomates et ne lèvent pas les bras pour applaudir ou huer, toutes de Poly Haven (CC0).

Quatre autres scènes en plein air (Poly Haven, CC0) : « Toit-terrasse avec vue sur la ville » (`photos/toit.jpg`, Le Cap, 3 rangs), « Devant un stade » (`photos/stade.jpg`), « Forêt enneigée » (`photos/foret_neige.jpg`, treillis blanc et gris, casque blanc, fusil) et « Forêt tropicale » (`photos/foret_tropicale.jpg`, treillis vert et kaki, chapeau de brousse, fusil). Les palettes de camouflage sont dans `CAMO`, et chaque salle armée choisit la sienne (`camo`), son couvre-chef (`hat`) et sa couleur (`hatC`).

« Conférence avec un vrai public » (`photos/conference_public.jpg`) est une photo 360° d'un exposé dans l'auditorium du siège de l'ESO à Garching, avec une cinquantaine de spectateurs réels. Crédit : [ESO](https://www.eso.org/public/images/hq-auditorium-pan-ext/), licence CC BY 4.0, image réduite à 4096 × 2048. Les personnes étant reconnaissables, l'ESO interdit l'usage commercial de cette photo. Dans cette salle, aucun personnage 3D n'est ajouté ; la photo a été prise sur le côté du premier rang, pas depuis la place de l'orateur.

Pour ajouter une salle : déposer la photo dans `photos/`, puis l'ajouter à `PANOS` dans `index.html` (le réglage `yaw` tourne la photo pour que le public soit face à l'orateur, `seats` décrit les rangs de sièges ; sans `seats`, l'estrade et les gradins 3D sont gardés) et au menu `iRoom`.

## Public : pourcentage assis ou nombre debout

Le menu « Public » propose deux choix :

- **Pourcentage assis dans la salle** : le curseur « Salle remplie à » fixe la part des places occupées (sur la plage et en plein air, le public est debout en demi-cercle sur 180°).
- **Nombre debout devant soi** : on écrit le nombre de personnes (1 à 35). Elles se tiennent debout face à l'orateur, à 3 m, espacées de 25° et centrées : seule, la personne est en face ; à deux, elles sont à 25° l'une de l'autre ; à sept, elles couvrent 150°. Au-delà de 7, un nouveau rang se forme 1 m plus loin. Pendant la séance, les boutons − et + du bandeau rapprochent ou éloignent le groupe par pas de 50 cm (de 1 à 8 m), sans changer les personnes. Le pupitre est remplacé par les deux feuilles de notes.

## Intervention d'un participant

La case « Intervention d'un participant à 30 s » du menu déclenche, 30 secondes après le début de la séance, une interruption par une personne proche de l'orateur :

- public assis : la personne se lève et dit « Je ne suis pas d'accord », puis se rassoit ;
- public debout (plein air ou « Nombre debout devant soi ») : la personne lève la main et dit « J'ai une question » (sans lever la main si elle tient un fusil).

Les voix sont de vrais enregistrements (`audio/*.mp3`), voix d'homme ou de femme selon le personnage, joués par un élément `<audio>` débloqué au clic de départ (fiable sur téléphone, même iPhone en mode silencieux), avec repli sur un son spatialisé Web Audio. Une bulle affiche aussi la phrase au-dessus de la personne, et un sous-titre en bas de la vue, pendant 3,5 s. La personne est choisie dans les premiers rangs, dans la direction où regarde l'orateur. Le bouton « Tester la voix » du menu joue une phrase tout de suite, pour vérifier le son. Ils ont été produits avec la synthèse vocale neuronale Piper : voix « siwis » (femme, jeu de données SIWIS, université d'Édimbourg, CC BY 4.0) et « gilles » (homme, CC0).
