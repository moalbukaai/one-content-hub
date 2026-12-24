# Contributing

Thank you for helping. For a bigger change, open an issue first, so we agree on the idea before you spend time on it. The [roadmap](ROADMAP.md) lists ideas that are waiting for someone.

## Branches

| Branch | What it holds |
| --- | --- |
| `main` | The released version. It only changes when `dev` is released |
| `dev` | The next version. Every pull request goes here |
| `feature/...`, `fix/...`, `docs/...` | One change each, started from `dev` and deleted after the merge |

## Make a change

1. Fork the project and clone your fork. People with access to this repository can skip the fork.
2. Start from the newest `dev`:

   ```bash
   git switch dev
   git pull
   git switch -c feature/short-name
   ```

3. Make the change and try it in the app. Use a separate folder for test brands: `HUB_HOME=/tmp/hub-test .venv/bin/python app/server.py`.
4. Commit with a short message that says what changed, for example `Add Spanish to the app`.
5. Push your branch and open a pull request into `dev`, not `main`.
6. The maintainer reviews it. Only the maintainer merges.

## Before you open the pull request

- One change per pull request.
- The [tests](docs/manual/developer.md#tests) pass. GitHub also runs them on Linux and Windows.
- A change to a feature also updates its chapter in [the manual](docs/manual/README.md), with the labels exactly as the app shows them. A new feature gets its own heading.
- No brands, videos, logins, keys or other private files. `brands/` and `data/` are ignored by git, so leave them that way.
- The app never presses Post. Keep it that way.
- New text in the app is plain English. Add it to the files in `app/web/lang/` if you know the language, or say so in the pull request.

## Releases

The maintainer merges `dev` into `main` and adds a version tag, for example `v0.2.0`.

By contributing, you agree that your work is shared under the project's [MIT licence](LICENSE).
