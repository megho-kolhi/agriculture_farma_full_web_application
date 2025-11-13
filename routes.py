from flask import render_template, request, redirect, url_for, flash, abort, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from app import app, db
from models import User, Category, Post, Comment, Blog, Consultant, Product, CartItem, Report, AppointmentRequest, PasswordResetToken, PostLike, CommentLike
from datetime import datetime
from werkzeug.utils import secure_filename
import os

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        mobile = request.form['mobile']
        city = request.form['city']
        state = request.form['state']
        profession = request.form['profession']
        expertise_level = request.form['expertise_level']
        
        # Check if user already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered. Please login.')
            return redirect(url_for('login'))
        
        # Create new user
        user = User(
            name=name,
            email=email,
            mobile=mobile,
            city=city,
            state=state,
            profession=profession,
            expertise_level=expertise_level
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful. Please login.')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            # Update last login timestamp (with safety check)
            try:
                user.last_login = datetime.now()
                db.session.commit()
            except:
                # If last_login column doesn't exist, just continue
                db.session.rollback()
            
            login_user(user)
            flash(f'Welcome back, {user.name}!', 'success')
            
            # Redirect to next page if specified, otherwise dashboard
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password. Please try again.', 'error')
            return render_template('login.html')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('index'))

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        
        if not email:
            flash('Please enter your email address.', 'error')
            return render_template('forgot_password.html')
        
        user = User.query.filter_by(email=email).first()
        
        if user:
            # Generate reset token
            token = user.get_reset_token(expires_in=3600)  # 1 hour expiry
            
            # In production, send email with reset link
            # For now, show the reset link in flash message
            reset_url = url_for('reset_password', token=token, _external=True)
            flash(f'Password reset link (valid for 1 hour): {reset_url}', 'info')
            print(f"Password reset link for {email}: {reset_url}")
        else:
            # Don't reveal if email exists or not for security
            flash('If an account exists with this email, you will receive a password reset link.', 'info')
        
        return redirect(url_for('login'))
    
    return render_template('forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    user = User.verify_reset_token(token)
    
    if not user:
        flash('Invalid or expired reset link. Please request a new one.', 'error')
        return redirect(url_for('forgot_password'))
    
    if request.method == 'POST':
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if not password or not confirm_password:
            flash('Both password fields are required.', 'error')
            return render_template('reset_password.html', token=token)
        
        if password != confirm_password:
            flash('Passwords do not match. Please try again.', 'error')
            return render_template('reset_password.html', token=token)
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return render_template('reset_password.html', token=token)
        
        # Update password
        user.set_password(password)
        
        # Mark token as used
        reset_token = PasswordResetToken.query.filter_by(token=token).first()
        if reset_token:
            reset_token.used = True
            reset_token.used_at = datetime.now()
        
        db.session.commit()
        
        flash('Your password has been reset successfully! You can now login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('reset_password.html', token=token)

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', user=current_user)

@app.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        current_user.name = request.form['name']
        current_user.mobile = request.form['mobile']
        current_user.city = request.form['city']
        current_user.state = request.form['state']
        current_user.profession = request.form['profession']
        current_user.expertise_level = request.form['expertise_level']
        
        # Handle profile picture upload
        if 'profile_picture' in request.files:
            file = request.files['profile_picture']
            if file and file.filename != '':
                # Ensure the upload directory exists
                upload_folder = os.path.join(app.root_path, 'static', 'uploads', 'profiles')
                os.makedirs(upload_folder, exist_ok=True)
                
                # Generate unique filename
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"{current_user.id}_{timestamp}_{filename}"
                filepath = os.path.join(upload_folder, filename)
                
                # Delete old profile picture if exists
                if current_user.picture:
                    old_file_path = os.path.join(app.root_path, 'static', current_user.picture)
                    if os.path.exists(old_file_path):
                        os.remove(old_file_path)
                
                file.save(filepath)
                current_user.picture = f'uploads/profiles/{filename}'
        
        # Update password if provided
        if request.form.get('password'):
            current_user.set_password(request.form['password'])
        
        db.session.commit()
        flash('Profile updated successfully!')
        return redirect(url_for('dashboard'))
    
    return render_template('edit_profile.html', user=current_user)

# Forum routes
@app.route('/forum')
def forum():
    categories = Category.query.filter_by(parent_id=None).all()
    # Only show posts that are not hidden
    posts = Post.query.filter_by(is_hidden=False).order_by(Post.created_at.desc()).limit(10).all()
    return render_template('forum.html', categories=categories, posts=posts)

@app.route('/forum/category/<int:category_id>')
def forum_category(category_id):
    category = Category.query.get_or_404(category_id)
    posts = Post.query.filter_by(category_id=category_id, is_hidden=False).order_by(Post.created_at.desc()).all()
    return render_template('forum_category.html', category=category, posts=posts)

@app.route('/forum/post/<int:post_id>')
def forum_post(post_id):
    post = Post.query.get_or_404(post_id)
    # Show hidden content only to admins
    if post.is_hidden and (not current_user.is_authenticated or current_user.role != 'Admin'):
        abort(404)
    # Only show comments that are not hidden
    comments = Comment.query.filter_by(post_id=post_id, is_hidden=False).order_by(Comment.created_at.asc()).all()
    return render_template('forum_post.html', post=post, comments=comments)

@app.route('/forum/new_post', methods=['GET', 'POST'])
@login_required
def new_post():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        category_id = request.form['category_id']
        
        post = Post(
            title=title,
            content=content,
            author_id=current_user.id,
            category_id=category_id
        )
        
        db.session.add(post)
        db.session.commit()
        
        flash('Post created successfully')
        return redirect(url_for('forum'))
    
    categories = Category.query.all()
    return render_template('new_post.html', categories=categories)

# Blog routes
@app.route('/blogs')
def blogs():
    blogs = Blog.query.filter_by(approved=True).order_by(Blog.created_at.desc()).all()
    return render_template('blogs.html', blogs=blogs)

@app.route('/blogs/<int:blog_id>')
def blog_detail(blog_id):
    blog = Blog.query.get_or_404(blog_id)
    return render_template('blog_detail.html', blog=blog)

@app.route('/blog/create', methods=['GET', 'POST'])
@login_required
def create_blog():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        category = request.form['category']
        
        blog = Blog(
            title=title,
            content=content,
            author_id=current_user.id,
            category=category,
            approved=False  # Requires admin approval
        )
        
        db.session.add(blog)
        db.session.commit()
        
        flash('Blog post submitted successfully! It will be published after admin approval.')
        return redirect(url_for('dashboard'))
    
    return render_template('create_blog.html')

# Consultant routes
@app.route('/consultants')
def consultants():
    consultants = Consultant.query.filter_by(approved=True).all()
    today = datetime.now().strftime('%Y-%m-%d')
    return render_template('consultants.html', consultants=consultants, today=today)

@app.route('/consultant/register', methods=['GET', 'POST'])
@login_required
def consultant_register():
    # Check if user already has a consultant profile
    existing_consultant = Consultant.query.filter_by(user_id=current_user.id).first()
    if existing_consultant:
        if existing_consultant.approved:
            flash('You are already registered as an approved consultant.')
        else:
            flash('Your consultant application is pending approval.')
        return redirect(url_for('consultants'))
    
    if request.method == 'POST':
        category = request.form['category']
        expertise = request.form['expertise']
        contact_info = request.form['contact_info']
        
        consultant = Consultant(
            user_id=current_user.id,
            category=category,
            expertise=expertise,
            contact_info=contact_info
        )
        
        db.session.add(consultant)
        db.session.commit()
        
        flash('Consultant registration submitted successfully! Waiting for admin approval.')
        return redirect(url_for('dashboard'))
    
    return render_template('consultant_register.html')

@app.route('/consultant/<int:consultant_id>/request_appointment', methods=['POST'])
def request_appointment(consultant_id):
    try:
        consultant = Consultant.query.get_or_404(consultant_id)
        
        # Debug: Print form data
        print("Form data received:", dict(request.form))
        
        # Validate form data
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        issue_category = request.form.get('issue_category', '').strip()
        issue_description = request.form.get('issue_description', '').strip()
        preferred_date_str = request.form.get('preferred_date')
        
        # Validate required fields
        if not all([name, email, phone, issue_category, issue_description]):
            flash('All required fields must be filled out.', 'error')
            return redirect(url_for('consultants'))
        
        # Convert preferred_date to date object if provided
        preferred_date = None
        if preferred_date_str:
            try:
                preferred_date = datetime.strptime(preferred_date_str, '%Y-%m-%d').date()
            except ValueError:
                flash('Invalid date format.', 'warning')
                preferred_date = None
        
        # Create appointment request
        appointment = AppointmentRequest(
            consultant_id=consultant_id,
            requester_id=current_user.id if current_user.is_authenticated else None,
            name=name,
            email=email,
            phone=phone,
            issue_category=issue_category,
            issue_description=issue_description,
            preferred_date=preferred_date
        )
        
        db.session.add(appointment)
        db.session.commit()
        
        print(f"Appointment created successfully with ID: {appointment.id}")
        flash(f'Appointment request submitted successfully! {consultant.user.name} will contact you soon.', 'success')
        return redirect(url_for('consultants'))
        
    except Exception as e:
        db.session.rollback()
        print(f"Error creating appointment: {str(e)}")
        import traceback
        traceback.print_exc()
        flash(f'Error submitting appointment request. Please try again.', 'error')
        return redirect(url_for('consultants'))

# E-commerce routes
@app.route('/marketplace')
def marketplace():
    # Only show products that are not hidden
    products = Product.query.filter_by(is_hidden=False).all()
    return render_template('marketplace.html', products=products)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template('product_detail.html', product=product)

@app.route('/cart')
@login_required
def cart():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    total = sum(item.product.price * item.quantity for item in cart_items)
    return render_template('cart.html', cart_items=cart_items, total=total)

@app.route('/add_to_cart/<int:product_id>')
@login_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    
    # Check if item already in cart
    cart_item = CartItem.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    
    if cart_item:
        cart_item.quantity += 1
    else:
        cart_item = CartItem(
            user_id=current_user.id,
            product_id=product_id,
            quantity=1
        )
        db.session.add(cart_item)
    
    db.session.commit()
    flash(f'{product.name} added to cart')
    return redirect(url_for('marketplace'))

@app.route('/remove_from_cart/<int:cart_item_id>')
@login_required
def remove_from_cart(cart_item_id):
    cart_item = CartItem.query.get_or_404(cart_item_id)
    if cart_item.user_id == current_user.id:
        db.session.delete(cart_item)
        db.session.commit()
        flash('Item removed from cart')
    return redirect(url_for('cart'))

@app.route('/product/create', methods=['GET', 'POST'])
@login_required
def create_product():
    if request.method == 'POST':
        name = request.form['name']
        price = float(request.form['price'])
        description = request.form['description']
        category = request.form['category']
        quantity = int(request.form['quantity'])
        
        # Handle file upload
        image_url = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '':
                # Ensure the upload directory exists
                upload_folder = os.path.join(app.root_path, 'static', 'uploads', 'products')
                os.makedirs(upload_folder, exist_ok=True)
                
                # Save the file with a secure filename
                filename = secure_filename(file.filename)
                # Add timestamp to make filename unique
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
                filename = timestamp + filename
                filepath = os.path.join(upload_folder, filename)
                file.save(filepath)
                
                # Store relative path for URL
                image_url = f'uploads/products/{filename}'
        
        product = Product(
            name=name,
            price=price,
            description=description,
            category=category,
            quantity=quantity,
            farmer_id=current_user.id,
            image_url=image_url
        )
        
        db.session.add(product)
        db.session.commit()
        
        flash(f'Product "{name}" listed successfully!')
        return redirect(url_for('marketplace'))
    
    return render_template('create_product.html', user=current_user)

@app.route('/forum/post/<int:post_id>/comment', methods=['POST'])
@login_required
def add_comment(post_id):
    post = Post.query.get_or_404(post_id)
    content = request.form['content']
    
    comment = Comment(
        content=content,
        author_id=current_user.id,
        post_id=post_id
    )
    
    db.session.add(comment)
    db.session.commit()
    
    flash('Comment posted successfully!')
    return redirect(url_for('forum_post', post_id=post_id))

@app.route('/forum/post/<int:post_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_post(post_id):
    post = Post.query.get_or_404(post_id)
    
    # Check if user is the author
    if post.author_id != current_user.id:
        flash('You can only edit your own posts.')
        return redirect(url_for('forum_post', post_id=post_id))
    
    if request.method == 'POST':
        post.title = request.form['title']
        post.content = request.form['content']
        post.category_id = request.form['category_id']
        
        db.session.commit()
        flash('Post updated successfully!')
        return redirect(url_for('forum_post', post_id=post_id))
    
    categories = Category.query.all()
    return render_template('edit_post.html', post=post, categories=categories)

@app.route('/forum/post/<int:post_id>/delete', methods=['POST'])
@login_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    
    # Check if user is the author
    if post.author_id != current_user.id:
        flash('You can only delete your own posts.')
        return redirect(url_for('forum_post', post_id=post_id))
    
    # Delete all comments first
    Comment.query.filter_by(post_id=post_id).delete()
    
    # Delete the post
    category_id = post.category_id
    db.session.delete(post)
    db.session.commit()
    
    flash('Post deleted successfully.')
    return redirect(url_for('forum_category', category_id=category_id))

@app.route('/forum/post/<int:post_id>/like', methods=['POST'])
@login_required
def like_post(post_id):
    """Like or unlike a post"""
    post = Post.query.get_or_404(post_id)
    existing_like = PostLike.query.filter_by(user_id=current_user.id, post_id=post_id).first()
    
    if existing_like:
        # Unlike the post
        db.session.delete(existing_like)
        post.like_count = max(0, post.like_count - 1)
        db.session.commit()
        return jsonify({
            'success': True,
            'liked': False,
            'like_count': post.get_like_count()
        })
    else:
        # Like the post
        new_like = PostLike(user_id=current_user.id, post_id=post_id)
        db.session.add(new_like)
        post.like_count = post.get_like_count() + 1
        db.session.commit()
        return jsonify({
            'success': True,
            'liked': True,
            'like_count': post.get_like_count()
        })

@app.route('/forum/comment/<int:comment_id>/like', methods=['POST'])
@login_required
def like_comment(comment_id):
    """Like or unlike a comment"""
    comment = Comment.query.get_or_404(comment_id)
    existing_like = CommentLike.query.filter_by(user_id=current_user.id, comment_id=comment_id).first()
    
    if existing_like:
        # Unlike the comment
        db.session.delete(existing_like)
        db.session.commit()
        like_count = CommentLike.query.filter_by(comment_id=comment_id).count()
        return jsonify({
            'success': True,
            'liked': False,
            'like_count': like_count
        })
    else:
        # Like the comment
        new_like = CommentLike(user_id=current_user.id, comment_id=comment_id)
        db.session.add(new_like)
        db.session.commit()
        like_count = CommentLike.query.filter_by(comment_id=comment_id).count()
        return jsonify({
            'success': True,
            'liked': True,
            'like_count': like_count
        })

# Admin routes for managing content
@app.route('/admin/delete_post/<int:post_id>', methods=['POST'])
@login_required
def admin_delete_post(post_id):
    # Check if user is admin
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('forum'))
    
    post = Post.query.get_or_404(post_id)
    post_title = post.title
    
    # Delete all associated comments first
    Comment.query.filter_by(post_id=post_id).delete()
    
    # Delete the post
    db.session.delete(post)
    db.session.commit()
    
    flash(f'Post "{post_title}" and all associated comments deleted successfully.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_comment/<int:comment_id>', methods=['POST'])
@login_required
def admin_delete_comment(comment_id):
    # Check if user is admin
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('forum'))
    
    comment = Comment.query.get_or_404(comment_id)
    db.session.delete(comment)
    db.session.commit()
    
    flash('Comment deleted successfully.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    # Check if user is admin
    if current_user.role != 'Admin':
        flash('You do not have permission to access the admin dashboard.')
        return redirect(url_for('index'))
    
    # Get statistics
    users_count = User.query.count()
    posts_count = Post.query.count()
    comments_count = Comment.query.count()
    products_count = Product.query.count()
    blogs_count = Blog.query.count()
    pending_reports = Report.query.filter_by(status='pending').count()
    flagged_posts = Post.query.filter_by(is_flagged=True).count()
    flagged_comments = Comment.query.filter_by(is_flagged=True).count()
    
    # Get consultants data
    pending_consultants = Consultant.query.filter_by(approved=False).order_by(Consultant.created_at.desc()).all()
    approved_consultants = Consultant.query.filter_by(approved=True).order_by(Consultant.created_at.desc()).all()
    consultants_count = Consultant.query.count()
    pending_consultants_count = Consultant.query.filter_by(approved=False).count()
    
    # Get all users for management
    users = User.query.all()
    
    # Get all posts for moderation (newest first)
    all_posts = Post.query.order_by(Post.created_at.desc()).all()
    
    # Get all categories for filtering
    categories = Category.query.all()
    
    # Get recent comments for moderation
    recent_comments = Comment.query.order_by(Comment.created_at.desc()).limit(20).all()
    
    # Get all blogs for moderation
    all_blogs = Blog.query.order_by(Blog.created_at.desc()).all()
    
    # Get all products for moderation
    all_products = Product.query.order_by(Product.created_at.desc()).all()
    
    # Get flagged content
    flagged_posts_list = Post.query.filter_by(is_flagged=True).order_by(Post.flag_count.desc()).all()
    flagged_comments_list = Comment.query.filter_by(is_flagged=True).order_by(Comment.flag_count.desc()).all()
    flagged_blogs = Blog.query.filter_by(is_flagged=True).order_by(Blog.flag_count.desc()).all()
    flagged_products = Product.query.filter_by(is_flagged=True).order_by(Product.flag_count.desc()).all()
    
    # Get recent reports
    recent_reports = Report.query.filter_by(status='pending').order_by(Report.created_at.desc()).limit(10).all()
    
    return render_template('admin_dashboard.html', 
                         users_count=users_count,
                         posts_count=posts_count,
                         comments_count=comments_count,
                         products_count=products_count,
                         blogs_count=blogs_count,
                         pending_reports=pending_reports,
                         flagged_posts=flagged_posts,
                         flagged_comments=flagged_comments,
                         users=users,
                         all_posts=all_posts,
                         categories=categories,
                         recent_comments=recent_comments,
                         all_blogs=all_blogs,
                         all_products=all_products,
                         flagged_posts_list=flagged_posts_list,
                         flagged_comments_list=flagged_comments_list,
                         flagged_blogs=flagged_blogs,
                         flagged_products=flagged_products,
                         recent_reports=recent_reports,
                         pending_consultants=pending_consultants,
                         approved_consultants=approved_consultants,
                         consultants_count=consultants_count,
                         pending_consultants_count=pending_consultants_count)

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required
def admin_delete_user(user_id):
    # Check if user is admin
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('index'))
    
    user = User.query.get_or_404(user_id)
    
    # Prevent admin from deleting themselves
    if user.id == current_user.id:
        flash('You cannot delete your own account.')
        return redirect(url_for('admin_dashboard'))
    
    # Delete all user's posts, comments, and other related data
    Post.query.filter_by(author_id=user_id).delete()
    Comment.query.filter_by(author_id=user_id).delete()
    Blog.query.filter_by(author_id=user_id).delete()
    Product.query.filter_by(farmer_id=user_id).delete()
    CartItem.query.filter_by(user_id=user_id).delete()
    
    # Delete the user
    db.session.delete(user)
    db.session.commit()
    
    flash('User and all related content deleted successfully.')
    return redirect(url_for('admin_dashboard'))

# Report content routes
@app.route('/report/<string:content_type>/<int:content_id>', methods=['POST'])
@login_required
def report_content(content_type, content_id):
    """Allow users to report inappropriate content"""
    reason = request.form.get('reason')
    description = request.form.get('description', '')
    
    # Validate content type
    if content_type not in ['post', 'comment', 'blog', 'product']:
        flash('Invalid content type')
        return redirect(url_for('index'))
    
    # Check if content exists
    if content_type == 'post':
        content = Post.query.get_or_404(content_id)
    elif content_type == 'comment':
        content = Comment.query.get_or_404(content_id)
    elif content_type == 'blog':
        content = Blog.query.get_or_404(content_id)
    elif content_type == 'product':
        content = Product.query.get_or_404(content_id)
    
    # Create report
    report = Report(
        reporter_id=current_user.id,
        content_type=content_type,
        content_id=content_id,
        reason=reason,
        description=description
    )
    
    # Increment flag count on the content
    if not content.is_flagged:
        content.is_flagged = True
    content.flag_count += 1
    
    db.session.add(report)
    db.session.commit()
    
    flash('Content reported successfully. Our team will review it.')
    return redirect(request.referrer or url_for('index'))

# Admin content moderation routes
@app.route('/admin/hide_post/<int:post_id>', methods=['POST'])
@login_required
def admin_hide_post(post_id):
    """Hide a post without deleting it"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('forum'))
    
    post = Post.query.get_or_404(post_id)
    post.is_hidden = True
    db.session.commit()
    
    flash(f'Post "{post.title}" has been hidden from public view.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/unhide_post/<int:post_id>', methods=['POST'])
@login_required
def admin_unhide_post(post_id):
    """Unhide a previously hidden post"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('forum'))
    
    post = Post.query.get_or_404(post_id)
    post.is_hidden = False
    db.session.commit()
    
    flash(f'Post "{post.title}" is now visible to the public.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/hide_comment/<int:comment_id>', methods=['POST'])
@login_required
def admin_hide_comment(comment_id):
    """Hide a comment without deleting it"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('forum'))
    
    comment = Comment.query.get_or_404(comment_id)
    comment.is_hidden = True
    db.session.commit()
    
    flash('Comment has been hidden from public view.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/unhide_comment/<int:comment_id>', methods=['POST'])
@login_required
def admin_unhide_comment(comment_id):
    """Unhide a previously hidden comment"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('forum'))
    
    comment = Comment.query.get_or_404(comment_id)
    comment.is_hidden = False
    db.session.commit()
    
    flash('Comment is now visible to the public.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_blog/<int:blog_id>', methods=['POST'])
@login_required
def admin_delete_blog(blog_id):
    """Delete a blog post"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('blogs'))
    
    blog = Blog.query.get_or_404(blog_id)
    blog_title = blog.title
    
    db.session.delete(blog)
    db.session.commit()
    
    flash(f'Blog "{blog_title}" deleted successfully.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/hide_blog/<int:blog_id>', methods=['POST'])
@login_required
def admin_hide_blog(blog_id):
    """Hide a blog without deleting it"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('blogs'))
    
    blog = Blog.query.get_or_404(blog_id)
    blog.is_hidden = True
    db.session.commit()
    
    flash(f'Blog "{blog.title}" has been hidden from public view.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/approve_blog/<int:blog_id>', methods=['POST'])
@login_required
def admin_approve_blog(blog_id):
    """Approve a blog for publication"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('blogs'))
    
    blog = Blog.query.get_or_404(blog_id)
    blog.approved = True
    blog.is_hidden = False
    db.session.commit()
    
    flash(f'Blog "{blog.title}" has been approved.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_product/<int:product_id>', methods=['POST'])
@login_required
def admin_delete_product(product_id):
    """Delete a product"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('marketplace'))
    
    product = Product.query.get_or_404(product_id)
    product_name = product.name
    
    # Delete related cart items
    CartItem.query.filter_by(product_id=product_id).delete()
    
    db.session.delete(product)
    db.session.commit()
    
    flash(f'Product "{product_name}" deleted successfully.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/hide_product/<int:product_id>', methods=['POST'])
@login_required
def admin_hide_product(product_id):
    """Hide a product without deleting it"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('marketplace'))
    
    product = Product.query.get_or_404(product_id)
    product.is_hidden = True
    db.session.commit()
    
    flash(f'Product "{product.name}" has been hidden from the marketplace.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/unhide_product/<int:product_id>', methods=['POST'])
@login_required
def admin_unhide_product(product_id):
    """Unhide a product"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('marketplace'))
    
    product = Product.query.get_or_404(product_id)
    product.is_hidden = False
    db.session.commit()
    
    flash(f'Product "{product.name}" is now visible in the marketplace.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reports')
@login_required
def admin_reports():
    """View all reports"""
    if current_user.role != 'Admin':
        flash('You do not have permission to access this page.')
        return redirect(url_for('index'))
    
    # Get pending reports
    pending_reports = Report.query.filter_by(status='pending').order_by(Report.created_at.desc()).all()
    reviewed_reports = Report.query.filter(Report.status.in_(['reviewed', 'dismissed'])).order_by(Report.reviewed_at.desc()).limit(50).all()
    
    return render_template('admin_reports.html', pending_reports=pending_reports, reviewed_reports=reviewed_reports)

@app.route('/admin/review_report/<int:report_id>/<string:action>', methods=['POST'])
@login_required
def admin_review_report(report_id, action):
    """Review a report and take action"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('index'))
    
    report = Report.query.get_or_404(report_id)
    
    if action == 'dismiss':
        report.status = 'dismissed'
    elif action == 'approve':
        report.status = 'reviewed'
    
    report.reviewed_by = current_user.id
    report.reviewed_at = datetime.utcnow()
    
    db.session.commit()
    
    flash(f'Report {report.id} has been {action}ed.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/bulk_action', methods=['POST'])
@login_required
def admin_bulk_action():
    """Perform bulk actions on content"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('index'))
    
    content_type = request.form.get('content_type')
    action = request.form.get('action')
    item_ids = request.form.getlist('item_ids[]')
    
    if not item_ids:
        flash('No items selected.')
        return redirect(url_for('admin_dashboard'))
    
    count = 0
    for item_id in item_ids:
        if content_type == 'post':
            item = Post.query.get(int(item_id))
        elif content_type == 'comment':
            item = Comment.query.get(int(item_id))
        elif content_type == 'blog':
            item = Blog.query.get(int(item_id))
        elif content_type == 'product':
            item = Product.query.get(int(item_id))
        else:
            continue
        
        if item:
            if action == 'delete':
                db.session.delete(item)
            elif action == 'hide':
                item.is_hidden = True
            elif action == 'unhide':
                item.is_hidden = False
            count += 1
    
    db.session.commit()
    flash(f'Bulk action completed on {count} items.')
    return redirect(url_for('admin_dashboard'))

# Admin consultant approval routes
@app.route('/admin/approve_consultant/<int:consultant_id>', methods=['POST'])
@login_required
def admin_approve_consultant(consultant_id):
    """Approve a consultant application"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('index'))
    
    consultant = Consultant.query.get_or_404(consultant_id)
    consultant.approved = True
    db.session.commit()
    
    flash(f'Consultant application for {consultant.user.name} has been approved.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reject_consultant/<int:consultant_id>', methods=['POST'])
@login_required
def admin_reject_consultant(consultant_id):
    """Reject/delete a consultant application"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('index'))
    
    consultant = Consultant.query.get_or_404(consultant_id)
    user_name = consultant.user.name
    
    db.session.delete(consultant)
    db.session.commit()
    
    flash(f'Consultant application for {user_name} has been rejected and removed.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/revoke_consultant/<int:consultant_id>', methods=['POST'])
@login_required
def admin_revoke_consultant(consultant_id):
    """Revoke consultant approval (set approved to False)"""
    if current_user.role != 'Admin':
        flash('You do not have permission to perform this action.')
        return redirect(url_for('index'))
    
    consultant = Consultant.query.get_or_404(consultant_id)
    consultant.approved = False
    db.session.commit()
    
    flash(f'Consultant status revoked for {consultant.user.name}.')
    return redirect(url_for('admin_dashboard'))