
const API = "http://localhost:8000";

let userId = 1;

async function api(path, options = {}) {
    const response = await fetch(`${API}${path}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        }
    });

    const text = await response.text();
    let data = null;
    if (text) {
        try {
            data = JSON.parse(text);
        } catch {
            data = { detail: text };
        }
    }

    if (!response.ok) {
        throw new Error((data && data.detail) || `API request failed (${response.status})`);
    }

    return data;
}

// Load products
async function loadProducts() {
    try {
        const products = await api("/products");

        document.getElementById("product-list").innerHTML =
            products.map(product => `
                <div class="card">
                    <h3>${product.name}</h3>
                    <p>${product.description}</p>
                    <h4>₹${product.price}</h4>
                    <button onclick="addToCart(${product.id})">
                        Add to Cart
                    </button>
                </div>
            `).join("");

    } catch (error) {
        alert(error.message);
    }
}

// Add product to cart
async function addToCart(productId) {
    try {
        await api(`/cart/${userId}/items`, {
            method: "POST",
            body: JSON.stringify({
                product_id: productId,
                quantity: 1
            })
        });

        loadCart();
    } catch (error) {
        alert(error.message);
    }
}

// Load cart
async function loadCart() {
    try {
        const cart = await api(`/cart/${userId}`);

        document.getElementById("cart-list").innerHTML =
            cart.items.map(item => `
                <div class="cart-item">
                    ${item.product_name}
                    × ${item.quantity}
                    - ₹${item.unit_price * item.quantity}
                </div>
            `).join("");

        document.getElementById("total").innerText =
            `Total: ₹${cart.total}`;

    } catch (error) {
        console.error(error);
    }
}

// Place order
async function checkout() {
    try {
        const order = await api("/orders", {
            method: "POST",
            body: JSON.stringify({ user_id: userId })
        });

        alert(`Order ${order.id}: ${order.status}`);

        loadCart();
        loadOrders();

    } catch (error) {
        alert(error.message);
    }
}

// Load order history
async function loadOrders() {
    try {
        const orders = await api(`/orders/user/${userId}`);

        document.getElementById("order-list").innerHTML =
            orders.map(order => `
                <div class="order-item">
                    <h3>Order #${order.id}</h3>
                    <p>Status: ${order.status}</p>
                    <p>Total: ₹${order.total}</p>
                </div>
            `).join("");

    } catch (error) {
        console.error(error);
    }
}

loadProducts();
loadCart();
loadOrders();
