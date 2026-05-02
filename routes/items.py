from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import JewelryItem, Category, Inventory, db
from datetime import datetime
import uuid

items_bp = Blueprint('items', __name__)

def generate_item_code():
    prefix = 'JWL'
    date_part = datetime.now().strftime('%Y%m%d')
    count = JewelryItem.query.count() + 1
    return f"{prefix}{date_part}{count:04d}"

@items_bp.route('/')
@login_required
def list():
    items = JewelryItem.query.order_by(JewelryItem.created_at.desc()).all()
    categories = Category.query.filter_by(is_active=True).all()
    return render_template('items/list.html', items=items, categories=categories)

@items_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        try:
            item_code = generate_item_code()
            
            item = JewelryItem(
                item_code=item_code,
                name=request.form.get('name', '').strip(),
                category_id=request.form.get('category_id', type=int),
                category_name=request.form.get('category_name', ''),
                material=request.form.get('material', '').strip(),
                purity=request.form.get('purity', '').strip(),
                weight=request.form.get('weight', 0, type=float),
                gemstone=request.form.get('gemstone', '').strip(),
                gemstone_weight=request.form.get('gemstone_weight', 0, type=float),
                style=request.form.get('style', '').strip(),
                size=request.form.get('size', '').strip(),
                color=request.form.get('color', '').strip(),
                purchase_price=request.form.get('purchase_price', 0, type=float),
                cost_price=request.form.get('cost_price', 0, type=float),
                suggested_price=request.form.get('suggested_price', 0, type=float),
                description=request.form.get('description', '').strip(),
                location=request.form.get('location', '').strip(),
                supplier=request.form.get('supplier', '').strip(),
                purchase_date=request.form.get('purchase_date', type=lambda x: datetime.strptime(x, '%Y-%m-%d').date() if x else None),
                remarks=request.form.get('remarks', '').strip(),
                created_by=current_user.id
            )
            
            db.session.add(item)
            db.session.flush()
            
            inventory = Inventory(
                item_id=item.id,
                quantity=1,
                available_quantity=1,
                location=item.location,
                min_stock=0,
                max_stock=100
            )
            db.session.add(inventory)
            
            db.session.commit()
            
            flash(f'饰品入库成功！编码：{item_code}', 'success')
            return redirect(url_for('items.list'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'入库失败：{str(e)}', 'danger')
            return redirect(url_for('items.create'))
    
    categories = Category.query.filter_by(is_active=True).all()
    next_code = generate_item_code()
    return render_template('items/create.html', categories=categories, next_code=next_code)

@items_bp.route('/<int:item_id>')
@login_required
def detail(item_id):
    item = JewelryItem.query.get_or_404(item_id)
    inventory = Inventory.query.filter_by(item_id=item_id).first()
    return render_template('items/detail.html', item=item, inventory=inventory)

@items_bp.route('/<int:item_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(item_id):
    item = JewelryItem.query.get_or_404(item_id)
    
    if request.method == 'POST':
        try:
            item.name = request.form.get('name', '').strip()
            item.category_id = request.form.get('category_id', type=int)
            item.category_name = request.form.get('category_name', '')
            item.material = request.form.get('material', '').strip()
            item.purity = request.form.get('purity', '').strip()
            item.weight = request.form.get('weight', 0, type=float)
            item.gemstone = request.form.get('gemstone', '').strip()
            item.gemstone_weight = request.form.get('gemstone_weight', 0, type=float)
            item.style = request.form.get('style', '').strip()
            item.size = request.form.get('size', '').strip()
            item.color = request.form.get('color', '').strip()
            item.purchase_price = request.form.get('purchase_price', 0, type=float)
            item.cost_price = request.form.get('cost_price', 0, type=float)
            item.suggested_price = request.form.get('suggested_price', 0, type=float)
            item.description = request.form.get('description', '').strip()
            item.location = request.form.get('location', '').strip()
            item.supplier = request.form.get('supplier', '').strip()
            item.purchase_date = request.form.get('purchase_date', type=lambda x: datetime.strptime(x, '%Y-%m-%d').date() if x else None)
            item.remarks = request.form.get('remarks', '').strip()
            
            db.session.commit()
            flash('饰品信息更新成功', 'success')
            return redirect(url_for('items.detail', item_id=item.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'更新失败：{str(e)}', 'danger')
            return redirect(url_for('items.edit', item_id=item_id))
    
    categories = Category.query.filter_by(is_active=True).all()
    return render_template('items/edit.html', item=item, categories=categories)

@items_bp.route('/<int:item_id>/delete', methods=['POST'])
@login_required
def delete(item_id):
    item = JewelryItem.query.get_or_404(item_id)
    
    if item.status == 'sold':
        flash('已售出的饰品不能删除', 'danger')
        return redirect(url_for('items.detail', item_id=item_id))
    
    try:
        inventory = Inventory.query.filter_by(item_id=item_id).first()
        if inventory:
            db.session.delete(inventory)
        
        db.session.delete(item)
        db.session.commit()
        flash('饰品删除成功', 'success')
        return redirect(url_for('items.list'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'删除失败：{str(e)}', 'danger')
        return redirect(url_for('items.detail', item_id=item_id))

@items_bp.route('/search')
@login_required
def search():
    query = request.args.get('q', '').strip()
    show_all = request.args.get('all', '').lower() == 'true'
    
    items_query = JewelryItem.query.filter(JewelryItem.status == 'available')
    
    if query:
        items_query = items_query.filter(
            db.or_(
                JewelryItem.item_code.contains(query),
                JewelryItem.name.contains(query),
                JewelryItem.category_name.contains(query)
            )
        )
    elif not show_all:
        return jsonify({'items': []})
    
    items = items_query.order_by(JewelryItem.created_at.desc()).limit(50).all()
    
    results = [{
        'id': item.id,
        'item_code': item.item_code,
        'name': item.name,
        'category_name': item.category_name,
        'weight': item.weight,
        'gemstone_weight': item.gemstone_weight,
        'suggested_price': item.suggested_price,
        'status': item.status
    } for item in items]
    
    return jsonify({'items': results})

@items_bp.route('/api/<string:item_code>')
@login_required
def api_get_item(item_code):
    item = JewelryItem.query.filter_by(item_code=item_code).first()
    if not item:
        return jsonify({'error': '饰品不存在'}), 404
    
    return jsonify({
        'id': item.id,
        'item_code': item.item_code,
        'name': item.name,
        'category_name': item.category_name,
        'material': item.material,
        'purity': item.purity,
        'weight': item.weight,
        'gemstone': item.gemstone,
        'gemstone_weight': item.gemstone_weight,
        'suggested_price': item.suggested_price,
        'status': item.status
    })
