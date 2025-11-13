from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager
import secrets
from datetime import datetime, timedelta

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    mobile = db.Column(db.String(20))
    city = db.Column(db.String(50))
    state = db.Column(db.String(50))
    country = db.Column(db.String(50), default='Pakistan')
    profession = db.Column(db.String(50))
    expertise_level = db.Column(db.String(20))  # expert, intermediate, beginner
    picture = db.Column(db.String(100))
    role = db.Column(db.String(20), default='User')  # Admin, User, Consultant
    join_date = db.Column(db.DateTime, default=db.func.current_timestamp())
    last_login = db.Column(db.DateTime)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def get_reset_token(self, expires_in=3600):
        """Generate password reset token"""
        token = secrets.token_urlsafe(32)
        reset_token = PasswordResetToken(
            user_id=self.id,
            token=token,
            expires_at=datetime.now() + timedelta(seconds=expires_in)
        )
        db.session.add(reset_token)
        db.session.commit()
        return token
    
    @staticmethod
    def verify_reset_token(token):
        """Verify password reset token"""
        reset_token = PasswordResetToken.query.filter_by(token=token, used=False).first()
        if reset_token and reset_token.expires_at > datetime.now():
            return User.query.get(reset_token.user_id)
        return None

    def __repr__(self):
        return f'<User {self.name}>'

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    parent_id = db.Column(db.Integer, db.ForeignKey('category.id'))
    subcategories = db.relationship('Category', backref=db.backref('parent', remote_side=[id]))
    
    def __repr__(self):
        return f'<Category {self.name}>'

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    is_flagged = db.Column(db.Boolean, default=False)
    flag_count = db.Column(db.Integer, default=0)
    is_hidden = db.Column(db.Boolean, default=False)  # Admin can hide without deleting
    like_count = db.Column(db.Integer, default=0)
    
    author = db.relationship('User', backref=db.backref('posts', lazy=True))
    category = db.relationship('Category', backref=db.backref('posts', lazy=True))
    
    def get_like_count(self):
        return PostLike.query.filter_by(post_id=self.id).count()
    
    def is_liked_by(self, user_id):
        return PostLike.query.filter_by(post_id=self.id, user_id=user_id).first() is not None

    def __repr__(self):
        return f'<Post {self.title}>'

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    is_flagged = db.Column(db.Boolean, default=False)
    flag_count = db.Column(db.Integer, default=0)
    is_hidden = db.Column(db.Boolean, default=False)
    
    author = db.relationship('User', backref=db.backref('comments', lazy=True))
    post = db.relationship('Post', backref=db.backref('comments', lazy=True))

    def __repr__(self):
        return f'<Comment {self.id}>'

class Blog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    category = db.Column(db.String(50))
    media_url = db.Column(db.String(200))  # For images, videos, docs
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    approved = db.Column(db.Boolean, default=False)
    is_flagged = db.Column(db.Boolean, default=False)
    flag_count = db.Column(db.Integer, default=0)
    is_hidden = db.Column(db.Boolean, default=False)
    
    author = db.relationship('User', backref=db.backref('blogs', lazy=True))

    def __repr__(self):
        return f'<Blog {self.title}>'

class Consultant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    category = db.Column(db.String(50))
    expertise = db.Column(db.String(100))
    contact_info = db.Column(db.String(200))
    approved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    
    user = db.relationship('User', backref=db.backref('consultant_profile', uselist=False))

    def __repr__(self):
        return f'<Consultant {self.user.name}>'

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text)
    image_url = db.Column(db.String(200))
    category = db.Column(db.String(50))
    quantity = db.Column(db.Integer, default=0)
    farmer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    is_flagged = db.Column(db.Boolean, default=False)
    flag_count = db.Column(db.Integer, default=0)
    is_hidden = db.Column(db.Boolean, default=False)
    
    farmer = db.relationship('User', backref=db.backref('products', lazy=True))

    def __repr__(self):
        return f'<Product {self.name}>'

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='Pending')  # Pending, Confirmed, Shipped, Delivered
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    
    user = db.relationship('User', backref=db.backref('orders', lazy=True))

    def __repr__(self):
        return f'<Order {self.id}>'

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)
    
    order = db.relationship('Order', backref=db.backref('items', lazy=True))
    product = db.relationship('Product')

    def __repr__(self):
        return f'<OrderItem {self.id}>'

class CartItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    
    user = db.relationship('User', backref=db.backref('cart_items', lazy=True))
    product = db.relationship('Product')

    def __repr__(self):
        return f'<CartItem {self.id}>'

class Report(db.Model):
    """Report model for flagging inappropriate content"""
    id = db.Column(db.Integer, primary_key=True)
    reporter_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content_type = db.Column(db.String(20), nullable=False)  # post, comment, blog, product
    content_id = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')  # pending, reviewed, dismissed
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    reviewed_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    reviewed_at = db.Column(db.DateTime)
    
    reporter = db.relationship('User', foreign_keys=[reporter_id], backref=db.backref('reports_made', lazy=True))
    reviewer = db.relationship('User', foreign_keys=[reviewed_by], backref=db.backref('reports_reviewed', lazy=True))

    def __repr__(self):
        return f'<Report {self.id} - {self.content_type}:{self.content_id}>'

class AppointmentRequest(db.Model):
    """Appointment request model for consultant bookings"""
    id = db.Column(db.Integer, primary_key=True)
    consultant_id = db.Column(db.Integer, db.ForeignKey('consultant.id'), nullable=False)
    requester_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # Nullable for non-authenticated users
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    issue_category = db.Column(db.String(50), nullable=False)
    issue_description = db.Column(db.Text, nullable=False)
    preferred_date = db.Column(db.Date)
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected, completed
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    reviewed_at = db.Column(db.DateTime)
    
    consultant = db.relationship('Consultant', backref=db.backref('appointments', lazy=True))
    requester = db.relationship('User', backref=db.backref('appointment_requests', lazy=True))

    def __repr__(self):
        return f'<AppointmentRequest {self.id} - {self.name}>'

class PasswordResetToken(db.Model):
    """Password reset token model"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    token = db.Column(db.String(100), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False)
    used_at = db.Column(db.DateTime)
    
    user = db.relationship('User', backref=db.backref('reset_tokens', lazy=True))
    
    def __repr__(self):
        return f'<PasswordResetToken {self.id} - User:{self.user_id}>'

class PostLike(db.Model):
    """Model to track post likes/upvotes"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    
    user = db.relationship('User', backref=db.backref('post_likes', lazy=True))
    post = db.relationship('Post', backref=db.backref('likes', lazy=True))
    
    # Ensure a user can only like a post once
    __table_args__ = (db.UniqueConstraint('user_id', 'post_id', name='unique_post_like'),)
    
    def __repr__(self):
        return f'<PostLike User:{self.user_id} Post:{self.post_id}>'

class CommentLike(db.Model):
    """Model to track comment likes/upvotes"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    comment_id = db.Column(db.Integer, db.ForeignKey('comment.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    
    user = db.relationship('User', backref=db.backref('comment_likes', lazy=True))
    comment = db.relationship('Comment', backref=db.backref('likes', lazy=True))
    
    # Ensure a user can only like a comment once
    __table_args__ = (db.UniqueConstraint('user_id', 'comment_id', name='unique_comment_like'),)
    
    def __repr__(self):
        return f'<CommentLike User:{self.user_id} Comment:{self.comment_id}>'