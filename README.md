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
