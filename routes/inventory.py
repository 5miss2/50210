from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import Inventory, JewelryItem, db
from datetime import datetime

inventory_bp = Blueprint('inventory', __name__)

@inventory_bp.route('/')
@login_required
def list():
    inventory_list = Inventory.query.order_by(Inventory.updated_at.desc()).all()
    return render_template('inventory/list.html', inventory_list=inventory_list)

@inventory_bp.route('/low-stock')
@login_required
def low_stock():
    low_stock_items = Inventory.query.filter(
        Inventory.available_quantity <= Inventory.min_stock
    ).order_by(Inventory.available_quantity.asc()).all()
    
    return render_template('inventory/low_stock.html', low_stock_items=low_stock_items)

@inventory_bp.route('/<int:item_id>/adjust', methods=['GET', 'POST'])
@login_required
def adjust(item_id):
    inventory = Inventory.query.get_or_404(item_id)
    item = JewelryItem.query.get_or_404(inventory.item_id)
    
    if request.method == 'POST':
        try:
            adjust_type = request.form.get('adjust_type')
            adjust_quantity = request.form.get('adjust_quantity', 0, type=int)
            reason = request.form.get('reason', '').strip()
            
            if adjust_type == 'increase':
                inventory.available_quantity += adjust_quantity
                inventory.quantity += adjust_quantity
            elif adjust_type == 'decrease':
                if inventory.available_quantity < adjust_quantity:
                    flash('库存数量不足', 'danger')
                    return redirect(url_for('inventory.adjust', item_id=item_id))
                inventory.available_quantity -= adjust_quantity
                inventory.quantity -= adjust_quantity
            elif adjust_type == 'set':
                inventory.available_quantity = adjust_quantity
                inventory.quantity = adjust_quantity
            
            inventory.is_low_stock = inventory.available_quantity <= inventory.min_stock
            
            db.session.commit()
            flash('库存调整成功', 'success')
            return redirect(url_for('inventory.list'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'调整失败：{str(e)}', 'danger')
            return redirect(url_for('inventory.adjust', item_id=item_id))
    
    return render_template('inventory/adjust.html', inventory=inventory, item=item)

@inventory_bp.route('/<int:item_id>/update-min-max', methods=['POST'])
@login_required
def update_min_max(item_id):
    inventory = Inventory.query.get_or_404(item_id)
    
    try:
        min_stock = request.form.get('min_stock', 0, type=int)
        max_stock = request.form.get('max_stock', 100, type=int)
        
        inventory.min_stock = min_stock
        inventory.max_stock = max_stock
        inventory.is_low_stock = inventory.available_quantity <= inventory.min_stock
        
        db.session.commit()
        flash('库存上下限更新成功', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'更新失败：{str(e)}', 'danger')
    
    return redirect(url_for('inventory.list'))
