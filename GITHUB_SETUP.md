# Create the GitHub repo and push

The [GitHub CLI](https://cli.github.com/) (`gh`) was not available in this environment. Use either **GitHub.com** or **`gh`** on your machine.

## Option A — GitHub website

1. Open [github.com/new](https://github.com/new).
2. Repository name: e.g. `wayfair-independent-study` or `data-warehouse-independent-study`.
3. Choose **Public** or **Private**; **do not** add a README (this folder already has one).
4. Create repository, then in a terminal:

```bash
cd "/Users/anushkabhagchandani/Downloads/archive (5)/independent-study"
git branch -M main
git remote add origin https://github.com/YOUR_USER/YOUR_REPO_NAME.git
git push -u origin main
```

Use **SSH** if you prefer: `git@github.com:YOUR_USER/YOUR_REPO_NAME.git`.

## Option B — GitHub CLI

```bash
brew install gh
gh auth login
cd "/Users/anushkabhagchandani/Downloads/archive (5)/independent-study"
gh repo create YOUR_REPO_NAME --public --source=. --remote=origin --push
```

## After first push

- Turn on **GitHub Pages** (optional) if you want the README browsable as a site.
- Add a short **About** description: “Google Cloud SE scenario: star schema, cleaned fact table, MySQL DDL, GCP architecture.”  
- Doc layout: **`README.md`** (overview), **`EXPLORATION.md`** (scenario + data), **`STEP_BY_STEP.md`** (lab). Role and scope: **`ROLE_AND_SCOPE.md`**.
