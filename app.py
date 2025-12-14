from flask import Flask, render_template, request, jsonify
import pymysql
from datetime import datetime
import time
import json

app = Flask(__name__)
app.secret_key = 'jewelry-master-secret-key-2024'

# Конфигурация базы данных ювелирной мастерской
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'skillyha656',  # Замените на ваш пароль
    'database': 'jewelry_workshop',
    'charset': 'utf8mb4',
    'connect_timeout': 5,
    'read_timeout': 10,
    'write_timeout': 10,
}


def get_conn():
    """Создание подключения к БД"""
    try:
        conn = pymysql.connect(**DB_CONFIG)
        print("✅ Успешное подключение к БД ювелирной мастерской")
        return conn
    except pymysql.OperationalError as e:
        print(f"❌ Ошибка подключения к БД: {e}")
        return None
    except Exception as e:
        print(f"❌ Неизвестная ошибка подключения: {e}")
        return None


def execute_query(sql, params=None, fetch=True, timeout=8):
    """Выполнение SQL запроса"""
    start_time = time.time()

    try:
        conn = get_conn()
        if conn is None:
            return {'success': False, 'error': 'Не удалось подключиться к базе данных'}

        cursor = conn.cursor(pymysql.cursors.DictCursor)

        print(f"🔍 Выполняем запрос: {sql[:100]}...")

        if params:
            cursor.execute(sql, params)
        else:
            cursor.execute(sql)

        if time.time() - start_time > timeout:
            return {'success': False, 'error': f'Запрос превысил время выполнения ({timeout} секунд)'}

        if fetch and sql.strip().upper().startswith('SELECT'):
            result = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            execution_time = round(time.time() - start_time, 2)
            print(f"✅ Запрос выполнен за {execution_time}с, найдено {len(result)} записей")
            return {
                'success': True,
                'data': result,
                'columns': columns,
                'rowcount': len(result),
                'execution_time': execution_time
            }
        else:
            conn.commit()
            execution_time = round(time.time() - start_time, 2)
            print(f"✅ Запрос выполнен за {execution_time}с, затронуто {cursor.rowcount} строк")
            return {
                'success': True,
                'rowcount': cursor.rowcount,
                'execution_time': execution_time
            }

    except pymysql.OperationalError as e:
        error_msg = f"Ошибка базы данных: {str(e)}"
        print(f"❌ {error_msg}")
        return {'success': False, 'error': error_msg}
    except Exception as e:
        error_msg = f"{str(e)}\n\nSQL: {sql}"
        print(f"❌ Ошибка выполнения запроса: {error_msg}")
        return {'success': False, 'error': error_msg}
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()


# 🔧 ДИАГНОСТИЧЕСКИЕ ЭНДПОИНТЫ
@app.route('/api/debug/connection')
def api_debug_connection():
    """Проверка подключения к БД"""
    try:
        conn = get_conn()
        if conn:
            conn.close()
            return jsonify({'success': True, 'message': '✅ Подключение к БД ювелирной мастерской успешно'})
        else:
            return jsonify({'success': False, 'error': '❌ Не удалось подключиться к БД'})
    except Exception as e:
        return jsonify({'success': False, 'error': f'❌ Ошибка: {str(e)}'})


@app.route('/api/debug/tables')
def api_debug_tables():
    """Проверка существования таблиц"""
    sql = "SHOW TABLES;"
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/debug/simple_test')
def api_debug_simple_test():
    """Простой тестовый запрос"""
    sql = "SELECT 'Ювелирная мастерская' as project, 'Шокуева Диана' as author, CURDATE() as date;"
    result = execute_query(sql)
    return jsonify(result)


# 📊 ОСНОВНЫЕ ЭНДПОИНТЫ ПРИЛОЖЕНИЯ
@app.route('/')
def home():
    return render_template('about.html')  # Главная страница - about.html


@app.route('/dashboard')
def index():
    return render_template('index.html')  # Дашборд


# УДАЛЕН МАРШРУТ /about - кнопка убрана из навигации
# @app.route('/about')
# def about():
#     return render_template('about.html')


@app.route('/operations')
def operations():
    return render_template('operations.html')


@app.route('/queries')
def queries():
    return render_template('queries.html')


# API для пользовательских запросов
@app.route('/api/query', methods=['POST'])
def api_query():
    """Выполнение произвольного SQL запроса"""
    data = request.json
    sql = data.get('sql', '').strip()

    if not sql:
        return jsonify({'success': False, 'error': 'Пустой SQL запрос'})

    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/check_connection')
def api_check_connection():
    """Быстрая проверка подключения"""
    try:
        conn = get_conn()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 as test")
            cursor.fetchone()
            cursor.close()
            conn.close()
            return jsonify({'success': True, 'status': 'connected'})
        else:
            return jsonify({'success': False, 'status': 'disconnected'})
    except Exception as e:
        return jsonify({'success': False, 'status': 'error', 'error': str(e)})


@app.route('/api/check_data_integrity')
def api_check_data_integrity():
    """Проверка целостности данных - количество записей в таблицах"""
    sql = """
    SELECT 'Клиенты' as TableName, COUNT(*) as Count FROM clients
    UNION ALL
    SELECT 'Изделия', COUNT(*) FROM products
    UNION ALL
    SELECT 'Заказы', COUNT(*) FROM orders
    UNION ALL
    SELECT 'Материалы', COUNT(*) FROM materials
    UNION ALL
    SELECT 'Типы изделий', COUNT(*) FROM product_types
    UNION ALL
    SELECT 'Материалы изделий', COUNT(*) FROM product_materials;
    """
    result = execute_query(sql)
    return jsonify(result)


# БАЗОВЫЕ API ENDPOINTS
@app.route('/api/all_clients')
def api_all_clients():
    sql = """
    SELECT 
        id,
        full_name,
        phone,
        CASE WHEN is_regular THEN 'Да' ELSE 'Нет' END as is_regular,
        discount_percent
    FROM clients 
    ORDER BY full_name
    LIMIT 20;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/regular_clients')
def api_regular_clients():
    sql = """
    SELECT 
        id,
        full_name,
        phone,
        discount_percent,
        CASE 
            WHEN discount_percent >= 10 THEN 'Высокая'
            WHEN discount_percent >= 5 THEN 'Средняя'
            ELSE 'Базовая'
        END as discount_level
    FROM clients 
    WHERE is_regular = TRUE
    ORDER BY discount_percent DESC;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/all_products')
def api_all_products():
    sql = """
    SELECT 
        p.id,
        p.weight,
        p.base_price,
        pt.name as product_type,
        ROUND(p.base_price / p.weight, 2) as price_per_gram
    FROM products p
    JOIN product_types pt ON p.product_type_id = pt.id
    ORDER BY p.base_price DESC
    LIMIT 15;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/all_orders')
def api_all_orders():
    sql = """
    SELECT 
        o.id,
        c.full_name as client,
        p.weight,
        p.base_price,
        o.final_price,
        o.order_date,
        ROUND((p.base_price - o.final_price) / p.base_price * 100, 2) as discount_percent_applied
    FROM orders o
    JOIN clients c ON o.client_id = c.id
    JOIN products p ON o.product_id = p.id
    ORDER BY o.order_date DESC
    LIMIT 15;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/all_materials')
def api_all_materials():
    sql = """
    SELECT 
        id,
        name,
        price_per_gram,
        CASE 
            WHEN price_per_gram >= 10000 THEN 'Драгоценный'
            WHEN price_per_gram >= 1000 THEN 'Полудрагоценный'
            ELSE 'Основной'
        END as material_class
    FROM materials
    ORDER BY price_per_gram DESC;
    """
    result = execute_query(sql)
    return jsonify(result)


# РАСШИРЕННЫЕ API ENDPOINTS
@app.route('/api/client_statistics')
def api_client_statistics():
    sql = """
    SELECT 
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
    LIMIT 15;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/top_expensive_products')
def api_top_expensive_products():
    sql = """
    SELECT 
        p.id,
        p.weight,
        p.base_price,
        pt.name as product_type,
        ROUND(p.base_price / p.weight, 2) as price_per_gram
    FROM products p
    JOIN product_types pt ON p.product_type_id = pt.id
    ORDER BY p.base_price DESC
    LIMIT 10;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/most_popular_materials')
def api_most_popular_materials():
    sql = """
    SELECT 
        m.name as material,
        COUNT(pm.product_id) as used_in_products,
        SUM(pm.material_weight) as total_weight_used,
        ROUND(AVG(m.price_per_gram), 2) as avg_price_per_gram
    FROM materials m
    LEFT JOIN product_materials pm ON m.id = pm.material_id
    GROUP BY m.id, m.name
    ORDER BY used_in_products DESC, total_weight_used DESC
    LIMIT 10;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/recent_orders_with_details')
def api_recent_orders_with_details():
    sql = """
    SELECT 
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
    LIMIT 15;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/material_costs_by_product')
def api_material_costs_by_product():
    sql = """
    SELECT 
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
    LIMIT 15;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/monthly_sales_report')
def api_monthly_sales_report():
    sql = """
    SELECT 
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
    ORDER BY month DESC;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/best_selling_products')
def api_best_selling_products():
    sql = """
    SELECT 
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
    LIMIT 10;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/regular_clients_analysis')
def api_regular_clients_analysis():
    sql = """
    SELECT 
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
    ORDER BY total_revenue DESC;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/product_inventory_value')
def api_product_inventory_value():
    sql = """
    SELECT 
        pt.name as product_type,
        COUNT(p.id) as product_count,
        SUM(p.weight) as total_weight,
        SUM(p.base_price) as total_base_value,
        ROUND(AVG(p.base_price), 2) as avg_product_price
    FROM products p
    JOIN product_types pt ON p.product_type_id = pt.id
    WHERE p.id NOT IN (SELECT DISTINCT product_id FROM orders WHERE order_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY))
    GROUP BY pt.id, pt.name
    ORDER BY total_base_value DESC;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/products_by_type')
def api_products_by_type():
    sql = """
    SELECT 
        pt.name as product_type,
        COUNT(p.id) as count_products,
        AVG(p.weight) as avg_weight,
        AVG(p.base_price) as avg_price,
        SUM(p.base_price) as total_value
    FROM product_types pt
    LEFT JOIN products p ON pt.id = p.product_type_id
    GROUP BY pt.id, pt.name
    ORDER BY total_value DESC;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/material_usage')
def api_material_usage():
    sql = """
    SELECT 
        m.name as material,
        m.price_per_gram,
        SUM(pm.material_weight) as total_weight_used,
        ROUND(SUM(pm.material_weight * m.price_per_gram), 2) as total_cost
    FROM product_materials pm
    JOIN materials m ON pm.material_id = m.id
    GROUP BY m.id, m.name, m.price_per_gram
    ORDER BY total_cost DESC;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/product_cost_calculation')
def api_product_cost_calculation():
    sql = """
    SELECT 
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
    ORDER BY margin_percent DESC;
    """
    result = execute_query(sql)
    return jsonify(result)


@app.route('/api/join_all_tables')
def api_join_all_tables():
    sql = """
    SELECT 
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
    LIMIT 20;
    """
    result = execute_query(sql)
    return jsonify(result)


if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("💎 ЮВЕЛИРНАЯ МАСТЕРСКАЯ - СИСТЕМА УПРАВЛЕНИЯ БАЗОЙ ДАННЫХ")
    print("=" * 60)
    print("\n🚀 Запуск Flask приложения...")
    print("\n📊 Доступные страницы:")
    print("   http://127.0.0.1:5000/ - Главная страница")
    print("   http://127.0.0.1:5000/dashboard - Дашборд")
    print("   http://127.0.0.1:5000/operations - Операции с данными")
    print("   http://127.0.0.1:5000/queries - Запросы к базе данных")

    print("\n🔧 Диагностические эндпоинты:")
    print("   http://127.0.0.1:5000/api/debug/connection - Проверка подключения")
    print("   http://127.0.0.1:5000/api/debug/tables - Список таблиц")
    print("   http://127.0.0.1:5000/api/debug/simple_test - Простой тест")

    print("\n📋 Доступные запросы:")
    print("   all_clients, regular_clients, all_products, all_orders")
    print("   all_materials, client_statistics, top_expensive_products")
    print("   most_popular_materials, recent_orders_with_details")
    print("   material_costs_by_product, monthly_sales_report")
    print("   best_selling_products, regular_clients_analysis")
    print("   product_inventory_value, products_by_type, material_usage")
    print("   product_cost_calculation, join_all_tables")

    print("\n👤 Автор: Шокуева Диана")
    print("📚 Проект по дисциплине: 'Проектирование и сопровождение баз данных'")
    print("=" * 60 + "\n")

    app.run(debug=True, host='0.0.0.0', port=5000)
