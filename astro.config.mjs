// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import react from '@astrojs/react';
import keystatic from '@keystatic/astro';
import vercel from '@astrojs/vercel';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

// Old links that keep working. The About page is now the home page.
const redirects = {
  '/about': '/',
  // Work pages retired in the v2 refresh (Dec 2026), sent to their nearest replacement.
  '/work/asean-times-magazine': '/work/',
  '/work/balwik-magazine': '/work/',
  '/work/birds-calendar': '/work/',
  '/work/calling-cards': '/work/',
  '/work/kcd-technical-institute': '/work/',
  '/work/logo-design': '/work/',
  '/work/noors-gourmet-food': '/work/?c=packaging',
  '/work/ordination-album': '/work/',
  '/work/paper-ph-magazine': '/work/',
  '/work/product-labels': '/work/?c=packaging',
  '/work/nenas-herald-coffee': '/work/nenas-herald-herbal-coffee/',
  '/work/social-media-posters': '/work/?c=social',
  '/work/southern-tagalog-herald': '/work/',
  '/work/two-hearts-institute': '/work/smith-liturgical/',
  '/work/wgomez-rice': '/work/?c=packaging',
};
const redirected = Object.keys(redirects);

// Vercel matches redirect paths exactly (^/work/balwik-magazine$), but v1's links, sitemap and search results all
// end in a slash, so after the adapter writes its routes, let each redirect also match the trailing-slash form.
const slashTolerantRedirects = {
  name: 'slash-tolerant-redirects',
  hooks: {
    'astro:build:done': () => {
      const file = '.vercel/output/config.json';
      if (!fs.existsSync(file)) throw new Error('slash-tolerant-redirects: run after the Vercel adapter');
      const config = JSON.parse(fs.readFileSync(file, 'utf8'));
      for (const route of config.routes) {
        if (route.status >= 300 && route.status < 400 && /^\^\/[^()]*[^/]\$$/.test(route.src)) {
          route.src = route.src.replace(/\$$/, '/?$');
        }
      }
      config.routes.unshift(...securityHeaders());
      fs.writeFileSync(file, JSON.stringify(config, null, 2));
    },
  },
};

// Security headers on every response (owner-approved, Dec 2026). The pages' own inline scripts (theme, menu,
// analytics loader) are allowed by their SHA-256 hash, computed from the built HTML, so nothing else can run.
// The /keystatic admin (a React app that talks to GitHub) only gets the framing and sniffing rules, never the page CSP.
function securityHeaders() {
  const hashes = new Set();
  const walk = (dir) =>
    fs.readdirSync(dir, { withFileTypes: true }).forEach((e) => {
      const f = path.join(dir, e.name);
      if (e.isDirectory()) walk(f);
      else if (e.name.endsWith('.html')) {
        for (const [, attrs = '', body] of fs.readFileSync(f, 'utf8').matchAll(/<script(\s[^>]*)?>([\s\S]*?)<\/script>/g)) {
          if (/\ssrc=|application\/ld\+json/.test(attrs) || !body.trim()) continue;
          hashes.add(`'sha256-${crypto.createHash('sha256').update(body).digest('base64')}'`);
        }
      }
    });
  // The built pages are in dist/client at this point (the adapter copies them to .vercel/output/static afterwards).
  walk(fs.existsSync('dist/client') ? 'dist/client' : '.vercel/output/static');
  if (!hashes.size) throw new Error('security-headers: no inline scripts found, the CSP would block the theme script');
  const csp = [
    "default-src 'self'",
    `script-src 'self' ${[...hashes].sort().join(' ')}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'self' https://api.web3forms.com",
    "form-action 'self' https://api.web3forms.com",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "object-src 'none'",
  ].join('; ');
  const base = {
    'X-Frame-Options': 'DENY',
    'X-Content-Type-Options': 'nosniff',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'Permissions-Policy': 'camera=(), microphone=(), geolocation=(), interest-cohort=()',
  };
  return [
    { src: '^/(keystatic|api/keystatic)(/.*)?$', headers: { ...base, 'Content-Security-Policy': "frame-ancestors 'none'" }, continue: true },
    { src: '^/(?!keystatic(/|$)|api/keystatic(/|$)).*$', headers: { ...base, 'Content-Security-Policy': csp }, continue: true },
  ];
}

// https://astro.build/config
export default defineConfig({
  // Used to build absolute URLs for link previews (og:image, canonical) and the sitemap.
  site: 'https://jefreyjurado.com',
  redirects,
  // Pages are still built ahead of time; the adapter only runs the /keystatic admin page on demand.
  // webAnalytics adds Vercel's cookie-free visitor counter to every page.
  adapter: vercel({ webAnalytics: { enabled: true } }),
  integrations: [
    react(),
    keystatic(),
    // Lists every page for search engines at /sitemap-index.xml (redirects and the admin are left out).
    slashTolerantRedirects,
    sitemap({ filter: (page) => !redirected.some((r) => page.endsWith(`${r}/`)) && !page.includes('/keystatic') }),
  ],
});
