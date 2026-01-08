const API_BASE = "http://localhost:8000/api/v1";
const app = document.getElementById("app");
const path = window.location.pathname;

// Store credentials after login
let merchantCredentials = {
  api_key: "key_test_abc123",
  api_secret: "secret_test_xyz789"
};

// ---------------- LOGIN ----------------
if (path === "/" || path === "/login") {
  app.innerHTML = `
    <form data-test-id="login-form">
      <input data-test-id="email-input" type="email" placeholder="Email" />
      <input data-test-id="password-input" type="password" placeholder="Password" />
      <button data-test-id="login-button" type="submit">Login</button>
      <p id="login-error" style="color: #dc3545; margin-top: 10px; display: none;">Invalid email. Use test@example.com</p>
    </form>
  `;

  const form = document.querySelector('[data-test-id="login-form"]');
  const emailInput = document.querySelector('[data-test-id="email-input"]');
  const errorMsg = document.getElementById("login-error");

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    
    const email = emailInput.value.trim();
    
    // Only allow test@example.com (password not validated per spec)
    if (email === "test@example.com") {
      window.location.href = "/dashboard";
    } else {
      errorMsg.style.display = "block";
    }
  });
}


// ---------------- DASHBOARD ----------------
if (path === "/dashboard") {
  // Fetch merchant info and stats in parallel
  Promise.all([
    fetch(`${API_BASE}/test/merchant`).then(res => res.json()),
    fetch(`${API_BASE}/stats`, {
      headers: {
        "X-Api-Key": merchantCredentials.api_key,
        "X-Api-Secret": merchantCredentials.api_secret
      }
    }).then(res => res.json())
  ])
    .then(([merchant, stats]) => {
      // Format amount in INR
      const formattedAmount = new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        minimumFractionDigits: 0
      }).format(stats.total_amount / 100);

      app.innerHTML = `
        <div data-test-id="dashboard">
          <h1 class="page-title">Dashboard</h1>
          
          <div class="section-title">API Credentials</div>
          <div data-test-id="api-credentials">
            <div>
              <label>API Key</label>
              <span data-test-id="api-key">${merchant.api_key}</span>
            </div>
            <div>
              <label>API Secret</label>
              <span data-test-id="api-secret">${merchantCredentials.api_secret}</span>
            </div>
          </div>

          <div data-test-id="stats-container">
            <div>
              <div class="stat-label">Transactions</div>
              <div data-test-id="total-transactions">${stats.total_transactions}</div>
            </div>
            <div>
              <div class="stat-label">Total Amount</div>
              <div data-test-id="total-amount">${formattedAmount}</div>
            </div>
            <div>
              <div class="stat-label">Success Rate</div>
              <div data-test-id="success-rate">${stats.success_rate}%</div>
            </div>
          </div>

          <a href="/dashboard/transactions">View Transactions &rarr;</a>
        </div>
      `;
    })
    .catch(err => {
      console.error("Error loading dashboard:", err);
      app.innerHTML = `
        <div data-test-id="dashboard">
          <h1 class="page-title">Dashboard</h1>
          
          <div class="section-title">API Credentials</div>
          <div data-test-id="api-credentials">
            <div>
              <label>API Key</label>
              <span data-test-id="api-key">${merchantCredentials.api_key}</span>
            </div>
            <div>
              <label>API Secret</label>
              <span data-test-id="api-secret">${merchantCredentials.api_secret}</span>
            </div>
          </div>

          <div data-test-id="stats-container">
            <div>
              <div class="stat-label">Transactions</div>
              <div data-test-id="total-transactions">0</div>
            </div>
            <div>
              <div class="stat-label">Total Amount</div>
              <div data-test-id="total-amount">&#8377;0</div>
            </div>
            <div>
              <div class="stat-label">Success Rate</div>
              <div data-test-id="success-rate">0%</div>
            </div>
          </div>

          <a href="/dashboard/transactions">View Transactions</a>
        </div>
      `;
    });
}

/// ---------------- TRANSACTIONS ----------------
if (path.startsWith("/dashboard/transactions")) {
  // Show loading state
  app.innerHTML = `
    <div class="transactions-page">
      <div class="transactions-header">
        <h1>Transactions</h1>
        <a href="/dashboard" class="back-btn">&larr; Back</a>
      </div>
      <p style="text-align: center; padding: 40px; color: #888;">Loading...</p>
    </div>
  `;

  fetch(`${API_BASE}/payments`, {
    headers: {
      "X-Api-Key": merchantCredentials.api_key,
      "X-Api-Secret": merchantCredentials.api_secret
    }
  })
    .then(res => {
      if (!res.ok) throw new Error("Failed to fetch payments");
      return res.json();
    })
    .then(payments => {
      console.log("Payments:", payments);

      if (!payments || payments.length === 0) {
        app.innerHTML = `
          <div class="transactions-page">
            <div class="transactions-header">
              <h1>Transactions</h1>
              <a href="/dashboard" class="back-btn">&larr; Back</a>
            </div>
            <div class="empty-state">
              <p>No transactions yet</p>
            </div>
          </div>
        `;
        return;
      }

      let rows = payments.map(p => {
        // Format amount
        const formattedAmount = `&#8377;${(p.amount / 100).toFixed(2)}`;
        
        // Format date
        const date = new Date(p.created_at);
        const formattedDate = date.toLocaleString('en-IN', {
          year: 'numeric',
          month: 'short',
          day: 'numeric',
          hour: '2-digit',
          minute: '2-digit'
        });

        // Status style
        let statusStyle = '';
        if (p.status === 'success') {
          statusStyle = 'background: #d4edda; color: #155724;';
        } else if (p.status === 'failed') {
          statusStyle = 'background: #f8d7da; color: #721c24;';
        } else {
          statusStyle = 'background: #fff3cd; color: #856404;';
        }

        return `
          <tr data-test-id="transaction-row" data-payment-id="${p.id}">
            <td data-test-id="payment-id">${p.id}</td>
            <td data-test-id="order-id">${p.order_id}</td>
            <td data-test-id="amount">${formattedAmount}</td>
            <td data-test-id="method">${p.method}</td>
            <td><span data-test-id="status" style="${statusStyle}">${p.status}</span></td>
            <td data-test-id="created-at">${formattedDate}</td>
          </tr>
        `;
      }).join("");

      app.innerHTML = `
        <div class="transactions-page">
          <div class="transactions-header">
            <h1>Transactions</h1>
            <a href="/dashboard" class="back-btn">&larr; Back</a>
          </div>
          <table data-test-id="transactions-table">
            <thead>
              <tr>
                <th>Payment ID</th>
                <th>Order ID</th>
                <th>Amount</th>
                <th>Method</th>
                <th>Status</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              ${rows}
            </tbody>
          </table>
        </div>
      `;
    })
    .catch(err => {
      console.error("Error loading transactions:", err);
      app.innerHTML = `
        <div class="transactions-page">
          <div class="transactions-header">
            <h1>Transactions</h1>
            <a href="/dashboard" class="back-btn">&larr; Back</a>
          </div>
          <div class="empty-state">
            <p>Unable to load transactions</p>
            <p style="margin-top: 10px; font-size: 14px;">Please ensure the API is running and try again.</p>
          </div>
        </div>
      `;
    });
}
