# AI Slop Goggle

[![Update goggle](https://github.com/InkedCat/ai-slop-goggle/actions/workflows/update.yml/badge.svg)](https://github.com/InkedCat/ai-slop-goggle/actions/workflows/update.yml)

A [Brave Search Goggle](https://search.brave.com/goggles) that removes AI slop websites from search results. It is rebuilt every day from community-maintained blocklists.

**[Use this Goggle](https://search.brave.com/goggles?goggles_id=https%3A%2F%2Fraw.githubusercontent.com%2FInkedCat%2Fai-slop-goggle%2Fmain%2Fai-slop.goggle)**

Goggle URL:

```
https://raw.githubusercontent.com/InkedCat/ai-slop-goggle/main/ai-slop.goggle
```

## Sources

| List | Scope |
| --- | --- |
| [AI uBlock Origin Blacklist](https://github.com/alvi-se/ai-ublock-blacklist) | AI content farms |
| [Huge AI Blocklist, maintained fork](https://codeberg.org/just_a_husk/uBlockOrigin-AI-Blocklist) | AI-generated images, AI tools and accounts posting AI content |

The second list continues [laylavish's original](https://github.com/laylavish/uBlockOrigin-HUGE-AI-Blocklist), which has not been updated since October 2025.

## Policy

Anything on a source list is considered untrustworthy and is discarded, with no exceptions. This includes AI services such as `chatgpt.com`. When a list names only a page or an account, only that page or account is discarded, not the whole site.

To add or remove a website, report it to the list it comes from.

## How it works

[`build.py`](build.py) downloads the lists, merges and deduplicates them, and writes [`ai-slop.goggle`](ai-slop.goggle). A [workflow](.github/workflows/update.yml) runs it daily and commits any change.

If a list cannot be downloaded, looks truncated, or the result shrinks by more than 20%, the build fails and the previous version stays in place.

Brave keeps its own copy of each Goggle. To make it fetch the latest version, submit the Goggle URL again on the [submission page](https://search.brave.com/goggles/create).

## Run locally

Requires Python 3.9 or later, with no dependencies.

```sh
python build.py
python -m unittest discover -s tests
```

## License

[GPL-3.0](LICENSE), as required by the AI uBlock Origin Blacklist. The Huge AI Blocklist is released under CC0-1.0.
