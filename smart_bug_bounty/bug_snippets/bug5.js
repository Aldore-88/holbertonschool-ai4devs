/**
 * Return the k highest scores, highest first.
 * The input array must not be modified.
 */
function topScores(scores, k) {
  const sorted = scores.sort().reverse();
  return sorted.slice(0, k);
}

const scores = [9, 100, 25, 87, 3, 42];
const podium = topScores(scores, 3);

console.log('Top 3:', podium); // expected: [ 100, 87, 42 ]
console.log('Original:', scores); // expected: [ 9, 100, 25, 87, 3, 42 ]
