from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import Customer, db
from datetime import datetime

customers_bp = Blueprint('customers', __name__)

@customers_bp.route('/')
@login_required
def list():
    customers = Customer.query.order_by(Customer.created_at.desc()).all()
    return render_template('customers/list.html', customers=customers)

@customers_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        try:
            phone = request.form.get('phone', '').strip()
            
            if phone:
                existing = Customer.query.filter_by(phone=phone).first()
                if existing:
                    flash(f'电话号码 {phone} 已存在，请检查', 'warning')
                    return redirect(url_for('customers.create'))
            
            customer = Customer(
                name=request.form.get('name', '').strip(),
                phone=phone,
                member_card=request.form.get('member_card', '').strip(),
                gender=request.form.get('gender', ''),
                birthday=request.form.get('birthday', type=lambda x: datetime.strptime(x, '%Y-%m-%d').date() if x else None),
                email=request.form.get('email', '').strip(),
                address=request.form.get('address', '').strip(),
                member_level=request.form.get('member_level', '普通'),
                remarks=request.form.get('remarks', '').strip()
            )
            
            db.session.add(customer)
            db.session.commit()
            
            flash(f'客户创建成功！客户：{customer.name}', 'success')
            return redirect(url_for('customers.list'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'客户创建失败：{str(e)}', 'danger')
            return redirect(url_for('customers.create'))
    
    return render_template('customers/create.html')

@customers_bp.route('/<int:customer_id>')
@login_required
def detail(customer_id):
    customer = Customer.query.get_or_404(customer_id)
    sales = customer.sales.order_by(lambda x: x.sale_date.desc()).limit(10).all()
    exchanges = customer.exchanges.order_by(lambda x: x.exchange_date.desc()).limit(10).all()
    return render_template('customers/detail.html', 
                         customer=customer, 
                         sales=sales, 
                         exchanges=exchanges)

@customers_bp.route('/<int:customer_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(customer_id):
    customer = Customer.query.get_or_404(customer_id)
    
    if request.method == 'POST':
        try:
            customer.name = request.form.get('name', '').strip()
            customer.member_card = request.form.get('member_card', '').strip()
            customer.gender = request.form.get('gender', '')
            customer.birthday = request.form.get('birthday', type=lambda x: datetime.strptime(x, '%Y-%m-%d').date() if x else None)
            customer.email = request.form.get('email', '').strip()
            customer.address = request.form.get('address', '').strip()
            customer.member_level = request.form.get('member_level', '普通')
            customer.remarks = request.form.get('remarks', '').strip()
            
            phone = request.form.get('phone', '').strip()
            if phone != customer.phone:
                existing = Customer.query.filter_by(phone=phone).first()
                if existing:
                    flash(f'电话号码 {phone} 已被其他客户使用', 'warning')
                    return redirect(url_for('customers.edit', customer_id=customer_id))
                customer.phone = phone
            
            db.session.commit()
            flash('客户信息更新成功', 'success')
            return redirect(url_for('customers.detail', customer_id=customer.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'更新失败：{str(e)}', 'danger')
            return redirect(url_for('customers.edit', customer_id=customer_id))
    
    return render_template('customers/edit.html', customer=customer)

@customers_bp.route('/search')
@login_required
def search():
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({'customers': []})
    
    customers = Customer.query.filter(
        db.or_(
            Customer.name.contains(query),
            Customer.phone.contains(query),
            Customer.member_card.contains(query)
        )
    ).limit(20).all()
    
    results = [{
        'id': customer.id,
        'name': customer.name,
        'phone': customer.phone,
        'member_card': customer.member_card,
        'member_level': customer.member_level,
        'total_consumption': customer.total_consumption
    } for customer in customers]
    
    return jsonify({'customers': results})
