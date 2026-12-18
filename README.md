# StoryNest story publisher

This folder is your **story server**. Push it to a GitHub repo and turn on GitHub Pages. The app then downloads new stories from it without an app update.

```
story-publisher/
├── catalog.json          ← the list of published stories (the app reads this first)
├── stories/              ← one JSON file per story
│   ├── leos-kite-in-the-park.json
│   └── great-school-garden.json
├── images/               ← (optional) picture files for "image" illustrations
├── story-template.json   ← copy this to start a new story
├── publish.py            ← validates, bumps the version, updates catalog.json
├── privacy.html          ← your privacy policy page (Play Store needs its URL)
└── .nojekyll             ← tells GitHub Pages to serve files exactly as they are
```

## One-time setup: GitHub Pages (about 10 minutes)

1. **Create a GitHub account** at <https://github.com> if you don't have one.
2. **Create a new public repository** named `storynest-stories` (GitHub → **+** → *New repository*). Don't add a README.
   GitHub Pages is free for public repos. Your stories will be publicly readable, which is fine because they're meant to be read.
3. **Push this folder** to that repo:
   ```bash
   cd story-publisher
   git init
   git add .
   git commit -m "First stories"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/storynest-stories.git
   git push -u origin main
   ```
4. **Turn on Pages:** in the repo, go to **Settings → Pages → Build and deployment**, choose *Source: Deploy from a branch*, *Branch: `main`*, folder */ (root)*, then **Save**.
5. Wait 1–2 minutes, then open `https://YOUR-USERNAME.github.io/storynest-stories/catalog.json` in a browser. You should see the JSON.
6. **Point the app at it:** in `storynest/src/config/constants.ts` set
   ```ts
   export const STORY_BASE_URL = 'https://YOUR-USERNAME.github.io/storynest-stories/';
   ```
   (keep the trailing `/`). Your privacy policy is now at `…/storynest-stories/privacy.html`; use that URL in the Play Console.
7. The support address in `privacy.html` is `support@talkinghands.co.in`. If it changes, edit it there, then commit and push.

> The app only ever talks to `STORY_BASE_URL`. Catalog or image URLs pointing anywhere else are rejected.

## Publishing a new story (each time)

1. **Copy the template:**
   ```bash
   cp story-template.json stories/brave-little-fox.json
   ```
2. **Write the story** in that file:
   - `id`: lowercase words joined by dashes, unique, and never changed after publishing.
   - `level`: `"little"` (ages 4–6: 5–12 pages of 1–3 short sentences, 3 Star Words, 3 picture quiz questions) or `"big"` (ages 7–12: 8–15 pages, chapters optional, 5–8 Star Words, 5 quiz questions).
   - `premium`: `false` = free for everyone; `true` = needs "Unlock All Stories" or the subscription (only when the paywall is on).
   - `starWords`: each `word` must appear in the page text. Simple endings are matched too (`roar` matches "roared").
   - `quiz[].answer`: the **index** of the right choice (`0` = first). The app shows Little Readers 3 questions and Big Readers 5.
   - `moral`: starts with "What did we learn?"
   - Use one spelling style per story (`"language": "en-US"` or `"en-GB"`).
3. **Illustrations.** Each page uses one of two kinds:
   - **Emoji scene:** `{"type":"scene","background":"meadow","elements":[{"emoji":"🦊","x":0.4,"y":0.72,"size":0.3}]}`.
     `x`/`y` are the element's centre (0–1 across and down), and `size` is its width as a fraction of the picture (0.05–0.8). Add `"flip": true` to mirror it.
     Backgrounds: `meadow path farm field forest camp night snow beach sea pond park city room kitchen cottage school clouds autumn orchard space moon mars`.
     The recurring cast is Lily 👧, Max 👦, Grandpa Joe 👴, Finn the fox 🦊 and Rosie the rabbit 🐰.
   - **Picture file:** put `brave-fox-1.png` in `images/` and use `{"type":"image","url":"images/brave-fox-1.png","alt":"…"}`.
     Use 1200×900 (4:3) PNG/JPG/WebP files under ~300 KB. The app downloads them once and keeps them for offline reading.
     If you use CC BY art (for example from StoryWeaver), add a `credits` entry with title, author, license and link. It appears in the app's Credits screen.
4. **Validate and publish:**
   ```bash
   python3 publish.py publish stories/brave-little-fox.json
   ```
   This checks everything, sets or bumps `version`, updates `catalog.json`, and prints the exact `git` commands to run.
5. **Run the printed git commands** (`git add … && git commit … && git push`).
6. Within a minute or two, the app picks the story up on its next launch, when someone pulls down on the bookshelf, or from **Grown-ups → Stories & updates → Check for new stories**. New stories wear a **NEW** ribbon until each child opens them.

### Fixing or updating a published story
Edit the file and run `python3 publish.py publish stories/<file>.json` again. The version goes up by one, and devices replace their copy on the next check.

### Other commands
```bash
python3 publish.py check stories/*.json     # validate without publishing
python3 publish.py list                     # show what's in catalog.json
python3 publish.py unpublish <story-id>     # stop offering a story (already-downloaded copies stay)
```

### Emoji without bundled art
The app bundles Fluent Emoji art for every emoji used in the bundled stories and in this folder's stories at build time. If a new remote story uses a different emoji, `publish.py` warns you. The story still works, and that emoji shows in the phone's normal emoji style. To bundle it, run `npm run sync-emoji` in `storynest/` before your next app release.
