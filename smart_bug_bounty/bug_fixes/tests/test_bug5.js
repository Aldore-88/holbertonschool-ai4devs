// Tests for topScores. Usage: node test_bug5.js <file.js>
const { load, eq, run } = require('./harness');

const { topScores } = load(process.argv[2]);

run([
  ['demo top 3 is [100, 87, 42]', () => eq(topScores([9, 100, 25, 87, 3, 42], 3), [100, 87, 42])],
  ['input array is not modified', () => {
    const scores = [9, 100, 25, 87, 3, 42];
    topScores(scores, 3);
    eq(scores, [9, 100, 25, 87, 3, 42]);
  }],
  ['k larger than array returns all, sorted', () => eq(topScores([10, 9, 100], 5), [100, 10, 9])],
  ['negatives and duplicates', () => eq(topScores([5, -10, 5, 0], 3), [5, 5, 0])],
  ['k = 0 returns []', () => eq(topScores([1, 2, 3], 0), [])],
]);
