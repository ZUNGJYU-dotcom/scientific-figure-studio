# Maintaining the reusable entry

[Delivery ZIP](../delivery/scientific-figure-studio.zip) · [Latest stable version](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/releases/latest) · [Using the ZIP in a project](../skills/scientific-figure-studio/references/updates.md)

The archive is the persistent entry point. Its first file is `scientific-figure-studio/SKILL.md`. Each authorized installation or drawing request can check for a stable release. A tagged source snapshot contains the full offline Skill. A release check does not run on opening a ZIP, viewing help, importing a module, inspecting status or using the unmarked source directory.

## Publish a new version

1. Work in the complete source tree. Keep user projects, credentials, private artwork, caches and publication drafts outside the installable Skill. Update the numeric version in `scripts/studio.py` and `assets/studies/views.json` together. List any additional released files in `scripts/agent_setup.py`.
2. From the repository root, refresh the checked file list. Run the tests with no live customer data.

```sh
python -B tools/prepare_release.py --write
python -B tools/prepare_release.py
python -B -m unittest discover -s tests
python -B skills/scientific-figure-studio/scripts/agent_setup.py --self-test
```

3. Inspect the staged diff. Commit the intended source files, `assets/studies/segments.json` and `updates/stable.json` together. The latter two should always match the release bytes. The content checks depend on LF line endings. Keep `delivery/scientific-figure-studio.zip` unchanged for ordinary compatible updates.
4. Publish a new stable tag in the form `vMAJOR.MINOR.PATCH` on the reviewed commit. Create a [GitHub Release](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) from the configured maintainer account. Mark it latest and include the single HTML comment printed by the preparation command on a line of its own in the body. Include a direct link to the tagged `SKILL.md` for file-reading agents. A branch push, a tag by itself or a prerelease will not reach the delivery channel.
5. Extract an **unchanged** delivery ZIP in a fresh location. With network access and an empty user-owned test cache, run the following in the extracted Skill folder. Check that the reported version matches the release and that the first drawing report records it. Retest the subject offline.

```sh
python -B scripts/start.py --require-current
python -B scripts/paper.py demo --kind taiji --out smoke
python -B scripts/gallery.py build --subjects arm --collection --out teaching
python -B scripts/start.py --status
```

For a correction, publish a higher patch version. Never reuse a released version with different bytes. A rollback of the repository pointer alone will not downgrade clients. A breaking change to the loader, trusted account, repository name, path policy, test commands or schema may need a new delivery entry and explicit migration. `--starter` is for initial archive creation and refuses to overwrite an existing file.

## What the entry verifies

- The loader uses the public latest release endpoint, an exact publisher account and repository, a strictly numeric stable tag and the release's SHA-256 manifest digest. It requests named files from that tag at the same repository. The full release manifest lives outside the Skill to avoid self-reference.
- The trust boundary includes GitHub HTTPS, the maintainer account and the user's own installation and cache. A digest protects against mixed releases and damaged transfers. It is not an independent publisher signature. Use a reviewed offline snapshot where remote code is prohibited.
- Incoming paths, sizes, hashes, version ordering, required files and local redirects are checked. New code runs a temporary paired-center example and checks its slide before an atomic directory promotion. Customer inputs never enter that preflight. The previous copy stays available. A failed drawing is not replayed against a different version.
- A topic request retrieves the original lossless PNG data from bounded byte ranges in the tagged PPTX. A full-gallery request joins these verified pieces in order and checks the whole deck. Previously verified ranges can be reused after an interrupted connection. A network that strips HTTP range support can still use the full offline source snapshot.
- The loader uses no GitHub credentials. All network requests address public release metadata or published files. Set `SFS_OFFLINE=1` for the entire task to opt out. For isolated testing, `SFS_CACHE_DIR` can point at a separate private absolute path. Do not point it at a directory writable by other people.

See the [test scope](VERIFICATION.md) for distinctions between script execution, graphical proofing and recognition by particular agent applications.
