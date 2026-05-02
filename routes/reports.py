from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import Sale, SaleItem, Exchange, JewelryItem, Inventory, GoldPrice, Customer, db
from datetime import datetime, date, timedelta
from sqlalchemy import func, and_

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/')
@login_required
def index():
    return render_template('reports/index.html')

@reports_bp.route('/sales')
@login_required
def sales():
    start_date = request.args.get('start_date', type=lambda x: datetime.strptime(x, '%Y-%m-%d').date() if x else None)
    end_date = request.args.get('end_date', type=lambda x: datetime.strptime(x, '%Y-%m-%d').date() if x else None)
    
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()
    
    sales_query = Sale.query.filter(
        and_(
            func.date(Sale.sale_date) >= start_date,
            func.date(Sale.sale_date) <= end_date
        )
    )
    
    total_sales = sales_query.count()
    total_revenue = sales_query.with_entities(func.sum(Sale.actual_amount)).scalar() or 0
    total_discount = sales_query.with_entities(func.sum(Sale.discount_amount)).scalar() or 0
    avg_amount = total_revenue / total_sales if total_sales > 0 else 0
    
    daily_stats = db.session.query(
        func.date(Sale.sale_date).label('sale_date'),
        func.count(Sale.id).label('count'),
        func.sum(Sale.actual_amount).label('revenue')
    ).filter(
        and_(
            func.date(Sale.sale_date) >= start_date,
            func.date(Sale.sale_date) <= end_date
        )
    ).group_by(
        func.date(Sale.sale_date)
    ).order_by(
        func.date(Sale.sale_date).desc()
    ).all()
    
    return render_template('reports/sales.html',
                         start_date=start_date,
                         end_date=end_date,
                         total_sales=total_sales,
                         total_revenue=total_revenue,
                         total_discount=total_discount,
                         avg_amount=avg_amount,
                         daily_stats=daily_stats)

@reports_bp.route('/inventory')
@login_required
def inventory():
    total_items = JewelryItem.query.count()
    available_items = JewelryItem.query.filter_by(status='available').count()
    sold_items = JewelryItem.query.filter_by(status='sold').count()
    
    total_value = db.session.query(
        func.sum(JewelryItem.cost_price)
    ).filter_by(status='available').scalar() or 0
    
    total_suggested_value = db.session.query(
        func.sum(JewelryItem.suggested_price)
    ).filter_by(status='available').scalar() or 0
    
    low_stock_items = Inventory.query.filter(
        Inventory.available_quantity <= Inventory.min_stock
    ).count()
    
    category_stats = db.session.query(
        JewelryItem.category_name,
        func.count(JewelryItem.id).label('count'),
        func.sum(JewelryItem.weight).label('total_weight'),
        func.sum(JewelryItem.cost_price).label('total_cost')
    ).filter_by(
        status='available'
    ).group_by(
        JewelryItem.category_name
    ).all()
    
    return render_template('reports/inventory.html',
                         total_items=total_items,
                         available_items=available_items,
                         sold_items=sold_items,
                         total_value=total_value,
                         total_suggested_value=total_suggested_value,
                         low_stock_items=low_stock_items,
                         category_stats=category_stats)

@reports_bp.route('/exchanges')
@login_required
def exchanges():
    start_date = request.args.get('start_date', type=lambda x: datetime.strptime(x, '%Y-%m-%d').date() if x else None)
    end_date = request.args.get('end_date', type=lambda x: datetime.strptime(x, '%Y-%m-%d').date() if x else None)
    
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()
    
    exchanges_query = Exchange.query.filter(
        and_(
            func.date(Exchange.exchange_date) >= start_date,
            func.date(Exchange.exchange_date) <= end_date
        )
    )
    
    total_exchanges = exchanges_query.count()
    total_old_gold_weight = exchanges_query.with_entities(func.sum(Exchange.old_gold_weight)).scalar() or 0
    total_old_gold_value = exchanges_query.with_entities(func.sum(Exchange.old_gold_value)).scalar() or 0
    total_new_items_value = exchanges_query.with_entities(func.sum(Exchange.new_items_value)).scalar() or 0
    total_difference = exchanges_query.with_entities(func.sum(Exchange.difference_amount)).scalar() or 0
    total_fee = exchanges_query.with_entities(func.sum(Exchange.exchange_fee)).scalar() or 0
    
    return render_template('reports/exchanges.html',
                         start_date=start_date,
                         end_date=end_date,
                         total_exchanges=total_exchanges,
                         total_old_gold_weight=total_old_gold_weight,
                         total_old_gold_value=total_old_gold_value,
                         total_new_items_value=total_new_items_value,
                         total_difference=total_difference,
                         total_fee=total_fee)

@reports_bp.route('/gold-price')
@login_required
def gold_price():
    start_date = request.args.get('start_date', type=lambda x: datetime.strptime(x, '%Y-%m-%d').date() if x else None)
    end_date = request.args.get('end_date', type=lambda x: datetime.strptime(x, '%Y-%m-%d').date() if x else None)
    
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()
    
    prices = GoldPrice.query.filter(
        and_(
            GoldPrice.price_date >= start_date,
            GoldPrice.price_date <= end_date
        )
    ).order_by(GoldPrice.price_date.desc()).all()
    
    latest = GoldPrice.query.order_by(GoldPrice.price_date.desc()).first()
    
    return render_template('reports/gold_price.html',
                         start_date=start_date,
                         end_date=end_date,
                         prices=prices,
                         latest=latest)
