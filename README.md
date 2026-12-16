# Site de Lily Leroy

Site statique (FR · EN · ES) publié avec GitHub Pages.

- `donnees/livres.json` : séries et livres (données publiques uniquement : titres, sous-titres, dates, ASIN, résumés de vente).
- `textes.py` : textes du site dans les trois langues.
- `build.py` : génère toutes les pages HTML. Relancer `python3 build.py` après chaque modification.
- `assets/` : styles, script, polices (hébergées sur le site, sans service tiers), couvertures et bannières.

Le statut des livres (disponible, précommande, à paraître) est calculé à partir de la date du jour au moment de la génération.
