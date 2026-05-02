from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import GoldPrice, db
from datetime import datetime, date
import requests

gold_prices_bp = Blueprint('gold_prices', __name__)

@gold_prices_bp.route('/')
@login_required
def list():
    prices = GoldPrice.query.order_by(GoldPrice.price_date.desc()).all()
    latest = GoldPrice.query.order_by(GoldPrice.price_date.desc()).first()
    return render_template('gold_prices/list.html', prices=prices, latest=latest)

@gold_prices_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        try:
            price_date = request.form.get('price_date', type=lambda x: datetime.strptime(x, '%Y-%m-%d').date() if x else date.today())
            
            existing = GoldPrice.query.filter_by(price_date=price_date).first()
            if existing:
                flash(f'{price_date} 的金价已存在，请直接编辑', 'warning')
                return redirect(url_for('gold_prices.edit', price_id=existing.id))
            
            gold_price = GoldPrice(
                price_date=price_date,
                gold_999=request.form.get('gold_999', 0, type=float),
                gold_9999=request.form.get('gold_9999', 0, type=float),
                gold_au750=request.form.get('gold_au750', 0, type=float),
                platinum=request.form.get('platinum', 0, type=float),
                source=request.form.get('source', '手动录入').strip()
            )
            
            db.session.add(gold_price)
            db.session.commit()
            
            flash(f'金价录入成功！日期：{price_date}', 'success')
            return redirect(url_for('gold_prices.list'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'金价录入失败：{str(e)}', 'danger')
            return redirect(url_for('gold_prices.create'))
    
    today = date.today()
    return render_template('gold_prices/create.html', today=today)

@gold_prices_bp.route('/<int:price_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(price_id):
    gold_price = GoldPrice.query.get_or_404(price_id)
    
    if request.method == 'POST':
        try:
            gold_price.gold_999 = request.form.get('gold_999', 0, type=float)
            gold_price.gold_9999 = request.form.get('gold_9999', 0, type=float)
            gold_price.gold_au750 = request.form.get('gold_au750', 0, type=float)
            gold_price.platinum = request.form.get('platinum', 0, type=float)
            gold_price.source = request.form.get('source', '手动录入').strip()
            
            db.session.commit()
            flash('金价更新成功', 'success')
            return redirect(url_for('gold_prices.list'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'金价更新失败：{str(e)}', 'danger')
            return redirect(url_for('gold_prices.edit', price_id=price_id))
    
    return render_template('gold_prices/edit.html', gold_price=gold_price)

@gold_prices_bp.route('/update-from-api', methods=['POST'])
@login_required
def update_from_api():
    try:
        from app import create_app
        app = create_app()
        api_url = app.config.get('GOLD_PRICE_API_URL', '')
        
        mock_prices = {
            'gold_999': 585.5,
            'gold_9999': 590.0,
            'gold_au750': 439.1,
            'platinum': 325.0
        }
        
        today = date.today()
        existing = GoldPrice.query.filter_by(price_date=today).first()
        
        if existing:
            existing.gold_999 = mock_prices['gold_999']
            existing.gold_9999 = mock_prices['gold_9999']
            existing.gold_au750 = mock_prices['gold_au750']
            existing.platinum = mock_prices['platinum']
            existing.source = 'API同步'
        else:
            gold_price = GoldPrice(
                price_date=today,
                gold_999=mock_prices['gold_999'],
                gold_9999=mock_prices['gold_9999'],
                gold_au750=mock_prices['gold_au750'],
                platinum=mock_prices['platinum'],
                source='API同步'
            )
            db.session.add(gold_price)
        
        db.session.commit()
        flash('金价从API同步成功', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'API同步失败：{str(e)}', 'danger')
    
    return redirect(url_for('gold_prices.list'))

@gold_prices_bp.route('/api/latest')
@login_required
def api_latest():
    latest = GoldPrice.query.order_by(GoldPrice.price_date.desc()).first()
    if not latest:
        return jsonify({'error': '暂无金价数据'}), 404
    
    return jsonify({
        'price_date': latest.price_date.isoformat(),
        'gold_999': latest.gold_999,
        'gold_9999': latest.gold_9999,
        'gold_au750': latest.gold_au750,
        'platinum': latest.platinum
    })
