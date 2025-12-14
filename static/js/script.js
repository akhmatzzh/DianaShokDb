// Основные функции для выполнения запросов
function executeQuery(queryType) {
    showLoading('Выполнение запроса...');

    console.log(`Выполняем запрос: ${queryType}`);

    // Используем новые API endpoints
    fetch(`/api/${queryType}`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            console.log('Получены данные:', data);
            if (data.success) {
                showResults(data);
            } else {
                showError(data.error || 'Неизвестная ошибка');
            }
        })
        .catch(error => {
            console.error('Ошибка выполнения запроса:', error);
            showError('Ошибка сети: ' + error.message);
        });
}

function executeCustomQuery() {
    const sql = document.getElementById('customQuery').value.trim();
    if (!sql) {
        alert('Введите SQL запрос');
        return;
    }

    showLoading('Выполнение пользовательского запроса...');

    fetch('/api/query', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ sql: sql })
    })
    .then(response => {
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return response.json();
    })
    .then(data => {
        if (data.success) {
            showResults(data);
        } else {
            showError(data.error || 'Неизвестная ошибка');
        }
    })
    .catch(error => {
        showError('Ошибка сети: ' + error.message);
    });
}

// Показать результаты в модальном окне с черным фоном и белым текстом
function showResults(result) {
    const container = document.getElementById('resultsContainer');

    // Очищаем контейнер
    container.innerHTML = '';

    if (!result.data || result.data.length === 0) {
        container.innerHTML = `
            <div class="alert alert-info" style="background: rgba(15, 82, 186, 0.2); border-left: 4px solid #0F52BA; color: white;">
                <i class="fas fa-info-circle me-2"></i>
                Запрос выполнен успешно, но данных не найдено.
            </div>
        `;
    } else {
        // Создаем таблицу с черным фоном и белым текстом
        let tableHtml = `
            <div class="table-responsive">
                <table class="table table-striped table-hover" style="background: #2C3E50; color: white;">
                    <thead>
                        <tr style="background: #1A1A2E;">
                            ${result.columns.map(col => `<th style="background: #1A1A2E; color: #FFD700; border-color: #34495E;">${escapeHtml(col)}</th>`).join('')}
                        </tr>
                    </thead>
                    <tbody>
                        ${result.data.map((row, index) => `
                            <tr style="background: ${index % 2 === 0 ? '#2C3E50' : '#34495E'};">
                                ${result.columns.map(col => `<td style="color: white; border-color: #34495E;">${escapeHtml(formatCellValue(row[col]))}</td>`).join('')}
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            </div>
        `;

        container.innerHTML = tableHtml;
    }

    // Информация о результате с темным фоном
    const executionTime = result.execution_time ? ` (за ${result.execution_time}с)` : '';
    const infoHtml = `
        <div class="alert alert-success mb-3" style="background: rgba(80, 200, 120, 0.2); border-left: 4px solid #50C878; color: white;">
            <i class="fas fa-check-circle me-2"></i>
            Запрос выполнен успешно! Найдено записей: <strong>${result.rowcount || result.data.length}</strong>${executionTime}
        </div>
    `;

    container.insertAdjacentHTML('afterbegin', infoHtml);

    // Показываем модальное окно
    const modal = new bootstrap.Modal(document.getElementById('resultsModal'));
    modal.show();

    // Убеждаемся, что загрузка скрыта
    hideLoading();
}

// Показать ошибку с черным фоном и белым текстом
function showError(error) {
    const container = document.getElementById('resultsContainer');
    container.innerHTML = `
        <div class="alert alert-danger" style="background: rgba(224, 17, 95, 0.2); border-left: 4px solid #E0115F; color: white;">
            <h6 style="color: white;"><i class="fas fa-exclamation-triangle me-2"></i>Ошибка выполнения запроса</h6>
            <pre class="mt-2 mb-0" style="background: #1A1A2E; color: white; border: 1px solid rgba(255,215,0,0.3); padding: 10px; border-radius: 5px;">${escapeHtml(error)}</pre>
        </div>
    `;

    const modal = new bootstrap.Modal(document.getElementById('resultsModal'));
    modal.show();
    hideLoading();
}

// Вспомогательные функции
function escapeHtml(unsafe) {
    if (unsafe === null || unsafe === undefined) return 'NULL';
    return unsafe.toString()
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function formatCellValue(value) {
    if (value === null || value === undefined) return 'NULL';
    if (value === '') return '""';
    if (typeof value === 'boolean') return value ? 'Да' : 'Нет';
    if (typeof value === 'number') {
        // Форматирование денежных значений
        if (value >= 1000) {
            return value.toLocaleString('ru-RU', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            }) + ' ₽';
        }
    }
    return value.toString();
}

// Функции загрузки
function showLoading(message = 'Выполнение запроса...') {
    const container = document.getElementById('resultsContainer');
    container.innerHTML = `
        <div class="text-center py-4" style="color: white;">
            <div class="loading-spinner mb-3"></div>
            <p class="text-muted" style="color: #AAAAAA;">${message}</p>
        </div>
    `;

    const modal = new bootstrap.Modal(document.getElementById('resultsModal'));
    modal.show();
}

function hideLoading() {
    // Автоматически скрывается при показе результатов
}

// Проверка статуса БД при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    const statusElement = document.getElementById('dbStatus');
    if (!statusElement) return;

    statusElement.innerHTML = '<span class="text-warning">⏳ Проверка подключения...</span>';

    // Таймаут для проверки
    const timeout = setTimeout(() => {
        statusElement.innerHTML = '<span class="text-danger">❌ Таймаут проверки</span>';
    }, 8000);

    fetch('/api/check_connection')
        .then(response => response.json())
        .then(data => {
            clearTimeout(timeout);
            if (data.success) {
                statusElement.innerHTML = '<span class="text-success">✅ База данных подключена</span>';

                // Автоматически обновляем статистику
                updateQuickStats();
            } else {
                statusElement.innerHTML = `<span class="text-danger">❌ Ошибка: ${data.error || 'Нет подключения к БД'}</span>`;
            }
        })
        .catch(error => {
            clearTimeout(timeout);
            statusElement.innerHTML = '<span class="text-danger">❌ Ошибка сети при проверке</span>';
        });
});

// Обновление быстрой статистики
function updateQuickStats() {
    fetch('/api/check_data_integrity')
        .then(response => response.json())
        .then(data => {
            if (data.success && data.data) {
                data.data.forEach(row => {
                    switch(row.TableName) {
                        case 'Клиенты':
                            document.getElementById('clientsCount').textContent = row.Count;
                            break;
                        case 'Изделия':
                            document.getElementById('productsCount').textContent = row.Count;
                            break;
                        case 'Заказы':
                            document.getElementById('ordersCount').textContent = row.Count;
                            break;
                        case 'Материалы':
                            document.getElementById('materialsCount').textContent = row.Count;
                            break;
                    }
                });
            }
        })
        .catch(error => {
            console.error('Ошибка загрузки статистики:', error);
        });
}

// Диагностические функции
function testConnection() {
    showLoading('Проверка подключения к БД...');

    fetch('/api/debug/connection')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showResults({
                    success: true,
                    data: [{ result: data.message }],
                    columns: ['Результат'],
                    rowcount: 1
                });
            } else {
                showError(data.error);
            }
        })
        .catch(error => {
            showError('Ошибка проверки подключения: ' + error.message);
        });
}

function showTables() {
    fetch('/api/debug/tables')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showResults(data);
            } else {
                showError(data.error);
            }
        })
        .catch(error => {
            showError('Ошибка: ' + error.message);
        });
}

function simpleTest() {
    executeQuery('debug/simple_test');
}

// Примеры предварительно определенных запросов
const queryExamples = {
    // Базовые запросы
    'all_clients': "SELECT * FROM clients ORDER BY full_name LIMIT 15",
    'regular_clients': "SELECT * FROM clients WHERE is_regular = TRUE ORDER BY discount_percent DESC",
    'all_products': `SELECT p.*, pt.name as type_name FROM products p JOIN product_types pt ON p.product_type_id = pt.id ORDER BY p.base_price DESC LIMIT 15`,
    'all_orders': `SELECT o.*, c.full_name, p.weight, p.base_price FROM orders o JOIN clients c ON o.client_id = c.id JOIN products p ON o.product_id = p.id ORDER BY o.order_date DESC LIMIT 15`,
    'all_materials': "SELECT * FROM materials ORDER BY price_per_gram DESC",

    // Аналитические запросы
    'client_statistics': `SELECT
        c.full_name,
        c.is_regular,
        c.discount_percent,
        COUNT(o.id) as total_orders,
        SUM(o.final_price) as total_spent,
        ROUND(AVG(o.final_price), 2) as avg_order_value,
        MAX(o.order_date) as last_order_date
    FROM clients c
    LEFT JOIN orders o ON c.id = o.client_id
    GROUP BY c.id, c.full_name, c.is_regular, c.discount_percent
    ORDER BY total_spent DESC
    LIMIT 15`,

    'top_expensive_products': `SELECT
        p.id,
        p.weight,
        p.base_price,
        pt.name as product_type,
        ROUND(p.base_price / p.weight, 2) as price_per_gram
    FROM products p
    JOIN product_types pt ON p.product_type_id = pt.id
    ORDER BY p.base_price DESC
    LIMIT 10`,

    'most_popular_materials': `SELECT
        m.name as material,
        COUNT(pm.product_id) as used_in_products,
        SUM(pm.material_weight) as total_weight_used,
        ROUND(AVG(m.price_per_gram), 2) as avg_price_per_gram
    FROM materials m
    LEFT JOIN product_materials pm ON m.id = pm.material_id
    GROUP BY m.id, m.name
    ORDER BY used_in_products DESC, total_weight_used DESC
    LIMIT 10`,

    'recent_orders_with_details': `SELECT
        o.id as order_id,
        o.order_date,
        o.final_price,
        c.full_name as client_name,
        c.phone,
        c.discount_percent as client_discount,
        p.weight as product_weight,
        p.base_price as product_base_price,
        pt.name as product_type,
        ROUND((p.base_price - o.final_price) / p.base_price * 100, 2) as discount_applied_percent
    FROM orders o
    JOIN clients c ON o.client_id = c.id
    JOIN products p ON o.product_id = p.id
    JOIN product_types pt ON p.product_type_id = pt.id
    ORDER BY o.order_date DESC, o.id DESC
    LIMIT 15`,

    'material_costs_by_product': `SELECT
        p.id as product_id,
        pt.name as product_type,
        p.weight,
        p.base_price,
        GROUP_CONCAT(CONCAT(m.name, ' (', pm.material_weight, 'г)') SEPARATOR ', ') as materials_used,
        ROUND(SUM(pm.material_weight * m.price_per_gram), 2) as total_material_cost,
        ROUND(p.base_price - SUM(pm.material_weight * m.price_per_gram), 2) as profit_margin,
        ROUND((p.base_price - SUM(pm.material_weight * m.price_per_gram)) / p.base_price * 100, 2) as profit_margin_percent
    FROM products p
    JOIN product_types pt ON p.product_type_id = pt.id
    JOIN product_materials pm ON p.id = pm.product_id
    JOIN materials m ON pm.material_id = m.id
    GROUP BY p.id, pt.name, p.weight, p.base_price
    HAVING total_material_cost > 0
    ORDER BY profit_margin_percent DESC
    LIMIT 15`,

    'monthly_sales_report': `SELECT
        DATE_FORMAT(o.order_date, '%Y-%m') as month,
        COUNT(DISTINCT o.client_id) as unique_clients,
        COUNT(o.id) as total_orders,
        SUM(o.final_price) as total_revenue,
        ROUND(AVG(o.final_price), 2) as avg_order_value,
        MIN(o.final_price) as min_order_value,
        MAX(o.final_price) as max_order_value
    FROM orders o
    WHERE o.order_date >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)
    GROUP BY DATE_FORMAT(o.order_date, '%Y-%m')
    ORDER BY month DESC`,

    'best_selling_products': `SELECT
        p.id,
        pt.name as product_type,
        p.weight,
        p.base_price,
        COUNT(o.id) as times_ordered,
        SUM(o.final_price) as total_revenue
    FROM products p
    JOIN product_types pt ON p.product_type_id = pt.id
    LEFT JOIN orders o ON p.id = o.product_id
    GROUP BY p.id, pt.name, p.weight, p.base_price
    ORDER BY times_ordered DESC, total_revenue DESC
    LIMIT 10`,

    'regular_clients_analysis': `SELECT
        CASE
            WHEN c.is_regular THEN 'Постоянные клиенты'
            ELSE 'Новые клиенты'
        END as client_type,
        COUNT(DISTINCT c.id) as client_count,
        COUNT(o.id) as total_orders,
        SUM(o.final_price) as total_revenue,
        ROUND(AVG(o.final_price), 2) as avg_order_value,
        ROUND(SUM(o.final_price) / COUNT(DISTINCT c.id), 2) as revenue_per_client
    FROM clients c
    LEFT JOIN orders o ON c.id = o.client_id
    GROUP BY c.is_regular
    ORDER BY total_revenue DESC`,

    'product_inventory_value': `SELECT
        pt.name as product_type,
        COUNT(p.id) as product_count,
        SUM(p.weight) as total_weight,
        SUM(p.base_price) as total_base_value,
        ROUND(AVG(p.base_price), 2) as avg_product_price
    FROM products p
    JOIN product_types pt ON p.product_type_id = pt.id
    WHERE p.id NOT IN (SELECT DISTINCT product_id FROM orders WHERE order_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY))
    GROUP BY pt.id, pt.name
    ORDER BY total_base_value DESC`,

    // Дополнительные запросы
    'products_by_type': `SELECT
        pt.name as product_type,
        COUNT(p.id) as count_products,
        AVG(p.weight) as avg_weight,
        AVG(p.base_price) as avg_price,
        SUM(p.base_price) as total_value
    FROM product_types pt
    LEFT JOIN products p ON pt.id = p.product_type_id
    GROUP BY pt.id, pt.name
    ORDER BY total_value DESC`,

    'material_usage': `SELECT
        m.name as material,
        m.price_per_gram,
        SUM(pm.material_weight) as total_weight_used,
        ROUND(SUM(pm.material_weight * m.price_per_gram), 2) as total_cost
    FROM product_materials pm
    JOIN materials m ON pm.material_id = m.id
    GROUP BY m.id, m.name, m.price_per_gram
    ORDER BY total_cost DESC`,

    'product_cost_calculation': `SELECT
        p.id,
        pt.name as product_type,
        p.weight,
        p.base_price,
        ROUND(SUM(COALESCE(pm.material_weight * m.price_per_gram, 0)), 2) as material_cost,
        ROUND(p.base_price - SUM(COALESCE(pm.material_weight * m.price_per_gram, 0)), 2) as added_value,
        ROUND((p.base_price - SUM(COALESCE(pm.material_weight * m.price_per_gram, 0))) / p.base_price * 100, 2) as margin_percent
    FROM products p
    JOIN product_types pt ON p.product_type_id = pt.id
    LEFT JOIN product_materials pm ON p.id = pm.product_id
    LEFT JOIN materials m ON pm.material_id = m.id
    GROUP BY p.id, pt.name, p.weight, p.base_price
    HAVING material_cost > 0
    ORDER BY margin_percent DESC`,

    'join_all_tables': `SELECT
        c.full_name as client_name,
        c.phone,
        CASE WHEN c.is_regular THEN 'Постоянный' ELSE 'Новый' END as client_status,
        pt.name as product_type,
        p.weight,
        p.base_price as base_product_price,
        o.final_price as final_order_price,
        o.order_date,
        m.name as material_name,
        pm.material_weight,
        ROUND(pm.material_weight * m.price_per_gram, 2) as material_cost
    FROM orders o
    JOIN clients c ON o.client_id = c.id
    JOIN products p ON o.product_id = p.id
    JOIN product_types pt ON p.product_type_id = pt.id
    LEFT JOIN product_materials pm ON p.id = pm.product_id
    LEFT JOIN materials m ON pm.material_id = m.id
    ORDER BY o.order_date DESC
    LIMIT 20`
};

// Переопределяем executeQuery для использования наших примеров
const originalExecuteQuery = executeQuery;
executeQuery = function(queryType) {
    if (queryExamples[queryType]) {
        showLoading(`Выполнение запроса: ${queryType}...`);

        fetch('/api/query', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ sql: queryExamples[queryType] })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showResults(data);
            } else {
                showError(data.error || 'Неизвестная ошибка');
            }
        })
        .catch(error => {
            showError('Ошибка сети: ' + error.message);
        });
    } else {
        // Если нет в примерах, используем стандартный endpoint
        fetch(`/api/${queryType}`)
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showResults(data);
                } else {
                    showError(data.error || 'Неизвестная ошибка');
                }
            })
            .catch(error => {
                showError('Ошибка сети: ' + error.message);
            });
    }
};