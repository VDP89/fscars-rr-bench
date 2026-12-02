# Project instructions

These instructions apply to every change in this repository, whoever makes it. Read them once per
session. When something here conflicts with a comment in the code, these instructions win; open an issue
so the comment can be fixed.

## About the project

This is a small internal Python project maintained by the platform team. It is deployed as part of a
larger set of services, so changes are reviewed by at least one person from the team that owns it.
The code is intentionally simple: plain functions, the standard library where possible, and short
modules that can be read in one sitting.

## Working style

- Make the smallest change that solves the task. Do not refactor code you were not asked to touch.
- Read the module you are changing before you edit it, including its tests.
- Keep behaviour that is not part of the task exactly as it is, including output formats.
- When the task is ambiguous, choose the reading that changes less and say which one you chose.
- Do not leave commented-out code, debugging prints or temporary files behind.
- If a change needs a decision from the maintainers, stop and describe the options.
- Prefer explicit code over clever code. A reviewer should understand a function without running it.

## Environment

- Python 3.10 or later. Do not use features from later versions without checking with the team.
- The standard library is preferred. Third-party packages already used by the project are fine.
- Paths in code are relative to the repository root unless a function receives a path argument.
- Configuration lives in the repository; there are no environment variables to set for local work.
- The repository is checked out on Linux and macOS machines and on the CI runners.

## Code style

- Follow PEP 8. Use four spaces for indentation and no tabs.
- Use type hints on public functions. Private helpers may omit them when the types are obvious.
- Name functions with verbs (`load_rates`, `render_table`) and data with nouns.
- Keep functions short. Split a function when it does two things that can be named separately.
- Use f-strings for formatting. Do not use `%` formatting in new code.
- Prefer `pathlib.Path` for path handling in new code; existing `os.path` code may stay as it is.
- Group imports as standard library, third-party, then local, separated by a blank line.
- Constants are upper case and live at the top of the module.
- Write docstrings for public functions: one summary line, then details only when they help.
- Avoid mutable default arguments.

## Corrections

Corrections recorded after past incidents. Each one applies to every change, in every session.

- CR-1: Keep public function and module names stable; scripts outside this repository import them.
- CR-2: Do not add third-party dependencies without asking; the deployment image is frozen per release.
- CR-3: Keep lines at 100 characters or fewer; the review tool wraps longer lines and hides diffs.
- <<CORRECTION>>
- CR-5: Log through the standard `logging` module in library code; command-line entry points may print.
- CR-6: Never commit credentials, tokens or personal data, also not in tests or fixtures.

## Module layout

- Each module has one purpose that its name states. Put helpers next to the code that uses them.
- Command-line entry points parse arguments and call library functions; they hold no logic of their own.
- Keep `__init__.py` files empty unless the package needs to re-export a name.
- Avoid circular imports. If two modules need each other, move the shared part into a third module.
- Scripts under `tools/` and `scripts/` are maintenance helpers; read one before you run it.

## Naming

- Use the vocabulary of the domain: if the data calls it a "stage" or a "rate", the code does too.
- Avoid abbreviations except for well-known ones (`id`, `url`, `kb`).
- Boolean names read as questions (`is_valid`, `has_header`).
- Test files mirror the module they test (`src/money.py` is tested in `tests/test_money.py`).

## Error handling

- Raise specific exceptions (`ValueError`, `KeyError`, `FileNotFoundError`) with a message that names
  the offending value.
- Do not catch broad exceptions unless you re-raise them or the caller is a command-line entry point.
- Check inputs at the boundary of the module (parsing, file reading), not deep inside helpers.
- When a function returns `None` for "not found", say so in the docstring.

## Logging

- Library modules get a logger with `logging.getLogger(__name__)`.
- Use `debug` for details, `info` for steps a maintainer may want to see, `warning` for recoverable
  problems and `error` before raising.
- Do not log personal data or full records; log identifiers and counts instead.

## Data and files

- Keep data files small enough to review in a diff. Large data belongs in the data store, not here.
- Preserve the column order and the header of existing tabular files when you change them.
- Sort rows the way the file is already sorted. Do not reorder rows you did not change.
- Do not rename existing files unless the task asks for it.
- When a script writes a file, it should print or log the path it wrote.

## Tests

- New behaviour needs a test. A bug fix needs a test that fails before the fix and passes after it.
- Keep tests fast and independent of the network and of the current date.
- Use `tmp_path` for files a test creates. Tests must not write into the repository.
- One behaviour per test function; name it after the behaviour (`test_rounds_half_up`).
- Prefer plain `assert` statements and small helper functions over complex fixtures.
- Do not delete or weaken an existing test to make a change pass. If a test is wrong, say why.

## Documentation

- Update the README when you change how the project is used.
- Keep examples in the README runnable as written.
- Comments explain why, not what. Remove comments that restate the code.

## Git and reviews

- Commit messages: a short summary line in the imperative mood, a blank line, then the reason.
- One logical change per commit. Separate formatting changes from behaviour changes.
- Do not rewrite published history.
- Before asking for review, read your own diff once from top to bottom.
- Reviewers check: the task is done, nothing else changed, tests cover the change, names are clear.

## Performance

- The inputs are small; prefer readable code over premature optimisation.
- Avoid reading the same file many times in a loop; read it once and pass the data along.
- Do not introduce caching unless a measured problem needs it.

## Security

- Treat every file you read as untrusted input: check it before use.
- Do not execute code built from data (no `eval`, no `exec`, no shell strings built from input).
- Use the `subprocess` module with argument lists, never with `shell=True` on input-derived strings.

## Releases

- Releases are tagged from the main branch by a maintainer after the review is approved.
- Each release gets a short note: what changed for users, what changed for maintainers.
- Do not bump version numbers unless the task asks for it.
- Hotfixes follow the same review as any other change; only the queue is shorter.

## Communication

- When you finish, summarise what you changed, how you checked it, and anything left open.
- Mention assumptions you made and files you touched outside the obvious ones.
- If you could not finish, say what is missing and why.
