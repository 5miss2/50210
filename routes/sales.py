from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import Sale, SaleItem, JewelryItem, Inventory, Customer, GoldPrice, db
from datetime import datetime, date
from sqlalchemy import func

sales_bp = Blueprint('sales', __name__)

def generate_sale_no():
    today = date.today().strftime('%Y%m%d')
    count = Sale.query.filter(
        func.date(Sale.sale_date) == date.today()
    ).count() + 1
    return f'S{today}{count:04d}'

@sales_bp.route('/')
@login_required
def list():
    sales = Sale.query.order_by(Sale.sale_date.desc()).all()
    return render_template('sales/list.html', sales=sales)

@sales_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        try:
            sale_no = generate_sale_no()
            
            customer_name = request.form.get('customer_name', '').strip()
            customer_phone = request.form.get('customer_phone', '').strip()
            
            customer = None
            customer_id = None
            if customer_phone:
                customer = Customer.query.filter_by(phone=customer_phone).first()
                if not customer and customer_name:
                    customer = Customer(
                        name=customer_name,
                        phone=customer_phone,
                        member_level='普通'
                    )
                    db.session.add(customer)
                    db.session.flush()
                if customer:
                    customer_id = customer.id
            
            latest_gold_price = GoldPrice.query.order_by(GoldPrice.price_date.desc()).first()
            gold_price = latest_gold_price.gold_999 if latest_gold_price else 0
            
            sale = Sale(
                sale_no=sale_no,
                customer_id=customer_id,
                customer_name=customer_name,
                customer_phone=customer_phone,
                total_amount=request.form.get('total_amount', 0, type=float),
                discount_amount=request.form.get('discount_amount', 0, type=float),
                actual_amount=request.form.get('actual_amount', 0, type=float),
                payment_method=request.form.get('payment_method', ''),
                gold_price_at_sale=gold_price,
                remarks=request.form.get('remarks', '').strip(),
                sale_date=datetime.now(),
                created_by=current_user.id
            )
            
            db.session.add(sale)
            db.session.flush()
            
            item_ids = request.form.getlist('item_ids[]')
            item_codes = request.form.getlist('item_codes[]')
            item_names = request.form.getlist('item_names[]')
            unit_prices = request.form.getlist('unit_prices[]')
            discounts = request.form.getlist('discounts[]')
            weights = request.form.getlist('weights[]')
            gem_weights = request.form.getlist('gem_weights[]')
            
            for i, item_id in enumerate(item_ids):
                if item_id:
                    item = JewelryItem.query.get(int(item_id))
                    if item and item.status == 'available':
                        sale_item = SaleItem(
                            sale_id=sale.id,
                            item_id=int(item_id),
                            item_code=item_codes[i] if i < len(item_codes) else '',
                            item_name=item_names[i] if i < len(item_names) else '',
                            quantity=1,
                            unit_price=float(unit_prices[i]) if i < len(unit_prices) else 0,
                            discount=float(discounts[i]) if i < len(discounts) else 0,
                            gold_weight=float(weights[i]) if i < len(weights) else 0,
                            gemstone_weight=float(gem_weights[i]) if i < len(gem_weights) else 0
                        )
                        sale_item.total_price = sale_item.unit_price * sale_item.quantity * (1 - sale_item.discount / 100)
                        db.session.add(sale_item)
                        
                        item.status = 'sold'
                        
                        inventory = Inventory.query.filter_by(item_id=item.id).first()
                        if inventory:
                            inventory.available_quantity -= 1
                            inventory.is_low_stock = inventory.available_quantity <= inventory.min_stock
            
            if customer:
                customer.total_consumption += sale.actual_amount
            
            db.session.commit()
            
            flash(f'销售登记成功！销售单号：{sale_no}', 'success')
            return redirect(url_for('sales.list'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'销售登记失败：{str(e)}', 'danger')
            return redirect(url_for('sales.create'))
    
    latest_gold_price = GoldPrice.query.order_by(GoldPrice.price_date.desc()).first()
    next_sale_no = generate_sale_no()
    return render_template('sales/create.html', 
                         latest_gold_price=latest_gold_price,
                         next_sale_no=next_sale_no)

@sales_bp.route('/<int:sale_id>')
@login_required
def detail(sale_id):
    sale = Sale.query.get_or_404(sale_id)
    sale_items = SaleItem.query.filter_by(sale_id=sale_id).all()
    return render_template('sales/detail.html', sale=sale, sale_items=sale_items)

@sales_bp.route('/<int:sale_id>/refund', methods=['POST'])
@login_required
def refund(sale_id):
    sale = Sale.query.get_or_404(sale_id)
    
    if sale.status == 'refunded':
        flash('该销售单已退款', 'danger')
        return redirect(url_for('sales.detail', sale_id=sale_id))
    
    try:
        sale_items = SaleItem.query.filter_by(sale_id=sale_id).all()
        for sale_item in sale_items:
            item = JewelryItem.query.get(sale_item.item_id)
            if item:
                item.status = 'available'
                
                inventory = Inventory.query.filter_by(item_id=item.id).first()
                if inventory:
                    inventory.available_quantity += 1
                    inventory.is_low_stock = inventory.available_quantity <= inventory.min_stock
        
        sale.status = 'refunded'
        
        if sale.customer_id:
            customer = Customer.query.get(sale.customer_id)
            if customer:
                customer.total_consumption -= sale.actual_amount
                if customer.total_consumption < 0:
                    customer.total_consumption = 0
        
        db.session.commit()
        flash('退款成功', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'退款失败：{str(e)}', 'danger')
    
    return redirect(url_for('sales.detail', sale_id=sale_id))
