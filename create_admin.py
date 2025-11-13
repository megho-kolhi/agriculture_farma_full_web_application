from app import app, db
from models import User, Category

# Create tables and add initial data
with app.app_context():
    # Drop all tables and recreate
    db.drop_all()
    db.create_all()
    
    # Create an admin user
    admin = User(
        name='Admin User',
        email='admin@sindhjokhetinet.com',
        mobile='03001234567',
        city='Karachi',
        state='Sindh',
        profession='Administrator',
        expertise_level='expert',
        role='Admin'
    )
    admin.set_password('admin123')
    
    # Create a regular user for testing
    user = User(
        name='Test User',
        email='user@test.com',
        mobile='03009876543',
        city='Lahore',
        state='Punjab',
        profession='Farmer',
        expertise_level='intermediate',
        role='User'
    )
    user.set_password('user123')
    
    # Add some forum categories
    categories = [
        Category(name='General Discussion', description='General farming topics'),
        Category(name='Crop Management', description='Discuss crop cultivation'),
        Category(name='Livestock', description='Animal husbandry discussions'),
        Category(name='Equipment', description='Agricultural equipment and tools'),
        Category(name='Market Prices', description='Discuss market trends and prices')
    ]
    
    db.session.add(admin)
    db.session.add(user)
    for cat in categories:
        db.session.add(cat)
    
    db.session.commit()
    
    print("✓ Database created successfully!")
    print("\n=== Login Credentials ===")
    print("Admin Login:")
    print("  Email: admin@sindhjokhetinet.com")
    print("  Password: admin123")
    print("\nUser Login:")
    print("  Email: user@test.com")
    print("  Password: user123")
    print("========================\n")
