const PRICES = { apple: 0.5, bread: 2.25, milk: 1.2 };

// Simulates a call to a remote pricing service.
function getPrice(id) {
  return new Promise((resolve) => setTimeout(() => resolve(PRICES[id]), 10));
}

// Return the total price of the cart, rounded to cents.
async function cartTotal(cart) {
  let total = 0;
  cart.forEach(async (item) => {
    const price = await getPrice(item.id);
    total += price * item.qty;
  });
  return Math.round(total * 100) / 100;
}

const cart = [
  { id: 'apple', qty: 4 },
  { id: 'bread', qty: 1 },
  { id: 'milk', qty: 2 },
];

cartTotal(cart).then((total) => console.log(`Total: $${total}`)); // expected: Total: $6.65
