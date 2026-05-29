#!/usr/bin/env node

/**
 * HL7/FHIR Mock Data Generator - CLI Entry Point
 * This file is the npm bin entry point
 */

const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

// Get the directory of this script
const binDir = path.dirname(__filename);

// Use the compiled JavaScript if available
const distJS = path.join(binDir, '..', 'dist', 'index.js');
const compiledExists = fs.existsSync(distJS);

if (compiledExists) {
  const proc = spawn('node', [distJS, ...process.argv.slice(2)], {
    cwd: path.join(binDir, '..'),
    stdio: 'inherit'
  });
  proc.on('exit', (code) => process.exit(code || 0));
} else {
  // Fallback: spawn python cli directly
  console.error('Please run "npm run build" first to compile TypeScript');
  process.exit(1);
}