// Serves ./out like a static host does: directory indexes, 404.html for unknown paths, and the
// security headers from render.yaml, so that tests run under the production rules.
import { createReadStream, existsSync, readFileSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { basename, dirname, extname, join, normalize, sep } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../out", import.meta.url));
const port = Number(process.env.PORT ?? 3000);
const types = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript",
  ".css": "text/css",
  ".json": "application/json",
  ".webmanifest": "application/manifest+json",
  ".xml": "application/xml",
  ".txt": "text/plain; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".woff2": "font/woff2",
};

const blueprint = readFileSync(new URL("../../render.yaml", import.meta.url), "utf8");
const rule = /- path: \/\*\n\s+name: (\S+)\n(?:\s+#.*\n)*\s+value: "?(.+?)"?\n/g;
const headers = Object.fromEntries(
  [...blueprint.replaceAll("\r", "").matchAll(rule)].map(([, name, value]) => [name, value]),
);
if (!headers["Content-Security-Policy"]) throw new Error("no security headers in render.yaml");
// The local API has no https.
headers["Content-Security-Policy"] = headers["Content-Security-Policy"].replace(
  "connect-src 'self'",
  "connect-src 'self' http://localhost:8000",
);

createServer((request, response) => {
  const path = decodeURIComponent(new URL(request.url ?? "/", "http://localhost").pathname);
  let file = normalize(join(root, path));
  if (file !== root && !file.startsWith(root + sep)) file = join(root, "404.html");
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, "index.html");
  if (!existsSync(file) && basename(file).startsWith("__next.")) {
    // On Windows, Next.js writes the prefetch file "__next.a.b.txt" as "__next.a/b.txt".
    const [, ...parts] = basename(file, ".txt").split(".");
    file = join(dirname(file), `__next.${parts.join("/")}.txt`);
  }
  const found = existsSync(file);
  if (!found) file = join(root, "404.html");
  response.writeHead(found ? 200 : 404, {
    ...headers,
    "Content-Type": types[extname(file)] ?? "application/octet-stream",
  });
  createReadStream(file).pipe(response);
}).listen(port, "127.0.0.1", () => console.log(`http://localhost:${port}`));
