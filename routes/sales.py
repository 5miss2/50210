from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, request as flask_request
from flask_login import login_required, current_user
from models import Sale, SaleItem, JewelryItem, Inventory, Customer, GoldPrice, OperationLog, User, db
from datetime import datetime, date
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
import re

sales_bp = Blueprint('sales', __name__)

def generate_sale_no():
    today = date.today().strftime('%Y%m%d')
    max_attempts = 10
    
    for attempt in range(max_attempts):
        try:
            count = db.session.query(func.count(Sale.id)).filter(
                func.date(Sale.sale_date) == date.today()
            ).scalar() + 1 + attempt
            
            sale_no = f'S{today}{count:04d}'
            
            existing = db.session.query(Sale.id).filter_by(sale_no=sale_no).first()
            if not existing:
                return sale_no
                
        except Exception as e:
            continue
    
    timestamp = datetime.now().strftime('%H%M%S')
    return f'S{today}{timestamp}'

def log_operation(module, action, target_type, target_id, target_name, description):
    try:
        ip_address = flask_request.remote_addr if flask_request else ''
        log = OperationLog(
            user_id=current_user.id if current_user.is_authenticated else None,
            username=current_user.username if current_user.is_authenticated else '',
            module=module,
            action=action,
            target_type=target_type,
            target_id=target_id,
            target_name=target_name,
            description=description,
            ip_address=ip_address
        )
        db.session.add(log)
    except Exception:
        pass

def validate_phone(phone):
    if not phone:
        return True
    pattern = r'^1[3-9]\d{9}$'
    return bool(re.match(pattern, phone))

def validate_amount(amount):
    if amount is None:
        return True
    try:
        return float(amount) >= 0
    except (ValueError, TypeError):
        return False

def validate_discount(discount):
    if discount is None or discount == '':
        return True
    try:
        d = float(discount)
        return 0 <= d <= 100
    except (ValueError, TypeError):
        return False

@sales_bp.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    search = request.args.get('search', '').strip()
    status = request.args.get('status', '').strip()
    payment_method = request.args.get('payment_method', '').strip()
    start_date = request.args.get('start_date', '').strip()
    end_date = request.args.get('end_date', '').strip()
    
    query = Sale.query
    
    if search:
        query = query.filter(
            db.or_(
                Sale.sale_no.contains(search),
                Sale.customer_name.contains(search),
                Sale.customer_phone.contains(search)
            )
        )
    
    if status:
        query = query.filter_by(status=status)
    
    if payment_method:
        query = query.filter_by(payment_method=payment_method)
    
    if start_date:
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d')
            query = query.filter(Sale.sale_date >= start)
        except ValueError:
            pass
    
    if end_date:
        try:
            end = datetime.strptime(end_date, '%Y-%m-%d')
            end = end.replace(hour=23, minute=59, second=59)
            query = query.filter(Sale.sale_date <= end)
        except ValueError:
            pass
    
    pagination = query.order_by(Sale.sale_date.desc()).paginate(page=page, per_page=per_page, error_out=False)
    sales = pagination.items
    
    return render_template('sales/list.html', 
                          sales=sales, 
                          pagination=pagination,
                          search=search,
                          status=status,
                          payment_method=payment_method,
                          start_date=start_date,
                          end_date=end_date)

@sales_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        try:
            customer_name = request.form.get('customer_name', '').strip()
            customer_phone = request.form.get('customer_phone', '').strip()
            payment_method = request.form.get('payment_method', '').strip()
            
            if customer_phone and not validate_phone(customer_phone):
                flash('请输入正确的手机号码格式', 'danger')
                return redirect(url_for('sales.create'))
            
            total_amount = request.form.get('total_amount', 0, type=float)
            discount_amount = request.form.get('discount_amount', 0, type=float)
            actual_amount = request.form.get('actual_amount', 0, type=float)
            
            if not validate_amount(total_amount) or not validate_amount(discount_amount) or not validate_amount(actual_amount):
                flash('金额不能为负数', 'danger')
                return redirect(url_for('sales.create'))
            
            item_ids = request.form.getlist('item_ids[]')
            if not item_ids or all(not i for i in item_ids):
                flash('请至少选择一个饰品进行销售', 'danger')
                return redirect(url_for('sales.create'))
            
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
            
            sale_no = generate_sale_no()
            
            sale = Sale(
                sale_no=sale_no,
                customer_id=customer_id,
                customer_name=customer_name,
                customer_phone=customer_phone,
                total_amount=total_amount,
                discount_amount=discount_amount,
                actual_amount=actual_amount,
                payment_method=payment_method,
                gold_price_at_sale=gold_price,
                remarks=request.form.get('remarks', '').strip(),
                sale_date=datetime.now(),
                created_by=current_user.id
            )
            
            db.session.add(sale)
            db.session.flush()
            
            item_codes = request.form.getlist('item_codes[]')
            item_names = request.form.getlist('item_names[]')
            unit_prices = request.form.getlist('unit_prices[]')
            discounts = request.form.getlist('discounts[]')
            weights = request.form.getlist('weights[]')
            gem_weights = request.form.getlist('gem_weights[]')
            
            sold_items = []
            for i, item_id in enumerate(item_ids):
                if item_id and item_id.strip():
                    item_id_int = int(item_id)
                    
                    if not validate_discount(discounts[i] if i < len(discounts) else 0):
                        flash(f'第 {i + 1} 件商品折扣率必须在0-100之间', 'danger')
                        db.session.rollback()
                        return redirect(url_for('sales.create'))
                    
                    item = JewelryItem.query.with_for_update().get(item_id_int)
                    
                    if not item:
                        flash(f'ID为 {item_id_int} 的饰品不存在', 'danger')
                        db.session.rollback()
                        return redirect(url_for('sales.create'))
                    
                    if item.status != 'available':
                        flash(f'饰品 {item.item_code} - {item.name} 已售出或不可用', 'danger')
                        db.session.rollback()
                        return redirect(url_for('sales.create'))
                    
                    unit_price = float(unit_prices[i]) if i < len(unit_prices) and unit_prices[i] else 0
                    discount = float(discounts[i]) if i < len(discounts) and discounts[i] else 0
                    gold_weight = float(weights[i]) if i < len(weights) and weights[i] else 0
                    gemstone_weight = float(gem_weights[i]) if i < len(gem_weights) and gem_weights[i] else 0
                    
                    if not validate_amount(unit_price):
                        flash(f'第 {i + 1} 件商品单价不能为负数', 'danger')
                        db.session.rollback()
                        return redirect(url_for('sales.create'))
                    
                    sale_item = SaleItem(
                        sale_id=sale.id,
                        item_id=item_id_int,
                        item_code=item_codes[i] if i < len(item_codes) else item.item_code,
                        item_name=item_names[i] if i < len(item_names) else item.name,
                        quantity=1,
                        unit_price=unit_price,
                        discount=discount,
                        gold_weight=gold_weight,
                        gemstone_weight=gemstone_weight
                    )
                    sale_item.total_price = sale_item.unit_price * sale_item.quantity * (1 - sale_item.discount / 100)
                    db.session.add(sale_item)
                    
                    item.status = 'sold'
                    
                    inventory = Inventory.query.filter_by(item_id=item.id).first()
                    if inventory:
                        if inventory.available_quantity < 1:
                            flash(f'饰品 {item.item_code} - {item.name} 库存不足', 'danger')
                            db.session.rollback()
                            return redirect(url_for('sales.create'))
                        inventory.available_quantity -= 1
                        inventory.is_low_stock = inventory.available_quantity <= inventory.min_stock
                    
                    sold_items.append(f'{item.item_code}({item.name})')
            
            if customer:
                customer.total_consumption += sale.actual_amount
            
            db.session.commit()
            
            sold_items_str = ', '.join(sold_items)
            log_operation(
                module='销售管理',
                action='创建销售单',
                target_type='Sale',
                target_id=sale.id,
                target_name=sale.sale_no,
                description=f'创建销售单 {sale_no}，客户: {customer_name or "散客"}，金额: ¥{actual_amount}，商品: {sold_items_str}'
            )
            
            flash(f'销售登记成功！销售单号：{sale_no}', 'success')
            return redirect(url_for('sales.list'))
            
        except IntegrityError as e:
            db.session.rollback()
            flash('销售单号重复，请重试', 'danger')
            return redirect(url_for('sales.create'))
            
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
    
    creator = None
    if sale.created_by:
        creator = User.query.get(sale.created_by)
    
    return render_template('sales/detail.html', sale=sale, sale_items=sale_items, creator=creator)

@sales_bp.route('/<int:sale_id>/refund', methods=['POST'])
@login_required
def refund(sale_id):
    sale = Sale.query.get_or_404(sale_id)
    
    if sale.status == 'refunded':
        flash('该销售单已退款', 'danger')
        return redirect(url_for('sales.detail', sale_id=sale_id))
    
    try:
        sale_items = SaleItem.query.filter_by(sale_id=sale_id).all()
        
        refunded_items = []
        for sale_item in sale_items:
            item = JewelryItem.query.with_for_update().get(sale_item.item_id)
            if item:
                item.status = 'available'
                refunded_items.append(f'{item.item_code}({item.name})')
                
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
        
        refunded_items_str = ', '.join(refunded_items)
        log_operation(
            module='销售管理',
            action='退款',
            target_type='Sale',
            target_id=sale.id,
            target_name=sale.sale_no,
            description=f'销售单 {sale.sale_no} 已退款，恢复商品: {refunded_items_str}'
        )
        
        flash('退款成功', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'退款失败：{str(e)}', 'danger')
    
    return redirect(url_for('sales.detail', sale_id=sale_id))
