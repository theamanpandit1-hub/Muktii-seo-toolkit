# MUKTII SEO Toolkit

A lightweight, dependency-free Python command-line tool for checking common on-page SEO signals in static HTML. Created for independent website owners, developers and digital marketing beginners.

## Features

- Page title and meta description presence, duplicate tags and length guidance
- H1 and heading structure
- Canonical tag and meta robots directive detection
- HTML language declaration
- Image alt-attribute checks, distinguishing missing attributes from decorative empty alt text
- Basic Open Graph metadata and link counts
- Human-readable and JSON output

## Getting started

Requirements: Python 3.10 or newer. No third-party packages or API keys.

Clone this repository or download the source. In the repository folder, run:

```bash
python seo_audit.py https://example.com
python seo_audit.py ./page.html
python seo_audit.py ./page.html --json
```

Please audit only websites you are permitted to access. The tool requests a single page, follows normal HTTP redirects and limits HTML input to 2 MiB.

## Run tests

```bash
python -m unittest -v
```

## Project status and limitations

This is an initial release. Findings are diagnostic suggestions, not Google ranking factors or guarantees. It examines received HTML, not JavaScript-rendered pages, HTTP X-Robots-Tag headers, robots.txt, sitemap contents, backlinks, page speed, or actual index status. Character lengths are editorial hints, not fixed search engine rules. Missing or empty tags may be intentional.

## Contributing

Issues and pull requests are welcome. Please include a minimal HTML example when reporting parser bugs, avoid submitting credentials or private website data, and include tests for changes in audit behavior.

## License

MIT License.
