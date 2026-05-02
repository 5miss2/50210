from flask import Blueprint, render_template
from flask_login import login_required, current_user
from models import JewelryItem, Inventory, Sale, Exchange, GoldPrice, Customer
from datetime import date, timedelta
from sqlalchemy import func

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
@login_required
def index():
    today = date.today()
    
    total_items = JewelryItem.query.count()
    available_items = JewelryItem.query.filter_by(status='available').count()
    sold_items = JewelryItem.query.filter_by(status='sold').count()
    
    today_sales = Sale.query.filter(
        func.date(Sale.sale_date) == today
    ).count()
    
    today_revenue = Sale.query.filter(
        func.date(Sale.sale_date) == today
    ).with_entities(func.sum(Sale.actual_amount)).scalar() or 0
    
    today_exchanges = Exchange.query.filter(
        func.date(Exchange.exchange_date) == today
    ).count()
    
    low_stock_items = Inventory.query.filter(
        Inventory.available_quantity <= Inventory.min_stock,
        Inventory.is_low_stock == True
    ).count()
    
    recent_sales = Sale.query.order_by(Sale.sale_date.desc()).limit(10).all()
    
    latest_gold_price = GoldPrice.query.order_by(GoldPrice.price_date.desc()).first()
    
    context = {
        'total_items': total_items,
        'available_items': available_items,
        'sold_items': sold_items,
        'today_sales': today_sales,
        'today_revenue': today_revenue,
        'today_exchanges': today_exchanges,
        'low_stock_items': low_stock_items,
        'recent_sales': recent_sales,
        'latest_gold_price': latest_gold_price,
    }
    
    return render_template('main/dashboard.html', **context)

@main_bp.route('/dashboard')
@login_required
def dashboard():
    return index()
