// Shared helpers for the JavaScript tests.
// The snippets export nothing, so each file is run in a sandbox (with its demo
// output silenced) and its top-level functions are read from the sandbox.
const fs = require('fs');
const vm = require('vm');

function load(path) {
  const sandbox = { console: { log() {} }, setTimeout, Promise };
  vm.runInNewContext(fs.readFileSync(path, 'utf8'), sandbox, { filename: path });
  return sandbox;
}

// Compare as JSON: arrays built inside the sandbox have a different Array
// prototype, which would make a strict deep-equal fail even when values match.
function eq(actual, expected) {
  const a = JSON.stringify(actual);
  const e = JSON.stringify(expected);
  if (a !== e) throw new Error(`got ${a}, expected ${e}`);
}

async function run(cases) {
  let passed = 0;
  for (const [name, check] of cases) {
    try {
      await check();
      console.log(`PASS  ${name}`);
      passed += 1;
    } catch (err) {
      console.log(`FAIL  ${name}: ${err.message}`);
    }
  }
  console.log(`${passed}/${cases.length} passed`);
  process.exitCode = passed === cases.length ? 0 : 1;
}

module.exports = { load, eq, run };
