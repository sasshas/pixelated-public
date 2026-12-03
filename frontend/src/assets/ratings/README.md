# Rating icons

Shown in the score pills on an item's page (`src/views/GameDetail.vue`), one per source.

| File | What | Source |
|---|---|---|
| `metacritic.png` | Metacritic logo (dark disc, yellow ring, white "m") | Copied from Popcornhour's `src/assets/ratings/metacritic.png` (Wikimedia Commons, `File:Metacritic.svg`, drawn to a 128px PNG). |
| `ign.svg` | IGN's red emblem | Wikimedia Commons, `File:IGN logo.svg` (public domain). Only the red emblem is kept, its box cropped to it: the "IGN" lettering is near-black and would vanish on the dark pill. |
| `gamespot.svg` | GameSpot's round logo, in white | Wikimedia Commons, `File:GameSpot favicon.svg` (public domain). Recoloured white (it is drawn black, which would vanish on the dark pill); size and class attributes removed. |
| `rawg.png` | RAWG's icon (white "R" on a black rounded square) | RAWG's own site icon, `https://rawg.io/assets/en/apple-icon-180x180.png`, unchanged (180px). Not public domain: RAWG's artwork, used only to label its score. |
| `opencritic.svg` | OpenCritic's orange icon | Wikimedia Commons, `File:OpenCritic Logo.svg` (public domain). Only the orange icon is kept, its box cropped to it; the dark "OpenCritic" lettering is removed. |

The SVGs were otherwise only tidied (editor comments and whitespace removed); they contain plain shapes, with no
scripts or links.

"Metacritic", "IGN", "GameSpot", "OpenCritic" and "RAWG" and their logos are trademarks of their owners. They are here to label
scores in a personal, self-hosted app.
