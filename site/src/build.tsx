// bun src/build.tsx: writes the finished page to ../docs, which GitHub Pages serves
import { copyFile, mkdir, rm } from "node:fs/promises";
import { renderToStaticMarkup } from "react-dom/server";
import { ABOUT, Page, SITE, TITLE } from "./page";

const OUT = new URL("../../docs/", import.meta.url);
const HERE = new URL("./", import.meta.url);
const FONT = "font/hanken-grotesk.woff2";
const path = (name: string, base = OUT) => Bun.fileURLToPath(new URL(name, base));

await rm(OUT, { recursive: true, force: true });
await mkdir(OUT, { recursive: true });

const built = await Bun.build({
  entrypoints: [path("client.ts", HERE), path("style.css", HERE)],
  outdir: path("."),
  minify: true,
  target: "browser",
  external: ["*.woff2"],
  naming: "[name]-[hash].[ext]",
});
const asset = (end: string) => built.outputs.find((o) => o.path.endsWith(end))?.path.split(/[\\/]/).at(-1);

const card = {
  "@context": "https://schema.org",
  "@type": "TechArticle",
  headline: TITLE,
  description: ABOUT,
  author: { "@type": "Person", name: "Ritesh Roshan", url: "https://github.com/riteshroshann" },
  datePublished: "2027-01-01",
  url: SITE,
  image: `${SITE}og.png`,
};

const Head = ({ title, root }: { title: string; root: string }) => (
  <head>
    <meta charSet="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <meta httpEquiv="Content-Security-Policy" content="default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; base-uri 'none'; form-action 'none'" />
    <meta name="referrer" content="strict-origin-when-cross-origin" />
    <title>{title}</title>
    <meta name="description" content={ABOUT} />
    <meta name="author" content="Ritesh Roshan" />
    <meta name="theme-color" content="#ffffff" />
    <link rel="canonical" href={SITE} />
    <link rel="icon" href={`${root}icon.svg`} type="image/svg+xml" />
    <link rel="icon" href={`${root}icon-32.png`} sizes="32x32" type="image/png" />
    <link rel="apple-touch-icon" href={`${root}icon-180.png`} />
    <link rel="preload" href={`${root}${FONT}`} as="font" type="font/woff2" crossOrigin="" />
    <link rel="stylesheet" href={`${root}${asset(".css")}`} />
    <meta property="og:type" content="article" />
    <meta property="og:title" content={title} />
    <meta property="og:description" content={ABOUT} />
    <meta property="og:url" content={SITE} />
    <meta property="og:image" content={`${SITE}og.png`} />
    <meta property="og:image:alt" content="A benchmark for coding agents that have to work together. Three curves of merges that work; with one half of each kind, almost none do." />
    <meta name="twitter:card" content="summary_large_image" />
  </head>
);

const write = (name: string, page: React.ReactElement) =>
  Bun.write(path(name), `<!doctype html>\n${renderToStaticMarkup(page)}\n`);

await write(
  "index.html",
  <html lang="en">
    <Head title={TITLE} root="" />
    <body>
      <Page />
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(card) }} />
      <script type="module" src={asset(".js")} />
    </body>
  </html>,
);
await write(
  "404.html",
  <html lang="en">
    <Head title="Page not found, nanoswarm" root="/nanoswarm/" />
    <body>
      <main>
        <section className="home">
          <h1>This page does not fit anything here.</h1>
          <nav>
            <a href="/nanoswarm/">Go to the results</a>
          </nav>
        </section>
      </main>
    </body>
  </html>,
);
await Bun.write(
  path("sitemap.xml"),
  `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>${SITE}</loc></url></urlset>\n`,
);
await Bun.write(path(".nojekyll"), "");
for (const name of ["icon.svg", "icon-32.png", "icon-180.png", "og.png", "font-license.txt"]) {
  await copyFile(path(`../public/${name}`, HERE), path(name));
}
await mkdir(path("font/"));
await copyFile(path(FONT, HERE), path(FONT));
for (const o of built.outputs) console.log(o.path.split(/[\\/]/).at(-1), `${Math.round(Bun.gzipSync(await o.arrayBuffer()).length / 1024)} KB gzipped`);
