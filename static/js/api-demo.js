
const API_URL = '/api/products';

const form = document.getElementById('addForm');
const nameInput = document.getElementById('name');
const priceInput = document.getElementById('price');
const dataList = document.getElementById('dataList');
const message = document.getElementById('message');

// Показ повідомлень
function showMessage(text, color) {
    message.textContent = text;
    message.style.color = color;
}

// Завантаження товарів
async function loadData() {
    try {
        const response = await fetch(API_URL);

        if (!response.ok) {
            throw new Error('Помилка завантаження товарів');
        }

        const products = await response.json();

        dataList.innerHTML = '';

        products.forEach(product => {
            const item = document.createElement('div');
            item.className = 'item';
            item.textContent = product.name + ' — ' + product.price + ' грн';

            dataList.appendChild(item);
        });

    } catch (error) {
        dataList.textContent = 'Не вдалося завантажити товари';
        showMessage(error.message, 'red');
    }
}

// Додавання товару
form.addEventListener('submit', async function(event) {
    event.preventDefault();

    const name = nameInput.value.trim();
    const price = Number(priceInput.value);

    if (name === '' || !Number.isFinite(price) || price <= 0) {
        showMessage('Введіть правильну назву та ціну!', 'red');
        return;
    }

    try {
        const response = await fetch(API_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                name: name,
                price: price
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || 'Не вдалося додати товар');
        }

        showMessage('Товар успішно додано!', 'green');

        form.reset();

        await loadData();

    } catch (error) {
        showMessage('Помилка: ' + error.message, 'red');
    }
});

// Запуск
loadData();

