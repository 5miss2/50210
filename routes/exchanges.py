from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import Exchange, ExchangeItem, OldGoldItem, JewelryItem, Inventory, Customer, GoldPrice, db
from datetime import datetime, date
from sqlalchemy import func

exchanges_bp = Blueprint('exchanges', __name__)

def generate_exchange_no():
    today = date.today().strftime('%Y%m%d')
    count = Exchange.query.filter(
        func.date(Exchange.exchange_date) == date.today()
    ).count() + 1
    return f'E{today}{count:04d}'

@exchanges_bp.route('/')
@login_required
def list():
    exchanges = Exchange.query.order_by(Exchange.exchange_date.desc()).all()
    return render_template('exchanges/list.html', exchanges=exchanges)

@exchanges_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        try:
            exchange_no = generate_exchange_no()
            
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
            
            old_gold_weight = request.form.get('old_gold_weight', 0, type=float)
            old_gold_purity = request.form.get('old_gold_purity', '999')
            exchange_fee = request.form.get('exchange_fee', 0, type=float)
            
            old_gold_value = old_gold_weight * gold_price * 0.95
            
            exchange = Exchange(
                exchange_no=exchange_no,
                customer_id=customer_id,
                customer_name=customer_name,
                customer_phone=customer_phone,
                old_gold_weight=old_gold_weight,
                old_gold_purity=old_gold_purity,
                old_gold_value=old_gold_value,
                new_items_value=request.form.get('new_items_value', 0, type=float),
                difference_amount=request.form.get('difference_amount', 0, type=float),
                gold_price_at_exchange=gold_price,
                exchange_fee=exchange_fee,
                remarks=request.form.get('remarks', '').strip(),
                exchange_date=datetime.now(),
                created_by=current_user.id
            )
            
            db.session.add(exchange)
            db.session.flush()
            
            old_item_descriptions = request.form.getlist('old_item_descriptions[]')
            old_item_weights = request.form.getlist('old_item_weights[]')
            old_item_purities = request.form.getlist('old_item_purities[]')
            old_item_values = request.form.getlist('old_item_values[]')
            
            for i, desc in enumerate(old_item_descriptions):
                if desc and i < len(old_item_weights):
                    old_item = OldGoldItem(
                        exchange_id=exchange.id,
                        description=desc,
                        weight=float(old_item_weights[i]) if i < len(old_item_weights) else 0,
                        purity=old_item_purities[i] if i < len(old_item_purities) else '999',
                        estimated_value=float(old_item_values[i]) if i < len(old_item_values) else 0
                    )
                    db.session.add(old_item)
            
            new_item_ids = request.form.getlist('new_item_ids[]')
            new_item_codes = request.form.getlist('new_item_codes[]')
            new_item_names = request.form.getlist('new_item_names[]')
            new_unit_prices = request.form.getlist('new_unit_prices[]')
            new_weights = request.form.getlist('new_weights[]')
            new_gem_weights = request.form.getlist('new_gem_weights[]')
            
            for i, item_id in enumerate(new_item_ids):
                if item_id:
                    item = JewelryItem.query.get(int(item_id))
                    if item and item.status == 'available':
                        exchange_item = ExchangeItem(
                            exchange_id=exchange.id,
                            item_id=int(item_id),
                            item_code=new_item_codes[i] if i < len(new_item_codes) else '',
                            item_name=new_item_names[i] if i < len(new_item_names) else '',
                            quantity=1,
                            unit_price=float(new_unit_prices[i]) if i < len(new_unit_prices) else 0,
                            gold_weight=float(new_weights[i]) if i < len(new_weights) else 0,
                            gemstone_weight=float(new_gem_weights[i]) if i < len(new_gem_weights) else 0
                        )
                        exchange_item.total_price = exchange_item.unit_price
                        db.session.add(exchange_item)
                        
                        item.status = 'sold'
                        
                        inventory = Inventory.query.filter_by(item_id=item.id).first()
                        if inventory:
                            inventory.available_quantity -= 1
                            inventory.is_low_stock = inventory.available_quantity <= inventory.min_stock
            
            if customer and exchange.difference_amount > 0:
                customer.total_consumption += exchange.difference_amount
            
            db.session.commit()
            
            flash(f'置换登记成功！置换单号：{exchange_no}', 'success')
            return redirect(url_for('exchanges.list'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'置换登记失败：{str(e)}', 'danger')
            return redirect(url_for('exchanges.create'))
    
    latest_gold_price = GoldPrice.query.order_by(GoldPrice.price_date.desc()).first()
    next_exchange_no = generate_exchange_no()
    return render_template('exchanges/create.html', 
                         latest_gold_price=latest_gold_price,
                         next_exchange_no=next_exchange_no)

@exchanges_bp.route('/<int:exchange_id>')
@login_required
def detail(exchange_id):
    exchange = Exchange.query.get_or_404(exchange_id)
    old_items = OldGoldItem.query.filter_by(exchange_id=exchange_id).all()
    new_items = ExchangeItem.query.filter_by(exchange_id=exchange_id).all()
    return render_template('exchanges/detail.html', 
                         exchange=exchange, 
                         old_items=old_items, 
                         new_items=new_items)
