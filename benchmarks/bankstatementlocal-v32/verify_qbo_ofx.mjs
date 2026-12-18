#!/usr/bin/env node
/**
 * Zero-dependency QuickBooks Web Connect (.QBO / OFX 1.02 SGML) static validator.
 * Usage: node verify_qbo_ofx.mjs <path-to-file.qbo> [--credit-card]
 */
import fs from 'node:fs';

const args = process.argv.slice(2);
const filePath = args.find((a) => !a.startsWith('--'));
const expectCC = args.includes('--credit-card');

if (!filePath) {
  console.error('Usage: node verify_qbo_ofx.mjs <file.qbo> [--credit-card]');
  process.exit(2);
}

const content = fs.readFileSync(filePath, 'utf-8');
const issues = [];

if (!/OFXHEADER:100/.test(content)) issues.push('Missing OFXHEADER:100');
if (!/DATA:OFXSGML/.test(content)) issues.push('Missing DATA:OFXSGML');
if (!/VERSION:102/.test(content)) issues.push('Missing VERSION:102');

const bid = (content.match(/<INTU\.BID>(\d+)<\/INTU\.BID>/) || [])[1];
if (!bid) issues.push('Missing <INTU.BID>');

const curdef = (content.match(/<CURDEF>([A-Z]{3})<\/CURDEF>/) || [])[1];
if (!curdef) issues.push('Missing <CURDEF>');

const hasBank = /<BANKMSGSRSV1>[\s\S]*<\/BANKMSGSRSV1>/.test(content);
const hasCC = /<CREDITCARDMSGSRSV1>[\s\S]*<\/CREDITCARDMSGSRSV1>/.test(content);
if (expectCC && !hasCC) issues.push('Expected <CREDITCARDMSGSRSV1> container');
if (!expectCC && !hasBank && !hasCC) issues.push('Missing BANKMSGSRSV1 / CREDITCARDMSGSRSV1 container');

const ledger = (content.match(/<LEDGERBAL>[\s\S]*?<BALAMT>(-?[\d.]+)<\/BALAMT>[\s\S]*?<\/LEDGERBAL>/) || [])[1];
if (ledger === undefined) issues.push('Missing <LEDGERBAL><BALAMT>');

const txBlocks = [...content.matchAll(/<STMTTRN>([\s\S]*?)<\/STMTTRN>/g)].map((m) => m[1]);
const fitids = new Set();
let dupFitid = 0;
let badDate = 0;
let longName = 0;
let unescapedAmp = 0;

for (const block of txBlocks) {
  const dt = (block.match(/<DTPOSTED>([^<\r\n]+)/) || [])[1] || '';
  const fitid = (block.match(/<FITID>([^<\r\n]+)/) || [])[1] || '';
  const name = (block.match(/<NAME>([^<\r\n]+)/) || [])[1] || '';
  if (!/^\d{8}/.test(dt)) badDate++;
  if (!fitid || fitids.has(fitid)) dupFitid++;
  fitids.add(fitid);
  if (name.length > 32) longName++;
  if (/&(?!amp;|lt;|gt;|quot;|apos;)/.test(name)) unescapedAmp++;
}

if (dupFitid) issues.push(`Duplicate or empty FITID count: ${dupFitid}`);
if (badDate) issues.push(`Invalid DTPOSTED count: ${badDate}`);
if (longName) issues.push(`<NAME> exceeds QuickBooks 32-char limit count: ${longName}`);
if (unescapedAmp) issues.push(`Unescaped ampersand in <NAME> count: ${unescapedAmp}`);

const summary = {
  file: filePath,
  bytes: Buffer.byteLength(content, 'utf-8'),
  container: hasCC ? 'CREDITCARDMSGSRSV1' : (hasBank ? 'BANKMSGSRSV1' : 'NONE'),
  intuBid: bid || null,
  currency: curdef || null,
  ledgerBalance: ledger ?? null,
  transactions: txBlocks.length,
  valid: issues.length === 0,
  issues,
};

console.log(JSON.stringify(summary, null, 2));
if (!summary.valid) process.exit(1);
