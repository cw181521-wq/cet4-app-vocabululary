/**
 * Copy only runtime static assets into ./public for Cloudflare Workers Static Assets deploy.
 * Ensures scripts/, worker.js, schema.sql, wrangler.jsonc, and audit reports are never exposed publicly.
 */
import fs from 'node:fs';
import path from 'node:path';

const ROOT = process.cwd();
const OUT_DIR = path.join(ROOT, 'public');

const RUNTIME_FILES = [
  'index.html',
  'sw.js',
  'manifest.json',
  'words_data.js',
  'phrases_data.js',
  'cet6_words_data.js',
  'cet6_phrases_data.js',
  'syn_ant_gloss_map.js',
  'examples_data.js',
  'paraphrase_clusters.js',
  'icon-192.png',
  'icon-512.png',
  'icon-maskable.png'
];

fs.rmSync(OUT_DIR, { recursive: true, force: true });
fs.mkdirSync(OUT_DIR, { recursive: true });

let totalBytes = 0;
let copied = 0;

for (const file of RUNTIME_FILES) {
  const src = path.join(ROOT, file);
  if (!fs.existsSync(src)) {
    throw new Error(`Missing required runtime file: ${file}`);
  }
  const dst = path.join(OUT_DIR, file);
  fs.copyFileSync(src, dst);
  const size = fs.statSync(dst).size;
  totalBytes += size;
  copied++;
  console.log(`  copied ${file} (${(size / 1024).toFixed(1)} KiB)`);
}

console.log(`Built ./public with ${copied} files (${(totalBytes / 1024 / 1024).toFixed(2)} MiB).`);
