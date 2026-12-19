# Site audit — https://maiwanki.webflow.io

**Score: 85/100 (B)** · fetched in 3957 ms · HTML 31.8 KB · status 200

## Page snapshot

- Title: “maiwanki - Say goodbye to laundry chores!” (41 chars)
- Meta description: “Your on-demand pick up and delivery laundry service in Kano. Fast, convenient, and reliable 24/7” (96 chars)
- H1: ['Say goodbye to laundry chores!'] · H2 count: 4
- Images: 28 (7 missing alt) · links internal/external: 1/6
- Scripts: 8 · inline style count: 0 · forms: 0 · inputs without label: 0/0 · iframes: 0
- Viewport: width=device-width, initial-scale=1 · lang: — · canonical: —
- JSON-LD blocks: 0 · Open Graph title/image: True/True

## Issues found (highest impact first)

| # | Severity | Area | Finding | Fix | Points |
|---|---|---|---|---|---|
| 1 | medium | Performance | HTML response took 3957 ms. | Enable server caching/CDN; target < 1000 ms. | −5 |
| 2 | low | Accessibility | <html> has no lang attribute. | Set <html lang="en"> (or the real language). | −2 |
| 3 | low | SEO | No canonical link. | Add <link rel="canonical" href="https://…"> with the preferred URL. | −2 |
| 4 | low | Accessibility | 7 of 28 images have no/empty alt text. | Write concise alt text for meaningful images; alt="" for decoration. | −2 |
| 5 | low | Accessibility | 3 links have no visible text and no aria-label. | Add aria-label on icon-only links. | −2 |
| 6 | low | SEO | No valid JSON-LD structured data. | Add LocalBusiness/Service schema (name, phone, area, hours). | −2 |

## Method & limits

Single-page fetch with the SiteAudit user agent (no crawl, no forms submitted). Response timing is one sample from this machine; Core Web Vitals (LCP/CLS/INP) need field data from Search Console or CrUX. JavaScript-injected content is not executed — server HTML only.
