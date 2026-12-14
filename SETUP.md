# Publishing this repository and minting a DOI

Two separate things, in this order: GitHub Pages puts the report on the web,
Zenodo gives it a DOI you can cite in an NSF CV. Do Pages first — the live URL
is worth having in the README before you cut the release that Zenodo archives.

Use **github.com**, not git.uark.edu. Zenodo's automatic archiving integrates
with GitHub only; from a GitLab host you would have to upload every version to
Zenodo by hand.

---

## 1. Create the repository and push

On github.com, create a new repository. It must be **public** for GitHub Pages
on the free tier, and public is also what lets Zenodo archive it.

Suggested name: `arkansas-geologic-map-units`

```bash
cd path/to/this/folder
git init
git add .
git commit -m "Arkansas geologic map unit areas and nomenclature review"
git branch -M main
git remote add origin https://github.com/USERNAME/arkansas-geologic-map-units.git
git push -u origin main
```

## 2. Turn on GitHub Pages

Repository **Settings → Pages**. Under "Build and deployment", set Source to
**Deploy from a branch**, branch **main**, folder **/ (root)**. Save.

After a minute or two the site is live at:

```
https://USERNAME.github.io/arkansas-geologic-map-units/
```

`index.html` is served as the landing page. The SVG sits beside it at
`/Arkansas_geology_interactive.svg`.

Now edit `README.md` and replace `USERNAME` and `REPONAME` in the two links at
the top, then commit and push again.

### Embedding in an ArcGIS StoryMap

With the page live, use an **embed block** (not an image block) and paste the
Pages URL. GitHub Pages serves over HTTPS and does not block framing, so the
interactive version works inside the story.

Uploading the SVG as an **image** instead gives you a static picture — crisp,
but no map tips, no zoom, no clickable units. Scripts in an SVG only run when a
browser loads it as a document.

## 3. Add a license — before the release

`LICENSE` is already in the repository (CC BY 4.0, with the USGS public-domain
and use-constraint notice). Zenodo wants a license present before archiving,
so leave it in place.

## 4. Connect Zenodo

1. Go to **zenodo.org** and log in **with GitHub**, authorising the Zenodo app.
2. Open **zenodo.org/account/settings/github/**.
3. Find the repository in the list and toggle it **On**.

Do this **before** creating the release. Enabling the integration afterwards
does not retroactively archive an existing release — you would have to cut a
new one.

## 5. Cut a release

On GitHub: **Releases → Draft a new release**. Create a tag such as `v1.0.0`,
give it a title and a short description, and **Publish release**. A tag alone
is not enough; it has to be a published Release.

Within a few minutes Zenodo snapshots the repository at that tag and mints a
DOI.

## 6. Record the DOI

Zenodo issues two kinds:

- a **concept DOI** that always resolves to the latest version — cite this one
  in a CV
- a **version DOI** for each individual release — cite this when someone needs
  the exact state you used

From the Zenodo GitHub settings page, open the record and copy the concept DOI.
Then:

- put the DOI badge at the top of `README.md`
- uncomment and fill the `doi:` line in `CITATION.cff`
- replace `10.5281/zenodo.XXXXXXX` in the README citation block

Badge markdown:

```markdown
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX)
```

Commit and push. The badge does not require another release.

## 7. Add your ORCID

`CITATION.cff` has a commented `orcid:` line and `.zenodo.json` has a
`creators` block. Adding your ORCID to both means the record attaches to your
ORCID profile, which is what makes it show up cleanly in an NSF biosketch.

Note: when both `.zenodo.json` and `CITATION.cff` are present, **Zenodo reads
`.zenodo.json` and ignores `CITATION.cff`**. Both are included here because
`CITATION.cff` is what drives GitHub's "Cite this repository" button. Keep the
two consistent — if you change the author list or version in one, change it in
the other.

---

## Later versions

Each time the work changes materially:

1. Update `version:` in `CITATION.cff` and `.zenodo.json`, and `date-released`.
2. Commit and push.
3. Cut a new GitHub Release with the next tag.

Zenodo archives it automatically and issues a new version DOI under the same
concept DOI, building a version history that mirrors the repository.

## A note on scope

GitHub's own terms say Pages is not intended as a free web host for running a
business. A public research product of this size is squarely within normal use.
