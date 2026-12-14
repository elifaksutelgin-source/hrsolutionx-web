const SECURITY_HEADERS = {
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  "X-XSS-Protection": "1; mode=block",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
};

const RETIRED_REDIRECTS = new Map([
  ["/cv", "/iletisim"],
  ["/cv.html", "/iletisim"],
  ["/en/candidates", "/en/contact"],
  ["/en/candidates.html", "/en/contact"],
  ["/ust-duzey-yonetici-secimi", "/yonetim-kurulu-ve-liderlik-danismanligi"],
  ["/ust-duzey-yonetici-secimi.html", "/yonetim-kurulu-ve-liderlik-danismanligi"],
  ["/en/executive-search", "/en/board-and-leadership-advisory"],
  ["/en/executive-search.html", "/en/board-and-leadership-advisory"],
  ["/rehber-executive-search-sureci", "/rehber-aile-sirketlerinde-profesyonellesme"],
  ["/rehber-executive-search-sureci.html", "/rehber-aile-sirketlerinde-profesyonellesme"],
  ["/en/executive-search-process-guide", "/en/professionalising-family-businesses"],
  ["/en/executive-search-process-guide.html", "/en/professionalising-family-businesses"],
]);

function normalizePath(pathname) {
  let clean = pathname.length > 1 && pathname.endsWith("/") ? pathname.slice(0, -1) : pathname;
  if (RETIRED_REDIRECTS.has(clean)) {
    return RETIRED_REDIRECTS.get(clean);
  }
  if (clean === "/index.html") {
    return "/";
  }
  if (clean.endsWith(".html")) {
    return clean.slice(0, -5) || "/";
  }
  return pathname;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const targetHost = url.hostname === "hrsolutionx.com" ? "www.hrsolutionx.com" : url.hostname;
    const targetPath = normalizePath(url.pathname);

    if (targetHost !== url.hostname || targetPath !== url.pathname) {
      return new Response(null, {
        status: 301,
        headers: {
          Location: `https://${targetHost}${targetPath}${url.search}`,
          ...SECURITY_HEADERS,
        },
      });
    }

    const assetResponse = await env.ASSETS.fetch(request);
    const headers = new Headers(assetResponse.headers);
    for (const [key, value] of Object.entries(SECURITY_HEADERS)) {
      headers.set(key, value);
    }

    if (
      url.pathname.startsWith("/assets/") ||
      url.pathname.startsWith("/favicon") ||
      url.pathname === "/apple-touch-icon.png"
    ) {
      headers.set("Cache-Control", "public, max-age=31536000, immutable");
    }

    return new Response(assetResponse.body, {
      status: assetResponse.status,
      statusText: assetResponse.statusText,
      headers,
    });
  },
};
