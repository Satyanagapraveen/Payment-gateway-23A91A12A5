const API_BASE = "http://localhost:8000/api/v1";

let orderId = null;
let paymentId = null;
let pollInterval = null;

// --------------------
// UTILITIES
// --------------------
function getQueryParam(name) {
  const urlParams = new URLSearchParams(window.location.search);
  return urlParams.get(name);
}

function show(el) {
  el.style.display = "block";
}

function hide(el) {
  el.style.display = "none";
}

// --------------------
// ELEMENT REFERENCES
// --------------------
const orderAmountEl = document.querySelector('[data-test-id="order-amount"]');
const orderIdEl = document.querySelector('[data-test-id="order-id"]');

const upiBtn = document.querySelector('[data-test-id="method-upi"]');
const cardBtn = document.querySelector('[data-test-id="method-card"]');

const upiForm = document.querySelector('[data-test-id="upi-form"]');
const cardForm = document.querySelector('[data-test-id="card-form"]');

const processingState = document.querySelector('[data-test-id="processing-state"]');
const successState = document.querySelector('[data-test-id="success-state"]');
const errorState = document.querySelector('[data-test-id="error-state"]');

const successPaymentId = document.querySelector('[data-test-id="payment-id"]');
const retryBtn = document.querySelector('[data-test-id="retry-button"]');

// --------------------
// INITIAL LOAD
// --------------------
async function loadOrder() {
  orderId = getQueryParam("order_id");

  if (!orderId) {
    alert("order_id missing in URL");
    return;
  }

  try {
    const res = await fetch(`${API_BASE}/orders/${orderId}/public`);
    if (!res.ok) throw new Error("Order fetch failed");

    const order = await res.json();

    orderAmountEl.innerText = `₹${(order.amount / 100).toFixed(2)}`;
    orderIdEl.innerText = order.id;
  } catch (err) {
    alert("Invalid or expired order");
  }
}

// --------------------
// PAYMENT METHOD SELECTION
// --------------------
upiBtn.addEventListener("click", () => {
  show(upiForm);
  hide(cardForm);
});

cardBtn.addEventListener("click", () => {
  show(cardForm);
  hide(upiForm);
});

// --------------------
// CREATE PAYMENT
// --------------------
async function createPayment(payload) {
  hide(upiForm);
  hide(cardForm);
  show(processingState);

  try {
    const res = await fetch(`${API_BASE}/payments/public`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });

    const data = await res.json();

    if (!res.ok) throw new Error(data?.error?.description);

    paymentId = data.id;

    startPolling();
  } catch (err) {
    showError("Payment could not be processed");
  }
}

// --------------------
// UPI FORM SUBMIT
// --------------------
upiForm.addEventListener("submit", (e) => {
  e.preventDefault();

  const vpa = document.querySelector('[data-test-id="vpa-input"]').value;

  createPayment({
    order_id: orderId,
    method: "upi",
    vpa: vpa
  });
});

// --------------------
// CARD FORM SUBMIT
// --------------------
cardForm.addEventListener("submit", (e) => {
  e.preventDefault();

  const number = document.querySelector('[data-test-id="card-number-input"]').value;
  const expiry = document.querySelector('[data-test-id="expiry-input"]').value;
  const cvv = document.querySelector('[data-test-id="cvv-input"]').value;
  const name = document.querySelector('[data-test-id="cardholder-name-input"]').value;

  const [month, year] = expiry.split("/");

  createPayment({
    order_id: orderId,
    method: "card",
    card: {
      number: number,
      expiry_month: month,
      expiry_year: year,
      cvv: cvv,
      holder_name: name
    }
  });
});

// --------------------
// POLLING PAYMENT STATUS
// --------------------
function startPolling() {
  pollInterval = setInterval(async () => {
    try {
      // Use public endpoint for polling (no auth required)
      const res = await fetch(`${API_BASE}/payments/${paymentId}/public`);

      const data = await res.json();

      if (data.status === "success") {
        clearInterval(pollInterval);
        showSuccess(data.id);
      }

      if (data.status === "failed") {
        clearInterval(pollInterval);
        showError("Payment failed");
      }
    } catch (err) {
      clearInterval(pollInterval);
      showError("Payment failed");
    }
  }, 2000);
}

// --------------------
// SUCCESS / ERROR STATES
// --------------------
function showSuccess(id) {
  hide(processingState);
  show(successState);
  successPaymentId.innerText = id;
}

function showError(message) {
  hide(processingState);
  show(errorState);
  document.querySelector('[data-test-id="error-message"]').innerText = message;
}

// --------------------
// RETRY
// --------------------
retryBtn.addEventListener("click", () => {
  hide(errorState);
  show(upiForm);
});

// --------------------
// START
// --------------------
loadOrder();
