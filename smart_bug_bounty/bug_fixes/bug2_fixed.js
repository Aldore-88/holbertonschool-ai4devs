const PRICES = { apple: 0.5, bread: 2.25, milk: 1.2 };

// Simulates a call to a remote pricing service.
function getPrice(id) {
  return new Promise((resolve) => setTimeout(() => resolve(PRICES[id]), 10));
}

// Return the total price of the cart, rounded to cents.
// Fix: forEach does not await async callbacks, so the total was returned
// before any price arrived. Await all prices (in parallel), then sum.
async function cartTotal(cart) {
  const prices = await Promise.all(cart.map((item) => getPrice(item.id)));
  const total = cart.reduce((sum, item, i) => sum + prices[i] * item.qty, 0);
  return Math.round(total * 100) / 100;
}

const cart = [
  { id: 'apple', qty: 4 },
  { id: 'bread', qty: 1 },
  { id: 'milk', qty: 2 },
];

cartTotal(cart).then((total) => console.log(`Total: $${total}`)); // expected: Total: $6.65
