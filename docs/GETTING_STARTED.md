# Getting started: putting your paper's code on GitHub

This guide is for trainees who have never used git or GitHub. It takes about
30 minutes the first time. You do not need to know any git commands.

**Why we do this.** Every CReM paper with sequencing data gets a GitHub repository
(a "repo") holding the code behind each figure. Reviewers and readers can then see
exactly how every panel was made, and the lab can find and re-run it years later.

**What you will do:**

1. Get a GitHub account and access to CReM-BU (once, ever)
2. Get your paper's repo and copy it to your computer
3. Add your scripts, with one short line per figure panel
4. Upload ("push") your changes
5. Check the README the template builds for you

Most of the README fills itself in. You only type a few things.

---

## 1. One-time setup

### 1a. GitHub account

- Make an account at <https://github.com/signup> (any email works; your BU email
  makes it easier for the Core to find you).
- Send your GitHub **username** to the Bioinformatics Core and ask to be added to
  the **CReM-BU** organization. Accept the invitation email when it arrives.

### 1b. Install GitHub Desktop (recommended)

GitHub Desktop is a normal app with buttons, so you never have to type git commands.

1. Download it from <https://desktop.github.com> and install it.
2. Open it and choose **Sign in to GitHub.com**. Your browser opens; log in and
   click **Authorize**.
3. If you see a page asking you to **authorize for CReM-BU** (single sign-on),
   click **Authorize** next to CReM-BU. Without this you can't upload.

> **Working on the SCC instead of your laptop?** You can't use GitHub Desktop
> there. Use the terminal steps marked **SCC / terminal** in each section below.
> One-time setup on the SCC:
>
> ```bash
> module load gh        # if available; otherwise ask the Core
> gh auth login         # choose GitHub.com -> HTTPS -> Yes -> Login with a web browser
> git config --global user.name  "your-github-username"
> git config --global user.email "your-github-noreply-email"
> ```
>
> Your no-reply email is on GitHub under **Settings → Emails** and looks like
> `12345678+username@users.noreply.github.com`. Using it keeps your real email out
> of the public history.

---

## 2. Get your paper's repo

### 2a. The repo is usually made for you

When your project starts, the Bioinformatics Core creates the repo with your
paper's details already filled in, and sends you the link. It looks like
`https://github.com/CReM-BU/Author_Year_Topic`.

<details>
<summary>No repo yet? Make one from the template yourself.</summary>

1. Go to <https://github.com/CReM-BU/paper-template>.
2. Click the green **Use this template** button → **Create a new repository**.
3. Owner: **CReM-BU**. Name: `FirstAuthor_Year_Topic` (e.g. `Ayers_2026_KRT17`).
   Visibility: **Private** (it is made public when the paper comes out).
4. Click **Create repository**, then tell the Core so they can add the project
   details.

</details>

### 2b. Copy it to your computer ("clone")

**GitHub Desktop:** File → **Clone repository** → find your repo in the list →
choose a folder on your computer → **Clone**.

**SCC / terminal:**

```bash
cd /path/where/you/keep/projects
git clone https://github.com/CReM-BU/Author_Year_Topic.git
cd Author_Year_Topic
```

You now have a normal folder on your computer, linked to GitHub.

---

## 3. What's in the folder

| Folder or file | What it is | Do you edit it? |
|---|---|---|
| `paper.yml` | The paper's details: project ID, data accessions, contacts, DOI | Rarely (see section 6) |
| `code/` | Processing that every figure depends on: alignment, QC, clustering | **Yes**: your scripts |
| `figures/` | Scripts that draw the figure panels | **Yes**: your scripts |
| `figures/_template.R` | A starting point for a new figure script | Copy it |
| `env/` | Package-version files, written for you by `save_session()` | No (just commit them) |
| `data/` | Stays empty. Big data files go to GEO or Zenodo, never here | No |
| `README.md` | The front page. **Mostly written automatically** | Only outside the `AUTO` markers |
| `scripts/` | The template's own tools | No |
| `docs/` | This guide | No |

You can organise `code/` and `figures/` however suits your project. Numbered
folders like `code/01_qc/` and `code/02_clustering/` help readers see the run order.

---

## 4. Add your code

Copy your analysis scripts into `code/` and `figures/`. Then make three small
additions to each script.

### 4a. Mark each figure panel (the most important step)

Above the code that draws a panel, add **one comment line** saying which panel it
is and what it shows:

```r
# Panel: 3B | Marker dot plot
DotPlot(obj, features = markers)
```

That's all the template needs. The figure-to-code table on the README is built from
these lines. Some variations:

```r
# Panel: 3G, 3H | scTOP alignment scores      several panels on one line
# Panel: 1A-C | UMAPs by sample                a range
# Panel: S4E | Motif deviations                a supplementary panel
```

- One script can make as many panels as you like; give each one its own line.
- It works the same way in R, Python, R Markdown and Jupyter notebooks.
- Only computational panels need a script. Microscopy, flow cytometry, Prism bar
  graphs and schematics do not.

### 4b. Record your package versions

At the top of each R script:

```r
source("scripts/save_session.R")
```

and as the **very last line**:

```r
save_session("fig3")      # use a short name for this script
```

When the script runs, this writes `env/sessionInfo_fig3.txt` with your R and
package versions. The README's Environment section is built from these files, so
you never look versions up by hand at submission. For Python, see the top of
`scripts/save_session.py`.

### 4c. Use paths that work on anyone's computer

- Run scripts from the repo's top folder, and write paths relative to it:
  `readRDS("data/seurat_object.rds")`, not `/restricted/projectnb/.../object.rds`.
- Don't use `setwd()`.
- If a path really must be machine-specific, put it in one place at the top of the
  script (or in a shared `config.R`) so others only change it once.

### 4d. Never add data files

No `.rds`, `.h5ad`, `.h5`, `.RData`, BAM or FASTQ files. The upload check rejects
them, and once a big file is in git history it is hard to remove. Data go to GEO
(raw and processed) or Zenodo (large objects). `data/README.md` says where to
download them from.

---

## 5. Upload your changes ("commit" and "push")

A **commit** is a saved snapshot of your changes with a short note. **Push**
uploads your commits to GitHub.

**Always get the latest version first.** The template updates the README on
GitHub by itself, so your copy can fall behind.

### GitHub Desktop

1. Click **Fetch origin** at the top, then **Pull origin** if it appears.
2. Your changed files are listed on the left. Tick the ones to include.
3. Bottom left, type a short summary, e.g. `Add Figure 3 scripts`.
4. Click **Commit to main**.
5. Click **Push origin** at the top.

### SCC / terminal

```bash
git pull                          # get the latest version first
git add code/ figures/ env/       # choose what to include
git commit -m "Add Figure 3 scripts"
git push
```

**Commit little and often**, e.g. each time a figure's code is ready. You don't
need to wait until everything is finished.

---

## 6. Check the result

1. Open your repo on GitHub. A minute or two after you push, the README updates
   itself.
2. Near the top, a **status line** lists anything still missing, for example the
   GEO accession or a figure with no script. Work through it at your own pace.
3. The **Actions** tab shows the automatic check:
   - ✅ green or ⚠️ yellow: fine. Yellow is a reminder, not a problem.
   - ❌ red: something needs fixing. Click it to see the message.

While your paper is in progress, `paper.yml` has `stage: draft`, and gaps only
appear as reminders.

### paper.yml: the few things you type

Open `paper.yml` in any text editor. Each field has a comment explaining it.
Usually the Core fills in the project ID and contacts. You add:

| When | Add |
|---|---|
| Your data are deposited | `accessions:`, e.g. `- GSE123456` |
| A preprint or paper exists | `doi:`. Title, authors and journal are then filled in for you |
| You have an interactive app | `shiny_url:` |
| **The paper is submitted** | change `stage: draft` to `stage: submission` |

With `stage: submission`, every gap becomes a red error, so nothing is missed in
the published version.

---

## 7. Before you submit the paper

- [ ] Every computational panel has a `# Panel:` line, and the README's figure
      table matches your figure list
- [ ] Each analysis script ends with `save_session(...)`, and `env/` is committed
- [ ] Data accessions and contacts are in `paper.yml`
- [ ] `stage: submission` is set and the Actions check is green
- [ ] The "Data and code availability" text from README section 2 is in the manuscript
- [ ] If you edited a figure by hand after plotting (cropping, moving labels in
      Illustrator), say so in a comment next to that panel's `# Panel:` line

For the full publication list, open your repo's **Issues** tab → **New issue** →
**New paper repository checklist**.

---

## 8. Common problems

| You see | What it means / what to do |
|---|---|
| `Password authentication is not supported` | GitHub doesn't take your password in the terminal. Run `gh auth login` (section 1b), or use GitHub Desktop. |
| `Permission denied` or `Repository not found` | You aren't in CReM-BU yet, or haven't authorized single sign-on (section 1b). Ask the Core. |
| `rejected ... fetch first` / `Updates were rejected` | GitHub has changes you don't have yet. Pull first (section 5), then push again. |
| A file has `<<<<<<<` and `>>>>>>>` lines after pulling | Two versions of the same lines changed (a "merge conflict"). Keep the lines you want, delete the marker lines, then commit. Ask for help if unsure. |
| Red ❌: "Data objects are committed" | A data file was added. Ask the Core to help remove it from history; deleting the file alone isn't enough. |
| Yellow ⚠️: "`# Panel:` tags not understood" | A `# Panel:` line has something other than a panel ID, e.g. `# Panel: UMAP`. Write `# Panel: 3B \| UMAP`. |
| I edited the README and my text disappeared | You wrote between `AUTO:START` and `AUTO:END` markers, which are rebuilt on every push. Write outside them, or change `paper.yml` instead. |

---

## 9. Words you'll see

| Word | Meaning |
|---|---|
| **Repository (repo)** | The project folder, stored on GitHub with its full history |
| **Clone** | Copy a repo from GitHub to your computer (done once) |
| **Commit** | A saved snapshot of your changes, with a note |
| **Push** | Upload your commits to GitHub |
| **Pull** | Download the latest changes from GitHub |
| **Branch** | A parallel version for trying changes; you can ignore these at first and work on `main` |
| **Pull request (PR)** | A proposal to merge a branch into `main`, so someone can review it first |
| **Actions** | GitHub's automatic checks, run on every push |

---

## Getting help

- CReM Bioinformatics Core: <https://crem-bu.shinyapps.io/CReM-BioinformaticsCore/>
- A worked example (CReM-BU members, until the paper is public): <https://github.com/CReM-BU/Ayers_KRT17>
- GitHub Desktop documentation: <https://docs.github.com/desktop>
