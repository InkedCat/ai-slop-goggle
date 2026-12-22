# No AI Slop

A Brave Search [Goggle](https://search.brave.com/help/goggles) that hides AI content farms. It also pushes AI image galleries and tools to the bottom of the page, without removing them, so you can still find OpenAI if you search for it.

The list is rebuilt every day by GitHub Actions.

## Using it

Submit this URL at <https://search.brave.com/goggles/create>, then follow the Goggle:

```
https://raw.githubusercontent.com/InkedCat/ai-slop-goggle/main/ai-slop.goggle
```

Brave keeps its own copy, so submit the URL again when you want the latest version.

## Where the sites come from

- [AI uBlock Origin Blacklist](https://github.com/alvi-se/ai-ublock-blacklist) by alvi-se (GPL-3.0), hidden
- [Bad Website Blocklist](https://github.com/popcar2/BadWebsiteBlocklist) by popcar2 (CC0), hidden, only the "Low Effort Articles" section
- [Image-search AI Blocklist](https://codeberg.org/just_a_husk/uBlockOrigin-AI-Blocklist) by just_a_husk (CC0), pushed down. It's a fork of [laylavish's list](https://github.com/laylavish/uBlockOrigin-HUGE-AI-Blocklist).

If a site is missing or shouldn't be there, report it to the list it belongs to.

## Changing it

Add sites to `lists/custom.txt` to hide them. Domains in `lists/allowlist.txt` are never blocked entirely, though single pages or users on them still can be. The source lists are in `sources.json`.

You need Python 3.9 or newer:

```
python build.py
python -m unittest discover -s tests
```

If a source is down or suddenly loses most of its entries, the build fails and the old file stays.

## License

[GPL-3.0](LICENSE), same as alvi-se's list.
