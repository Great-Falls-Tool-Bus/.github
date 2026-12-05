# Contributing

These rules apply across Great Falls Tool Bus. Consult the repository’s contributor guide and, where available, its Justfile for development commands and the gate.

## The flow

Work is tracked in Linear, in the Great Falls Tool Bus workspace, team `GRE`. Ask a maintainer for a seat.

1. Start from a `GRE` issue in Todo. If none fits, ask for one.
2. Fork the repository and install the hooks.
3. Branch as `<type>/gre-<n>-<slug>`.
4. Commit, signed, with a conventional subject.
5. Run the checks.
6. Open a pull request from your fork with the `Linear:` line. A maintainer lands it by squash, and the merge moves the issue to Done.

A typo fix or a chore needs no issue. Until `GRE` issues exist, write `Linear: none` and a reason. A pull request opened before December 5, 2026 keeps its earlier id until it lands.

## Before you start

Use Git 2.34 or later for SSH signing. Sign in to the GitHub CLI with `gh auth login` and register a signing key. Accept the organization invitation before forking a private repository.

For repositories with a flake, enable `experimental-features = nix-command flakes` in `~/.config/nix/nix.conf`. [Install Nix](https://nixos.org/download/).

## Fork first

Clone your personal fork, named `<repo>-contrib`. Check that `origin` points to the fork and `upstream` to the organization.

    gh repo fork Great-Falls-Tool-Bus/<repo> --fork-name <repo>-contrib --clone --remote
    cd <repo>-contrib
    git remote -v

If your fork still has the plain name, rename it and point `origin` at the new name:

    gh repo rename <repo>-contrib -R <your-login>/<repo>
    git remote set-url origin https://github.com/<your-login>/<repo>-contrib.git

For an SSH remote, set `origin` to the SSH form instead:

    git remote set-url origin git@github.com:<your-login>/<repo>-contrib.git

If the repository has a flake, run `nix develop`. Where it tracks an `.envrc`, `direnv allow` enters the shell. Use its Just recipes inside that shell.

Sync your fork and branch from its current main:

    gh repo sync <your-login>/<repo>-contrib --source Great-Falls-Tool-Bus/<repo>
    git fetch origin
    git switch -c feat/gre-12-short-slug origin/main

## Install the hooks

Where the repository supplies `.githooks/` and `just hooks-install`, run `just setup` once. It sets `core.hooksPath` to `.githooks`, makes `origin` the default push remote and disables pushes to a configured `upstream`. It warns if commit signing is off.

If the repository has no shared-hook setup, use a local checkout of the public organization `.github` repository. Preserve existing repository hooks. In a clone without a repository hook path, run:

    git config --local core.hooksPath /absolute/path/to/.github/githooks

The shared hooks chain to a different global `core.hooksPath`. Lab’s global hooks run Huskycat. In other contributor environments, put the pilot package on `PATH` and check `huskycat --version`. If a custom global hook handles commits without calling Huskycat, keep that hook and select the repository as formatter:

    git config --local gftb.huskycatOwner repo

Huskycat formats staged comments before signing and adds its commit-message receipt. The installed Lab release skips partially staged files. A partially staged comment that still needs formatting can leave a signed commit without a receipt. The pilot candidate formats the staged snapshot and preserves unstaged work.

The hooks refuse pushes to organization remotes, unsigned commits in the pushed range and AI attribution. GitHub merge commits have a signature exemption. The hooks warn about branch names, commit subjects and em dashes. They also warn when a push to the organization adds a path from `tooling-paths.txt` in the shared hooks. On private GitHub Free repositories these local checks are advisory. Repository permissions control who can merge.

Where supplied, `just hooks-check` compares the installed hooks with the public mirror. `just hooks-test` runs the fixtures.

## Branches

Name the branch `<type>/gre-<n>-<slug>`. The type is `feat`, `fix`, `hotfix`, `docs`, `chore` or `ci`. The slug is short kebab-case. For example, `feat/gre-12-member-signup-copy`. A pull request with `Linear: none` uses `<type>/<slug>`.

## Commits

Use a Conventional Commits subject, `type(scope): summary`. The scope is optional. The branch prefixes also work as commit types. Additional types are `build`, `perf`, `refactor`, `revert`, `style` and `test`.

Sign every commit as yourself with a key registered on GitHub. Verify that GitHub shows it as verified. Human `Co-Authored-By` trailers are allowed. Omit AI or vendor attribution, “Generated with” lines, robot emoji and `[codex]` prefixes from commits, PR titles, descriptions and comments. Avoid em dashes in new text. Existing ones can stay until the paragraph is rewritten.

## Set up commit signing

For SSH, generate a key if needed. Register its public key under GitHub Settings, SSH and GPG keys. Select *Signing key* for commits. For SSH cloning, register it separately as an *Authentication key*, even if you use the same file.

    ssh-keygen -t ed25519 -C "your-github-login"

Configure signing and local verification with your public key:

    git config --global gpg.format ssh
    git config --global user.signingkey ~/.ssh/id_ed25519.pub
    git config --global commit.gpgsign true
    mkdir -p ~/.config/git
    echo "$(git config user.email) $(cat ~/.ssh/id_ed25519.pub)" >> ~/.config/git/allowed_signers
    git config --global gpg.ssh.allowedSignersFile ~/.config/git/allowed_signers

For GPG, register your public GPG key on GitHub, set `gpg.format` to `openpgp`, set `user.signingkey` to its fingerprint and enable `commit.gpgsign`. GitHub’s vigilant mode flags unsigned commits in your name.

Test signing in a disposable repository:

    cd "$(mktemp -d)" && git init -q && git commit -q --allow-empty -m "chore: signing check"
    git log -1 --format='%G?'

Expect `G`. For an unsigned or unverified commit, check your signing configuration and, for SSH, your allowed-signers file.

## Pull requests and landing

Push your branch to your fork and open a PR into upstream `main`:

    git push -u origin <branch>
    gh pr create --repo Great-Falls-Tool-Bus/<repo> --head <your-login>:<branch>

Use a conventional subject for the title, with no issue id. Fill in the template:

    Linear: fixes GRE-12

    ## What changed

    ## How tested

One `GRE` id per PR. Write `Linear: part of GRE-12` for a PR that does part of the issue. Write `Linear: none` and a reason for a docs fix or a chore. Dependabot PRs are exempt. Keep "What changed" to 150 words. Put test output under "How tested".

A maintainer lands each PR by squash, with the PR title and description as the commit message, so the `Linear:` line stays in the commit.

The PR form check runs on `.github`, `cad`, `LA-Mesh` and `meta-public`. It reads the branch, the `Linear:` line, `GRE-NEW` and the length of "What changed". It needs no token, runs on fork PRs and is advisory. It skips pull requests opened before December 5, 2026.

## Run the checks

Run the repository's checks on a Linux host before requesting review. Run `just` to list the recipes. Repositories use different gates, including `just check` and `just gate-deploy`. The platform’s release and changelog instructions belong to that repository. If you lack the required host or access, say so in the PR and a maintainer runs them.

## Agents

Agent tooling stays on your `<repo>-contrib` fork, on its `agents-overlay` branch. It never lands on upstream or in an upstream PR. It covers two kinds of files:

- Directives, skills, prompts, plugins and notes, such as `AGENTS.md`, `CLAUDE.md`, `.agents/` and `.claude/`.
- Scripts and receipts that exist to drive agent sessions, such as release sitting packets, gate scripts and merge receipt scripts.

`tooling-paths.txt` in the shared hooks lists the enforced paths. Hooks, CI and the product's own features stay out of it. Each exception names one exact path, a ticket and a reason. In meta, `just upstream-tooling-audit` checks every default branch against the list on meta's default branch, and `just upstream-tooling-audit pr <repo> <number>` checks one PR before merge. Use `.git/info/exclude` for untracked files in your clone. You sign and answer for changes you submit.

Agents never write to the `GRE` workspace directly. They write only through the checking service the maintainers run. Without it, an agent drafts and a person files. Every agent that writes for this organization follows these rules:

    Volunteers read this workspace. Write for them.
    File with a template. Fill the headings and add nothing.
    Title: at most 70 characters. Description: at most 120 words.
    Comment only to ask a question or report a block, in at most 40 words.
    Never write notes, receipts, logs, plans, file lists or ids from another tracker.
    Never add an "Agent notes" section.
    Never write "I" or name an agent, a model or the software you run in.
    Pull requests move status. Do not post it.
    Keep notes in your own tracker or on your fork.

## How this text and the hooks are federated

Maintainers change `steering/CONTRIBUTING.md` and `steering/githooks/` in private meta first. Copy the exact bytes into the public `.github` repository as `CONTRIBUTING.md` and `githooks/`, then into each consumer’s `.githooks/`. GitHub displays the public guide for repositories without their own contributing guide. In meta, `just contributing-check` compares the canonical files with the public mirror.
