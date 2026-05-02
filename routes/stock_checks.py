from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import StockCheck, StockCheckItem, JewelryItem, Inventory, db
from datetime import datetime, date
from sqlalchemy import func

stock_checks_bp = Blueprint('stock_checks', __name__)

def generate_check_no():
    today = date.today().strftime('%Y%m%d')
    count = StockCheck.query.filter(
        func.date(StockCheck.check_date) == date.today()
    ).count() + 1
    return f'C{today}{count:04d}'

@stock_checks_bp.route('/')
@login_required
def list():
    checks = StockCheck.query.order_by(StockCheck.check_date.desc()).all()
    return render_template('stock_checks/list.html', checks=checks)

@stock_checks_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        try:
            check_no = generate_check_no()
            check_type = request.form.get('check_type', 'full')
            
            check = StockCheck(
                check_no=check_no,
                check_date=datetime.now(),
                check_type=check_type,
                status='in_progress',
                created_by=current_user.id
            )
            
            db.session.add(check)
            db.session.flush()
            
            items_query = JewelryItem.query.filter_by(status='available')
            category_id = request.form.get('category_id', type=int)
            if category_id:
                items_query = items_query.filter_by(category_id=category_id)
            
            items = items_query.all()
            check.total_items_count = len(items)
            check.checked_items_count = 0
            
            for item in items:
                inventory = Inventory.query.filter_by(item_id=item.id).first()
                expected_qty = inventory.available_quantity if inventory else 1
                
                check_item = StockCheckItem(
                    check_id=check.id,
                    item_id=item.id,
                    item_code=item.item_code,
                    item_name=item.name,
                    expected_quantity=expected_qty,
                    actual_quantity=0,
                    difference=0,
                    status='pending'
                )
                db.session.add(check_item)
            
            db.session.commit()
            
            flash(f'盘点单创建成功！盘点单号：{check_no}', 'success')
            return redirect(url_for('stock_checks.detail', check_id=check.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'盘点单创建失败：{str(e)}', 'danger')
            return redirect(url_for('stock_checks.create'))
    
    from models import Category
    categories = Category.query.filter_by(is_active=True).all()
    next_check_no = generate_check_no()
    return render_template('stock_checks/create.html', 
                         categories=categories,
                         next_check_no=next_check_no)

@stock_checks_bp.route('/<int:check_id>')
@login_required
def detail(check_id):
    check = StockCheck.query.get_or_404(check_id)
    check_items = StockCheckItem.query.filter_by(check_id=check_id).order_by(
        StockCheckItem.status.asc(),
        StockCheckItem.id.asc()
    ).all()
    
    return render_template('stock_checks/detail.html', 
                         check=check, 
                         check_items=check_items)

@stock_checks_bp.route('/<int:check_id>/item/<int:item_id>/check', methods=['POST'])
@login_required
def check_item(check_id, item_id):
    check_item = StockCheckItem.query.get_or_404(item_id)
    
    if check_item.check_id != check_id:
        flash('盘点项目不匹配', 'danger')
        return redirect(url_for('stock_checks.detail', check_id=check_id))
    
    try:
        actual_quantity = request.form.get('actual_quantity', 0, type=int)
        remarks = request.form.get('remarks', '').strip()
        
        check_item.actual_quantity = actual_quantity
        check_item.difference = actual_quantity - check_item.expected_quantity
        check_item.remarks = remarks
        check_item.checked_at = datetime.now()
        check_item.checked_by = current_user.id
        
        if check_item.difference == 0:
            check_item.status = 'normal'
        elif check_item.difference < 0:
            check_item.status = 'shortage'
        else:
            check_item.status = 'surplus'
        
        check = StockCheck.query.get(check_id)
        check.checked_items_count = StockCheckItem.query.filter_by(
            check_id=check_id
        ).filter(StockCheckItem.status != 'pending').count()
        
        check.normal_count = StockCheckItem.query.filter_by(
            check_id=check_id, status='normal'
        ).count()
        
        check.shortage_count = StockCheckItem.query.filter_by(
            check_id=check_id, status='shortage'
        ).count()
        
        check.surplus_count = StockCheckItem.query.filter_by(
            check_id=check_id, status='surplus'
        ).count()
        
        db.session.commit()
        flash('盘点项目更新成功', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'更新失败：{str(e)}', 'danger')
    
    return redirect(url_for('stock_checks.detail', check_id=check_id))

@stock_checks_bp.route('/<int:check_id>/complete', methods=['POST'])
@login_required
def complete(check_id):
    check = StockCheck.query.get_or_404(check_id)
    
    if check.status == 'completed':
        flash('该盘点单已完成', 'warning')
        return redirect(url_for('stock_checks.detail', check_id=check_id))
    
    pending_items = StockCheckItem.query.filter_by(
        check_id=check_id, status='pending'
    ).count()
    
    if pending_items > 0:
        flash(f'还有 {pending_items} 个项目未盘点，无法完成', 'danger')
        return redirect(url_for('stock_checks.detail', check_id=check_id))
    
    try:
        check.status = 'completed'
        check.completed_at = datetime.now()
        check.completed_by = current_user.id
        
        db.session.commit()
        flash('盘点完成！', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'完成盘点失败：{str(e)}', 'danger')
    
    return redirect(url_for('stock_checks.detail', check_id=check_id))
