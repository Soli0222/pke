#!/usr/bin/env node
// upstream-manifest.json に宣言した GitHub Release asset を取得し、同じディレクトリに vendor する。

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const root = process.cwd();
const mode = process.argv[2];
const checkOnly = mode === '--check';
const onlyDepName = checkOnly ? undefined : mode;

function walk(dir, files) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      walk(full, files);
    } else if (entry.isFile() && entry.name === 'upstream-manifest.json') {
      files.push(full);
    }
  }
}

function readJson(file) {
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch (err) {
    throw new Error(`${file}: invalid JSON: ${err.message}`);
  }
}

function writeIfChanged(file, content) {
  const next = Buffer.isBuffer(content) ? content : Buffer.from(content);
  if (fs.existsSync(file) && fs.readFileSync(file).equals(next)) {
    return false;
  }
  const tmp = `${file}.tmp-${process.pid}`;
  fs.writeFileSync(tmp, next);
  fs.renameSync(tmp, file);
  return true;
}

function validateDefinition(file) {
  const def = readJson(file);
  for (const key of ['depName', 'version', 'asset', 'output']) {
    if (typeof def[key] !== 'string' || def[key].length === 0) {
      throw new Error(`${file}: ${key} must be a non-empty string`);
    }
  }
  if (!/^[\w.-]+\/[\w.-]+$/.test(def.depName)) {
    throw new Error(`${file}: invalid depName ${def.depName}`);
  }
  if (!/^v\d+\.\d+\.\d+$/.test(def.version)) {
    throw new Error(`${file}: invalid version ${def.version}`);
  }
  if (path.basename(def.asset) !== def.asset || path.basename(def.output) !== def.output) {
    throw new Error(`${file}: asset and output must be file names`);
  }
  return { def, output: path.join(path.dirname(file), def.output) };
}

function digest(content) {
  return crypto.createHash('sha256').update(content).digest('hex');
}

function checkOne(file) {
  const { def, output } = validateDefinition(file);
  if (!fs.existsSync(output)) {
    throw new Error(`${file}: vendored manifest ${path.relative(root, output)} does not exist`);
  }
  const sha256 = digest(fs.readFileSync(output));
  if (def.sha256 !== sha256) {
    throw new Error(`${file}: sha256 does not match ${path.relative(root, output)}`);
  }
  console.log(`${path.relative(root, file)}: sha256 matches ${path.relative(root, output)}`);
}

async function syncOne(file) {
  const { def, output } = validateDefinition(file);
  const url = `https://github.com/${def.depName}/releases/download/${def.version}/${def.asset}`;
  const response = await fetch(url, {
    redirect: 'follow',
    headers: { 'user-agent': 'pke-upstream-manifest-sync' },
  });
  if (!response.ok) {
    throw new Error(`${file}: GET ${url} failed: HTTP ${response.status}`);
  }
  const body = Buffer.from(await response.arrayBuffer());
  if (body.length < 1024 || body.includes('404: Not Found')) {
    throw new Error(`${file}: GET ${url} returned an unexpected ${body.length} byte response`);
  }

  const outputChanged = writeIfChanged(output, body);
  const sha256 = digest(body);
  let jsonChanged = false;
  if (def.sha256 !== sha256) {
    def.sha256 = sha256;
    jsonChanged = writeIfChanged(file, `${JSON.stringify(def, null, 2)}\n`);
  }
  console.log(`${path.relative(root, file)}: ${def.depName} ${def.version} sha256=${sha256}${outputChanged || jsonChanged ? ' updated' : ' unchanged'}`);
}

async function main() {
  const fluxDir = path.join(root, 'flux');
  if (!fs.existsSync(fluxDir)) {
    throw new Error('run from the repository root');
  }
  const files = [];
  walk(fluxDir, files);
  let matched = false;
  for (const file of files.sort()) {
    if (onlyDepName && readJson(file).depName !== onlyDepName) {
      continue;
    }
    matched = true;
    if (checkOnly) {
      checkOne(file);
    } else {
      await syncOne(file);
    }
  }
  if (onlyDepName && !matched) {
    throw new Error(`no upstream-manifest.json found for ${onlyDepName}`);
  }
}

main().catch((err) => {
  console.error(err.message);
  process.exit(1);
});
