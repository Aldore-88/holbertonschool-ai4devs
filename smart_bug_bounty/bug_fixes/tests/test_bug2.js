// Tests for cartTotal. Usage: node test_bug2.js <file.js>
const { load, eq, run } = require('./harness');

const { cartTotal } = load(process.argv[2]);

run([
  ['demo cart totals 6.65', async () => eq(await cartTotal([
    { id: 'apple', qty: 4 }, { id: 'bread', qty: 1 }, { id: 'milk', qty: 2 },
  ]), 6.65)],
  ['empty cart totals 0', async () => eq(await cartTotal([]), 0)],
  ['single item with quantity', async () => eq(await cartTotal([{ id: 'bread', qty: 3 }]), 6.75)],
  ['rounded to cents (1.2 * 3)', async () => eq(await cartTotal([{ id: 'milk', qty: 3 }]), 3.6)],
]);
