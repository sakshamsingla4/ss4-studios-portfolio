# SS4 Studios Portfolio

Static, dependency-free portfolio for **SS4 Studios** and **Saksham, Creator
& Founder**. The site uses plain HTML, CSS, and JavaScript and is prepared for
GitHub Pages.

## Preview locally

From this directory, run:

```powershell
py -m http.server 8000
```

Open `http://localhost:8000/`. Software and music project cards link to their
source folders on GitHub; the novel cards link to their WebNovel pages. The
category filters work without a backend.

## Project staging and privacy

Project copies are source-only. Generated builds, databases, personal datasets,
credential files, and media awaiting ownership review are excluded. Review
each project README and its licensing before making this repository public.
Never commit a real `.env`, API key, signing certificate, database dump, or
personal file. The root `.gitignore` blocks common secret and build artifacts.

The Zero-G OS Experiment has a browser simulation at
<https://sakshamsingla4.github.io/ss4-studios-portfolio/projects/software-ai/custom-os-experiment/>.
The [downloadable demo ZIP](downloads/ss4-zero-g-desktop-simulation.zip) contains
the browser simulation's source files; extract it and serve the folder over
HTTP to run it. It is not a bootable operating system. This repository does not
currently contain ready-to-install desktop app packages; other software entries
are source code with setup notes, not downloadable installers. Project-card
source ZIPs package each project folder for download; they are source archives,
not prebuilt executable apps.

Official links supplied by Saksham:

- YouTube: <https://youtube.com/@ss4studios>
- *The Gods Requested the Boy*: <https://www.webnovel.com/book/the-gods-requested-the-boy_34922430708319705>
- *The First Mage: Before the New World*: <https://www.webnovel.com/book/the-first-mage-before-the-new-world_36246748700958205>

GitHub profile: <https://github.com/sakshamsingla4>. RouteNote still links to
the platform until its official profile is confirmed.

## Publish with GitHub Pages

1. Sign in at <https://github.com/login> as `sakshamsingla4`. If you do not
   have access to the account, use GitHub's account recovery. Never share your
   password or a personal-access token in chat.
2. In VS Code, open the **Accounts** menu and choose **Sign in with GitHub**;
   finish authorization in the browser. For terminal pushes over HTTPS, install
   Git for Windows with Git Credential Manager enabled so Git can open a secure
   browser sign-in when needed.
3. Go to <https://github.com/new>, select owner `sakshamsingla4`, and create a
   **public** repository named `ss4-studios-portfolio`. Leave it empty; do not
   initialize it with a README, license, or `.gitignore`.
4. To avoid publishing your personal email in commits, sign in and open
   <https://github.com/settings/emails>. Enable **Keep my email addresses
   private**, then copy the `@users.noreply.github.com` address shown on that
   page (copy the whole address, including any number before the `+`). If you
   cannot see it, make sure you are signed in and refresh the page. In the VS
   Code terminal, from this project directory, initialize Git and set the
   commit identity locally:

   ```powershell
   git init -b main
   git config user.name "Saksham"
   git config user.email "233696851+sakshamsingla4@users.noreply.github.com"
   ```

5. Review the files and commit:

   ```powershell
   git status --short
   git diff --check
   git add .
   git diff --cached --name-only
   git diff --cached --check
   git commit -m "Build SS4 Studios portfolio"
   ```

   Review the staged file list before committing; `.gitignore` excludes
   credentials and private/generated data.
6. Connect the empty repository you created and push:

   ```powershell
   git remote add origin https://github.com/sakshamsingla4/ss4-studios-portfolio.git
   git push -u origin main
   ```

   On the first HTTPS push, complete Git Credential Manager's browser sign-in.
   GitHub does not accept your account password as a Git HTTPS password.
7. Open the repository's **Settings → Pages**. Under **Build and deployment**,
   choose **Deploy from a branch**, select `main` and `/(root)`, then save.
8. GitHub Pages will publish the site at
   <https://sakshamsingla4.github.io/ss4-studios-portfolio/>.
