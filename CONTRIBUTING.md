# Contributing

Issues and pull requests are welcome.

Useful contributions include:

- A service level definition used in practice that this package does not
  cover yet, with the numerator and denominator stated exactly.
- A worked example from a real reporting problem, with the numbers changed
  so no company data is exposed.
- A correction to a formula, with a reference or a worked calculation.
- Tests for edge cases, especially slow moving and intermittent demand.

Please keep the package free of third party dependencies, and add a test for
every behaviour change.

Run the tests before opening a pull request:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
