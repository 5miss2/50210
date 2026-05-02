from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from extensions import db

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    real_name = db.Column(db.String(80))
    role = db.Column(db.String(20), default='staff')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Category(db.Model):
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.String(200))
    parent_id = db.Column(db.Integer, db.ForeignKey('categories.id'))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    children = db.relationship('Category', backref=db.backref('parent', remote_side=[id]))
    items = db.relationship('JewelryItem', backref='category_ref', lazy='dynamic')
    
    def __repr__(self):
        return f'<Category {self.name}>'

class JewelryItem(db.Model):
    __tablename__ = 'jewelry_items'
    
    id = db.Column(db.Integer, primary_key=True)
    item_code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)
    category_name = db.Column(db.String(50))
    material = db.Column(db.String(50))
    purity = db.Column(db.String(20))
    weight = db.Column(db.Float, default=0)
    gemstone = db.Column(db.String(100))
    gemstone_weight = db.Column(db.Float, default=0)
    style = db.Column(db.String(50))
    size = db.Column(db.String(20))
    color = db.Column(db.String(30))
    purchase_price = db.Column(db.Float, default=0)
    cost_price = db.Column(db.Float, default=0)
    suggested_price = db.Column(db.Float, default=0)
    description = db.Column(db.Text)
    image_url = db.Column(db.String(255))
    status = db.Column(db.String(20), default='available')
    location = db.Column(db.String(50))
    supplier = db.Column(db.String(100))
    purchase_date = db.Column(db.Date)
    remarks = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    inventory = db.relationship('Inventory', backref='item', uselist=False)
    sales = db.relationship('SaleItem', backref='item_ref', lazy='dynamic')
    exchanges = db.relationship('ExchangeItem', backref='item_ref', lazy='dynamic')
    
    def __repr__(self):
        return f'<JewelryItem {self.item_code} - {self.name}>'

class Inventory(db.Model):
    __tablename__ = 'inventory'
    
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('jewelry_items.id'), unique=True, nullable=False)
    quantity = db.Column(db.Integer, default=1)
    available_quantity = db.Column(db.Integer, default=1)
    min_stock = db.Column(db.Integer, default=0)
    max_stock = db.Column(db.Integer, default=100)
    last_check_date = db.Column(db.DateTime)
    is_low_stock = db.Column(db.Boolean, default=False)
    location = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Inventory Item ID: {self.item_id}, Qty: {self.available_quantity}>'

class Customer(db.Model):
    __tablename__ = 'customers'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), index=True)
    member_card = db.Column(db.String(50), unique=True)
    gender = db.Column(db.String(10))
    birthday = db.Column(db.Date)
    email = db.Column(db.String(100))
    address = db.Column(db.Text)
    total_consumption = db.Column(db.Float, default=0)
    member_level = db.Column(db.String(20), default='普通')
    remarks = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    sales = db.relationship('Sale', backref='customer_ref', lazy='dynamic')
    exchanges = db.relationship('Exchange', backref='customer_ref', lazy='dynamic')
    
    def __repr__(self):
        return f'<Customer {self.name}>'

class Sale(db.Model):
    __tablename__ = 'sales'
    
    id = db.Column(db.Integer, primary_key=True)
    sale_no = db.Column(db.String(20), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'))
    customer_name = db.Column(db.String(100))
    customer_phone = db.Column(db.String(20))
    total_amount = db.Column(db.Float, default=0)
    discount_amount = db.Column(db.Float, default=0)
    actual_amount = db.Column(db.Float, default=0)
    payment_method = db.Column(db.String(20))
    gold_price_at_sale = db.Column(db.Float, default=0)
    status = db.Column(db.String(20), default='completed')
    remarks = db.Column(db.Text)
    sale_date = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    items = db.relationship('SaleItem', backref='sale_ref', lazy='dynamic')
    
    def __repr__(self):
        return f'<Sale {self.sale_no}>'

class SaleItem(db.Model):
    __tablename__ = 'sale_items'
    
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey('sales.id'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('jewelry_items.id'), nullable=False)
    item_code = db.Column(db.String(20))
    item_name = db.Column(db.String(100))
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Float, default=0)
    total_price = db.Column(db.Float, default=0)
    discount = db.Column(db.Float, default=0)
    gold_weight = db.Column(db.Float, default=0)
    gemstone_weight = db.Column(db.Float, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Exchange(db.Model):
    __tablename__ = 'exchanges'
    
    id = db.Column(db.Integer, primary_key=True)
    exchange_no = db.Column(db.String(20), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'))
    customer_name = db.Column(db.String(100))
    customer_phone = db.Column(db.String(20))
    old_gold_weight = db.Column(db.Float, default=0)
    old_gold_purity = db.Column(db.String(20))
    old_gold_value = db.Column(db.Float, default=0)
    new_items_value = db.Column(db.Float, default=0)
    difference_amount = db.Column(db.Float, default=0)
    gold_price_at_exchange = db.Column(db.Float, default=0)
    exchange_fee = db.Column(db.Float, default=0)
    status = db.Column(db.String(20), default='completed')
    remarks = db.Column(db.Text)
    exchange_date = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    old_items = db.relationship('OldGoldItem', backref='exchange_ref', lazy='dynamic')
    new_items = db.relationship('ExchangeItem', backref='exchange_ref', lazy='dynamic')
    
    def __repr__(self):
        return f'<Exchange {self.exchange_no}>'

class OldGoldItem(db.Model):
    __tablename__ = 'old_gold_items'
    
    id = db.Column(db.Integer, primary_key=True)
    exchange_id = db.Column(db.Integer, db.ForeignKey('exchanges.id'), nullable=False)
    description = db.Column(db.String(200))
    weight = db.Column(db.Float, default=0)
    purity = db.Column(db.String(20))
    estimated_value = db.Column(db.Float, default=0)
    remarks = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class ExchangeItem(db.Model):
    __tablename__ = 'exchange_items'
    
    id = db.Column(db.Integer, primary_key=True)
    exchange_id = db.Column(db.Integer, db.ForeignKey('exchanges.id'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('jewelry_items.id'), nullable=False)
    item_code = db.Column(db.String(20))
    item_name = db.Column(db.String(100))
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Float, default=0)
    total_price = db.Column(db.Float, default=0)
    gold_weight = db.Column(db.Float, default=0)
    gemstone_weight = db.Column(db.Float, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class GoldPrice(db.Model):
    __tablename__ = 'gold_prices'
    
    id = db.Column(db.Integer, primary_key=True)
    price_date = db.Column(db.Date, nullable=False, index=True)
    gold_999 = db.Column(db.Float, default=0)
    gold_9999 = db.Column(db.Float, default=0)
    gold_au750 = db.Column(db.Float, default=0)
    platinum = db.Column(db.Float, default=0)
    source = db.Column(db.String(50))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<GoldPrice {self.price_date}>'

class StockCheck(db.Model):
    __tablename__ = 'stock_checks'
    
    id = db.Column(db.Integer, primary_key=True)
    check_no = db.Column(db.String(20), unique=True, nullable=False, index=True)
    check_date = db.Column(db.DateTime, default=datetime.utcnow)
    check_type = db.Column(db.String(20), default='full')
    status = db.Column(db.String(20), default='in_progress')
    total_items_count = db.Column(db.Integer, default=0)
    checked_items_count = db.Column(db.Integer, default=0)
    normal_count = db.Column(db.Integer, default=0)
    shortage_count = db.Column(db.Integer, default=0)
    surplus_count = db.Column(db.Integer, default=0)
    remarks = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    completed_at = db.Column(db.DateTime)
    completed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    check_items = db.relationship('StockCheckItem', backref='check_ref', lazy='dynamic')
    
    def __repr__(self):
        return f'<StockCheck {self.check_no}>'

class StockCheckItem(db.Model):
    __tablename__ = 'stock_check_items'
    
    id = db.Column(db.Integer, primary_key=True)
    check_id = db.Column(db.Integer, db.ForeignKey('stock_checks.id'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('jewelry_items.id'), nullable=False)
    item_code = db.Column(db.String(20))
    item_name = db.Column(db.String(100))
    expected_quantity = db.Column(db.Integer, default=0)
    actual_quantity = db.Column(db.Integer, default=0)
    difference = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='pending')
    remarks = db.Column(db.Text)
    checked_at = db.Column(db.DateTime)
    checked_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class OperationLog(db.Model):
    __tablename__ = 'operation_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    username = db.Column(db.String(80))
    module = db.Column(db.String(50))
    action = db.Column(db.String(50))
    target_type = db.Column(db.String(50))
    target_id = db.Column(db.Integer)
    target_name = db.Column(db.String(200))
    description = db.Column(db.Text)
    ip_address = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<OperationLog {self.username} - {self.action}>'
