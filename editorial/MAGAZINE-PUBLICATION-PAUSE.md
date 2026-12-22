# Magazine Library editorial pause

The Magazine Library is paused on the public website. Its complete previous collection and issue readers, editorial transcriptions, original artwork, and score proofs are preserved on the `magazine-editorial-drafts` branch (starting at commit `49b2066cc9a8e54cb964a3e54df1d4b414c6c0bc`).

Edit magazine issues individually on the draft branch. When the editor approves an issue for release, restore only its approved reader and required assets, update the magazine catalog and shared navigation deliberately, and regenerate the sitemap. Do not merge the entire draft branch into main: unrelated library content continues to evolve on main.

On main, old magazine reader URLs show a closed-collection notice and are marked noindex, and magazine-only source assets are omitted from the published tree. This is a public-website publication pause, not an access-control or confidentiality setting; GitHub history and the draft branch are public in this repository.
