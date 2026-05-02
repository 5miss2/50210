from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import login_user, logout_user, login_required, current_user
from datetime import datetime, date
from config import config
from extensions import db, bcrypt, login_manager
import os

def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录以访问此页面'
    
    from models import User
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    from routes.auth import auth_bp
    from routes.main import main_bp
    from routes.items import items_bp
    from routes.inventory import inventory_bp
    from routes.sales import sales_bp
    from routes.exchanges import exchanges_bp
    from routes.gold_prices import gold_prices_bp
    from routes.stock_checks import stock_checks_bp
    from routes.customers import customers_bp
    from routes.reports import reports_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(main_bp)
    app.register_blueprint(items_bp, url_prefix='/items')
    app.register_blueprint(inventory_bp, url_prefix='/inventory')
    app.register_blueprint(sales_bp, url_prefix='/sales')
    app.register_blueprint(exchanges_bp, url_prefix='/exchanges')
    app.register_blueprint(gold_prices_bp, url_prefix='/gold-prices')
    app.register_blueprint(stock_checks_bp, url_prefix='/stock-checks')
    app.register_blueprint(customers_bp, url_prefix='/customers')
    app.register_blueprint(reports_bp, url_prefix='/reports')
    
    @app.context_processor
    def inject_now():
        return {'now': datetime.now(), 'current_user': current_user}
    
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template('errors/500.html'), 500
    
    return app

def init_db():
    app = create_app()
    with app.app_context():
        db.create_all()
        
        from models import User, Category, GoldPrice
        
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                real_name='系统管理员',
                role='admin'
            )
            admin.set_password('admin123')
            db.session.add(admin)
        
        if not Category.query.first():
            categories = [
                Category(name='黄金饰品', code='GOLD', description='黄金首饰类产品'),
                Category(name='铂金饰品', code='PLAT', description='铂金首饰类产品'),
                Category(name='K金饰品', code='K', description='K金首饰类产品'),
                Category(name='银饰品', code='SILVER', description='银首饰类产品'),
                Category(name='钻石饰品', code='DIAMOND', description='钻石镶嵌类产品'),
                Category(name='彩宝饰品', code='GEM', description='彩色宝石镶嵌类产品'),
            ]
            db.session.add_all(categories)
        
        today = date.today()
        if not GoldPrice.query.filter_by(price_date=today).first():
            gold_price = GoldPrice(
                price_date=today,
                gold_999=580.0,
                gold_9999=585.0,
                gold_au750=435.0,
                platinum=320.0,
                source='初始化数据'
            )
            db.session.add(gold_price)
        
        db.session.commit()
        print('数据库初始化完成！')
        print('默认管理员账号: admin / admin123')

if __name__ == '__main__':
    app = create_app('development')
    
    with app.app_context():
        db.create_all()
        
        from models import User, Category, GoldPrice
        
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                real_name='系统管理员',
                role='admin'
            )
            admin.set_password('admin123')
            db.session.add(admin)
        
        if not Category.query.first():
            categories = [
                Category(name='黄金饰品', code='GOLD', description='黄金首饰类产品'),
                Category(name='铂金饰品', code='PLAT', description='铂金首饰类产品'),
                Category(name='K金饰品', code='K', description='K金首饰类产品'),
                Category(name='银饰品', code='SILVER', description='银首饰类产品'),
                Category(name='钻石饰品', code='DIAMOND', description='钻石镶嵌类产品'),
                Category(name='彩宝饰品', code='GEM', description='彩色宝石镶嵌类产品'),
            ]
            db.session.add_all(categories)
        
        today = date.today()
        if not GoldPrice.query.filter_by(price_date=today).first():
            gold_price = GoldPrice(
                price_date=today,
                gold_999=580.0,
                gold_9999=585.0,
                gold_au750=435.0,
                platinum=320.0,
                source='初始化数据'
            )
            db.session.add(gold_price)
        
        db.session.commit()
    
    app.run(debug=True, host='127.0.0.1', port=5001)
