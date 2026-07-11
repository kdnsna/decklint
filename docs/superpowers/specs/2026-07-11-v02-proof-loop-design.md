# DeckLint v0.2 Proof Loop Design

**Status:** Approved direction, written specification pending final user review  
**Release target:** DeckLint `0.2.0` / Git tag `v0.2.0` / floating Action tag `v0`  
**Primary case:** “从生成到可交付：Ultimate PPT Master × DeckLint”

## 1. Product Outcome

DeckLint v0.2 turns two independent audit snapshots into a public, offline proof of improvement. It remains a read-only PowerPoint quality tool: DeckLint diagnoses and compares; Ultimate PPT Master interprets the findings and regenerates affected slides. DeckLint never edits a `.pptx`, calls a model, uploads a file, or claims that score movement proves subjective visual quality.

The release must make this loop understandable in one sentence:

> Generate a deck, audit it, repair the evidence-backed findings, and prove what improved.

The core public command is:

```bash
decklint compare before-report.json after-report.json \
  --output decklint-comparison \
  --fail-on-regression high
```

It writes `decklint-comparison.html` and `decklint-comparison.json` and returns exit code `0` when the comparison passes, `1` when a configured regression gate fails, and `2` for invalid reports or operational errors.

## 2. Scope and Non-Goals

### In scope

- Deterministic comparison of two `decklint-report/v1` JSON reports.
- A new public `decklint-comparison/v1` JSON Schema.
- Score, dimension, severity, and finding-family deltas.
- Resolved, persistent, and new finding classifications.
- An offline visual comparison report using the previews already embedded in the two audit reports.
- A regression gate for CI and Agent workflows.
- Improved title detection for `ai-generated` decks that use native title text without a PowerPoint title placeholder.
- An Agent repair-loop guide that consumes the existing audit JSON without duplicating rule logic.
- A real Ultimate PPT Master before/after case, GitHub Pages proof site, README hero refresh, launch assets, and a v0.2 release.
- Optional documentation-only cross-linking from Ultimate PPT Master to the pinned external DeckLint release after DeckLint v0.2 is verified.

### Explicitly out of scope

- Automatic PPTX modification or a “fix” command.
- Natural-language editing inside DeckLint.
- `.decklint.yml`, brand policy packs, SARIF, or PR comments in v0.2.
- Cloud storage, telemetry, Desktop, Bridge, providers, or model calls.
- Pixel-diff claims that two slides are aesthetically better.
- Replacing existing Ultimate PPT Master audit commands or copying DeckLint code into that repository.

## 3. Comparison Contract

### CLI

```text
decklint compare BEFORE_REPORT AFTER_REPORT
  --output decklint-comparison
  --fail-on-regression none|low|medium|high|critical
```

Defaults are `--output decklint-comparison` and `--fail-on-regression high`.

The comparison command accepts JSON reports only. It validates `schemaVersion == "decklint-report/v1"`, verifies all required fields before comparison, and does not re-open the source PPTX. This keeps the command fast, portable, and suitable for CI artifacts.

### Exit behavior

- `0`: no new high-confidence finding reaches the configured threshold and the overall score did not decrease.
- `1`: the overall score decreased or a new high-confidence finding reaches the configured threshold.
- `2`: a report is missing, malformed, uses an unsupported schema, or output cannot be written.

`--fail-on-regression none` disables the new-finding severity gate but still reports all deltas; it also disables the score-decrease gate so the command becomes observational.

### Comparison schema

`decklint-comparison/v1` contains:

- tool version and comparison schema version;
- before/after file name, SHA-256, slide count, profile, renderer, and source report schema;
- overall and five-dimension before/after/delta values;
- severity count before/after/delta values;
- gate configuration, pass/fail state, and machine-readable failure reasons;
- `resolved[]`, `persistent[]`, and `new[]` finding entries;
- per-slide before/after previews and finding summaries;
- deterministic summary text suitable for an Agent handoff.

The schema never includes absolute source paths. JSON output is stable across repeated runs for identical inputs.

## 4. Finding Matching

Audit finding IDs are evidence fingerprints and may change when a slide is regenerated. Comparison therefore uses a deterministic multiset match instead of requiring identical IDs.

1. Group findings by `(ruleId, slideIndex)`.
2. Sort each group by normalized bounding box, shape ID, evidence, and finding ID.
3. Pair entries in order up to the smaller group size.
4. Classify paired entries as `persistent`, excess before entries as `resolved`, and excess after entries as `new`.

Each comparison entry preserves both original finding objects where available. This makes the classification explainable while tolerating regenerated shape IDs. Moving a problem to another slide is classified as resolved on the old slide and new on the new slide, which is the safer CI interpretation.

## 5. AI-Generated Title Semantics

The current accessibility rule requires a populated PowerPoint title placeholder. Generated editable decks often use native text boxes instead, producing a systematic false positive despite a visible title.

For the `ai-generated` profile only, a slide counts as titled when either:

- it has populated `title` or `ctrTitle` placeholder text; or
- it has a native text shape in the top 25% of the slide, with an explicit maximum font size of at least 24 pt, non-empty text of at most 160 characters, and a bounding box covering at least 20% of slide width.

The inferred-title evidence is recorded in the normalized model and report. Baseline profile behavior remains unchanged. Decorative text, footer text, and text inside full-slide raster images do not qualify.

This is a deterministic semantic fallback, not an aesthetic judgment.

## 6. Architecture and File Boundaries

The implementation adds focused modules rather than expanding existing report code indefinitely.

- `src/decklint/comparison.py`: report validation, deterministic matching, deltas, and gate result.
- `src/decklint/comparison_report.py`: comparison JSON assembly and self-contained HTML rendering.
- `src/decklint/cli.py`: route the new `compare` subcommand and map errors to exit codes.
- `src/decklint/model.py`: expose only the normalized text geometry needed for semantic title inference.
- `src/decklint/rules.py`: profile-specific title resolution.
- `src/decklint/report.py`: publish `titleSource` for each audited slide.
- `schema/decklint-report-v1.schema.json`: allow the additive `titleSource` field without changing the v1 schema identifier.
- `schema/decklint-comparison-v1.schema.json`: public comparison contract.
- `tests/test_comparison.py`: matching, deltas, gates, malformed reports, and deterministic output.
- `tests/test_ai_generated_titles.py`: positive, negative, boundary, and baseline-profile cases.
- `tests/test_comparison_report.py`: offline HTML, redacted paths, preview pairing, and schema validation.

No comparison module reads ZIP/XML or invokes a renderer. It consumes only validated audit report dictionaries.

## 7. Error and Safety Handling

- Reject reports larger than 100 MiB before parsing.
- Parse JSON with standard-library code and reject non-object roots.
- Reject unsupported schema versions with a clear operational error.
- Escape every report-derived string inserted into HTML.
- Embed no remote CSS, JavaScript, images, analytics, or fonts.
- Treat missing previews as an available-data limitation, not a deck regression.
- Never follow URLs found in finding evidence.
- Never reveal the input report’s absolute path in JSON or HTML.
- Write outputs only after both reports validate and comparison assembly succeeds.

## 8. Ultimate PPT Master Proof Case

### Narrative

Create a 9-slide editable 16:9 PowerPoint titled “从生成到可交付”. The audience is AI builders, presentation creators, and GitHub users. The story is:

1. A prompt can generate slides, but delivery quality needs evidence.
2. Ultimate PPT Master creates the editable draft.
3. DeckLint audits structural quality locally.
4. Findings become a bounded repair brief.
5. Ultimate PPT Master regenerates only affected slides.
6. DeckLint re-audits and compares.
7. The final deck remains editable and private.
8. The two tools keep separate responsibilities.
9. Closing call to try the loop.

### Generation discipline

- Use the installed `ultimate-ppt-master` skill in editable PPTX mode.
- Use only public DeckLint and Ultimate PPT Master repository material as content sources.
- Follow the skill’s Strategist, Eight Confirmations, Executor, sequential SVG generation, quality checker, notes, finalize, and export gates.
- Preserve the first legitimate structural draft as `before.pptx`; do not manufacture corruption or sabotage a slide solely to lower its score.
- Audit `before.pptx` with the v0.2 `ai-generated` profile.
- Convert its real high-confidence findings into a slide-scoped repair ledger.
- Regenerate only affected pages and export `after.pptx` as a distinct file.
- Re-audit and create the comparison report.

If the first draft has no actionable high-confidence findings, use real low-confidence warnings and human visual QA to refine the deck, but do not present advisory changes as score-proven improvements. The public case must state exactly which changes were score-backed and which were visual polish.

### Case acceptance

- `after.pptx` has no new high/critical finding.
- Overall score increases, and no scored dimension decreases.
- At least one real finding is classified as resolved; otherwise the case is described as a clean-generation verification rather than a repair success.
- Every claimed repair maps to a finding ID or a separately labeled visual-QA note.
- Both PPTX files open, render the expected page count, and retain native editable text/shapes.
- All unintended overlap, clipping, and wrapping issues are fixed.

## 9. Public Proof and Repository Decoration

The repository adds:

- `examples/ultimate-ppt-master-proof/before.pptx`
- `examples/ultimate-ppt-master-proof/after.pptx`
- before/after audit JSON and HTML reports;
- comparison JSON and HTML reports;
- a concise case study with a repair ledger;
- `site/index.html`, a single-page public story with local assets and no tracking;
- `.github/workflows/pages.yml` for GitHub Pages deployment;
- a refreshed README hero with the real score delta and a 10-second before/after GIF;
- `assets/social-preview.png` in 1200×630 format;
- `docs/launch-kit.md` with concise Chinese and English launch copy, demo commands, and integration snippets.

After Pages deployment, the repository homepage URL points to the verified Pages URL. Repository topics include `powerpoint`, `pptx`, `linter`, `presentation`, `accessibility`, `ai-agents`, and `github-actions`. The release attaches wheel, sdist, the two PPTX files, and the comparison HTML.

The README must not claim `uvx decklint` works until PyPI actually publishes the package. Before PyPI authorization, it leads with a release-wheel command; after trusted publishing succeeds, it switches to the canonical `uvx decklint` command and verifies it in a clean environment.

## 10. Cross-Repository Boundary

Only after DeckLint `v0.2.0` and its public artifacts pass verification may Ultimate PPT Master receive a documentation-only integration:

- link to the DeckLint proof case;
- show an optional pinned `uvx decklint==0.2.0 audit` and `compare` loop;
- state that DeckLint is an external MIT quality gate;
- preserve existing audit commands and avoid adding DeckLint as a hard runtime dependency.

No DeckLint source is copied back. No Ultimate PPT Master generator, template, provider, Desktop, or Bridge code moves into DeckLint.

## 11. Tests and Release Gates

### Automated

- Python 3.10–3.13 on macOS, Windows, and Linux.
- Existing v0.1 audit/schema behavior remains backward compatible.
- Every comparison classifier has positive, negative, boundary, duplicate, and malformed-report tests.
- `decklint-comparison/v1` validates both generated and committed proof reports.
- Repeated comparison runs produce byte-identical JSON and HTML.
- Comparison HTML opens offline and contains no network URL or absolute path.
- Regression gates cover score decrease, new findings at every threshold, `none`, and exit code `2` errors.
- AI-generated title inference covers placeholder, inferred title, footer rejection, small text rejection, raster-only rejection, and unchanged baseline behavior.
- GitHub Pages build, Action v0.2 tag, wheel/sdist, clean install, `python -m decklint`, console script, and `uvx` are verified.
- Dependency vulnerability and license checks pass.

### Manual and visual

- Render and inspect every slide in before and after decks at full size.
- Inspect comparison HTML at desktop and narrow viewport widths.
- Verify all Pages links, release assets, README proof links, repository metadata, and dual-repo links.
- Confirm no private source, absolute local path, secret, annotation, or user metadata is committed.

## 12. Release Sequence

1. Implement and verify comparison plus title semantics on an isolated feature branch.
2. Generate the legitimate Ultimate PPT Master before deck.
3. Audit, repair, regenerate, re-audit, and build the proof assets.
4. Add the Pages site, README proof, launch kit, and release documentation.
5. Merge to `main` after local and review gates pass.
6. Wait for all `main` CI jobs to pass.
7. Publish `v0.2.0`, update `v0`, attach verified artifacts, and wait for tag CI.
8. Enable and verify GitHub Pages; update repository homepage metadata.
9. Complete PyPI trusted-publisher authorization and publish `0.2.0`; verify `uvx decklint` from a clean environment.
10. Add the optional pinned documentation link in Ultimate PPT Master and verify its own CI.

## 13. Success Definition

The release is complete only when a visitor can:

1. understand the product from the README first screen;
2. install or run the exact documented version successfully;
3. audit a PPTX and compare before/after reports offline;
4. inspect a genuine Ultimate PPT Master repair case with traceable evidence;
5. use `kdnsna/decklint@v0` in CI;
6. open the public Pages story and v0.2 release assets;
7. follow the optional cross-link from Ultimate PPT Master without either repository becoming coupled.
