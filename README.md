# field-prefix-strip-guard

A tiny, shell‑only Python utility that protects UI‑automation form‑field
normalisation. It removes a read‑back value’s prefix **only** when that prefix
exactly matches the control’s accessible name, then requires an exact match
with the expected value. Anything else fails closed – no fuzzy matching is
performed.

## Where the idea comes from

During a long‑running browser‑automation regression suite a single form test
started failing because the value read back from the UI included the control’s
own label as a prefix (e.g. “Email: user@example.com”). The quick fix was to
strip any leading text that *looked* like the label, but that approach would
also truncate legitimate data that merely started with the same characters.
The team therefore agreed on a stricter rule: strip the prefix **only** when it
is an exact match for the control’s accessible name, then demand an exact
equality with the expected value. Anything that does not meet this rule is
treated as a failure.

## Design notes

* **Pure core** - all logic lives in `src/core.py` as pure functions;
  `src/cli.py` only parses arguments, reads files, and sets exit codes.
* `strip_accessible_prefix(accessible_name, value)` returns a dict with
  `stripped`, `value`, `reason`. It strips only when the value starts with
  the accessible name exactly (case-sensitive) followed by one separator
  (`:`, space, `-`, or `|`). A similar-but-not-equal prefix - different
  case, a partial name, or the name glued to other letters - is never
  stripped. Data after the separator is preserved verbatim, even when it
  itself starts with `-`.
* `validate_field(accessible_name, raw_value, expected)` returns a dict
  with `verdict`, `normalized`, `stripped`, `reasons`. Verdicts:
  `exact_match`, `stripped_exact_match`, `mismatch`, `empty_after_strip`,
  `missing_expected` (fail closed when no expected value is supplied).
* `validate_fields(fields)` validates a list of `{name, value, expected}`
  dicts: `all_exact` only when every field matches, `has_mismatch` if any
  single field fails, `inconclusive` for an empty list.
* Shell only: it drives no browser and reads no live page.

## Usage

### Single‑field validation

```sh
python3 src/cli.py \
    --name Email \
    --value "Email: a@example.com" \
    --expected a@example.com \
    --json
```

* `--json` prints a JSON object with the verdict and the possibly‑stripped
  value.
* Exit codes
  * `0` – exact match (or stripped exact match) succeeded.
  * `1` – mismatch.
  * `2` – inconclusive or missing expected value.

### Batch validation from a JSON file

Create a `fields.json` like:

```json
[
  {"name": "Email", "value": "Email: a@example.com", "expected": "a@example.com"},
  {"name": "Username", "value": "Username: alice", "expected": "alice"}
]
```

Run:

```sh
python3 src/cli.py --input fields.json --json
```

The same exit‑code semantics apply to the overall batch result.

## Tests

The test suite lives under `test/`. Run it with the standard library runner:

```sh
python3 -m unittest discover -s test -v
```

All tests are pure‑Python and require no external services.

## License

MIT License – see the `LICENSE` file for details.

