# RoArm Studio

Everything for the RoArm robot arm in one place.

| Part | What it is | Who it is for |
|---|---|---|
| `index.html` | Website: practise, learn and read the guide | Everyone |
| `toolkit/` | Safe control of a real RoArm-M2: 3D planner, Python, table protection | Event participants and organisers |
| `waveshare/` | Waveshare's official firmware, examples and SDK | Advanced users |

## Start
- **Try in the browser:** open the GitHub Pages link, or double-click `index.html`.
- **Use a real arm:** press **Code > Download ZIP**, unzip, then follow `toolkit/README.md`.

## Turn on the website (GitHub Pages)
**Settings > Pages**, choose branch `main` and folder `/ (root)`, then **Save**.

## Safety
The website cannot move a real robot. Only the code in `toolkit/` has table protection.
The toolkit is made for the RoArm-M2. Do not use it on an M3.

Licence: AGPL-3.0. Arm geometry and the `waveshare/` folder come from Waveshare.
