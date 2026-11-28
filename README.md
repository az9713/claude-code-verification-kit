# Claude Code Verification: Best Practices

A check can pass work that is wrong. This repository holds one article about how to
prevent that in Claude Code, and a starter kit with the tests, hooks, skills and settings.

This is not an official Anthropic project. Anthropic did not review or approve it.

## Read the article

**[Open the article](https://az9713.github.io/claude-code-verification-kit/best-practices-meta-article.html)**
(GitHub Pages). GitHub cannot run an HTML page inside a README, so the image below links to the live page.

[![First screen of the article "Claude Code Verification: Best Practices"](assets/article.png)](https://az9713.github.io/claude-code-verification-kit/best-practices-meta-article.html)

The article has 75 numbered practices: what each practice is, why you need it, and how to use it in
Claude Code. [Section 12](https://az9713.github.io/claude-code-verification-kit/best-practices-meta-article.html#results)
lists what was run and what was not run.

## Sources

| Subject | Source |
|---|---|
| Verification | [How the Claude Code team thinks about verification](https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/), Addy Osmani, 16 November 2026 |
| Evals | [Building strong safety evaluations](https://www.anthropic.com/research/building-strong-safety-evaluations), Anthropic, 13 November 2026 |
| Migration | [Migrating our Messages API to Rust](https://www.anthropic.com/research/migrating-api-to-rust), Anthropic, 25 November 2026 |
| Chaos loop | [Using a "chaos loop" to harden the Claude Docs launch](https://claude.dev/blog/chaos-loop-claude-docs-launch/), Vivek Nair, 17 November 2026 |
| Security | [The enterprise guide to securing coding agents](https://claude.com/resources/articles/enterprise-guide-to-securing-coding-agents), Anthropic, 23 November 2026 |
| Claude Ship | [Introducing Claude Ship](https://claude.com/resources/articles/introducing-claude-ship), Anthropic, 23 November 2026 |
| Video | [Anthropic's Engineers Stopped Writing Code (Here's What They Do Instead)](https://www.youtube.com/watch?v=FohxTW5e3Xo), Bart Slodyczka, 13:30 |

The article also uses the Claude Code documentation. Its links are in the article text.

## The kit

[`kit/`](kit/) is a small recipe-search app with its guards. [`kit/README.md`](kit/README.md) gives the
commands. Copy `kit/` into its own git repository with `main` as the branch. Claude Code then applies
`kit/.claude/`.

- The sandbox does not run on native Windows. Use WSL2.
- `kit/enterprise/` holds examples. Nothing in it is active.
- The deny rules cover Claude's file tools, not every program.

## License

The kit code and the article text are under the [MIT license](LICENSE). The linked articles and the video
belong to their owners. The license does not cover them or the short quotations from them.
