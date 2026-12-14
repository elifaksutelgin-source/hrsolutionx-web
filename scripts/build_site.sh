#!/usr/bin/env bash
set -euo pipefail

rm -rf dist
mkdir -p dist

# Copy public HTML, CSS, JS, icons, SEO files, and assets only (excludes instagram/, *.py, cloudflare-scheduler/)
cp -a *.html dist/
cp -a en dist/
cp -a assets dist/
cp -a style.css script.js robots.txt sitemap.xml site.webmanifest _headers _redirects dist/
cp -a favicon.ico favicon.svg favicon-32x32.png favicon-48x48.png apple-touch-icon.png dist/

echo "Built Cloudflare static site in ./dist ($(du -sh dist | cut -f1))"
