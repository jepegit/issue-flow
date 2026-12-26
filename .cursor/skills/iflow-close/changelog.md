# Close step 3 — changelog trailers

The bullet travels in the close commit as trailers. `issue-flow changelog release <version>` writes `HISTORY.md` from them later, on the default branch. So never edit, stage, or create `HISTORY.md` here, also when it still has a `## [Unreleased]` section or is missing.

1. **Compose the bullet:** `<summary>. (#<N>)`. The summary is the `log "..."` text when given, else what changed for a user of the project, in sentence case. `<N>` is the focus issue. Start with the summary itself, without `- `.
2. **Make an id,** a fresh one per bullet:

   ```bash
   uv run python -c "import secrets; print(secrets.token_hex(6))"
   ```

3. **End the commit message** with this block. Use `git commit -F <file>`. One issue may have several blocks.

   ```text
   Changelog: <summary>. (#<N>)
   Changelog-Date: YYYY-MM-DD
   Changelog-Id: <12 hex>
   ```

4. Write the trailers without a confirm prompt, and report the text.

Do this also when a draft PR already exists. A version bump does not promote or append a heading. After the close, the changelog is settled. When two branches both edited an old `## [Unreleased]` section, `issue-flow agent sync-branch` keeps both sets of bullets (see `sync.md`).
