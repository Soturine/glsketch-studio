# Adaptive engineering and evaluation review — glsketch-studio

2026-12-15 | Documentary review / PROPOSED / tests NOT_RUN. Scope: repository entrypoint and open PR metadata; not a full source, runtime or security audit. No change to existing release/requirements.

## Observed baseline
README.md: Python/PyOpenGL/Qt visual editor v1.3.0, safe AST parser, synchronized scene/code, undo/redo, legacy OpenGL educational export.

## Method selection and rationale
Use contract-first and property/metamorphic round-trip for geometry and AST parsing, characterization of existing exports and state model for edit/undo. Use iterative human-centered design and real rendering across graphics environments rather than pixel-perfect assertions for every layout.

## Candidate qualification scenarios
Transform→undo→redo preserves intended geometry; export/reimport equivalent shapes, not exact code spelling. Invalid source must retain last valid scene without executing code. Verify off-screen and native OpenGL rendering, representative driver/platform, keyboard operation and scene export in isolated process. Distinguish numeric tolerance from visual judgment.

## Boundaries and next evidence
Preserve educational immediate-mode behavior, safe parser, existing portable build; no arbitrary code execution or broad rewrite. Hardware/driver coverage not claimed.

## Adaptive lifecycle decision
Before material discovery, development, audit, correction or promotion inspect actual code, requirements, tests, prior decisions and risk. Compare current approach, alternative approaches (including novel ones), hybrid and simplification/no change. Research up-to-date primary sources when it can change a material decision; record date/version, evidence, fit, cost and limitations; if unavailable or unauthorized say so. No fixed methodology registry, mandatory TDD or indiscriminate removal of deterministic checks. Audit whether tests protect a capability or essential contract; accept alternate valid solutions; preserve approved criteria/frozen regressions, test negative and benign controls, distinguish real execution from mock, and qualify the grader. Reassess when evidence changes. Use the smallest sufficient process; no new dependencies, universal gate or metric-count target. All proposed examples NOT_RUN.

## Research leads (recheck at adoption)
- https://standards.ieee.org/ieee/29119-4/7500/
- https://www.w3.org/WAI/test-evaluate/

## Worked geometry and editor qualification (NOT_RUN)

Locate the AST parser, scene model, command history and exporter before adding checks. Construct an original triangle with known coordinates and one reversible transform; compare actual scene geometry with independently computed coordinates using declared numerical tolerance, then undo/redo and export/reimport. Equivalent Python source or valid UI layout need not match strings/pixels; a malicious/invalid input must never execute and must preserve the last valid scene according to contract. Distinguish parser validation from off-screen renderer, native driver and user interaction. Compare characterization of current code with minimal fix and alternative data representation only if useful; no forced rewrite. Record revision, driver, sample scene hash, coordinate deviations, actual artifact and task completion, with unsupported platforms NOT_RUN. [NASA V&V](https://www.nasa.gov/reference/5-0-product-realization/), [W3C evaluation](https://www.w3.org/WAI/test-evaluate/).
