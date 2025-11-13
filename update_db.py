from app import app, db
from models import AppointmentRequest, User, Consultant, PasswordResetToken, PostLike, CommentLike, Post
from sqlalchemy import text

with app.app_context():
    try:
        # Create all tables
        db.create_all()
        print('✓ Database tables created successfully!')
        
        # Add last_login column to existing users table if it doesn't exist
        try:
            with db.engine.connect() as conn:
                # Check if column exists
                result = conn.execute(text(
                    "SELECT COUNT(*) FROM pragma_table_info('user') WHERE name='last_login'"
                ))
                if result.scalar() == 0:
                    conn.execute(text("ALTER TABLE user ADD COLUMN last_login DATETIME"))
                    conn.commit()
                    print('✓ Added last_login column to user table')
                else:
                    print('✓ last_login column already exists')
        except Exception as e:
            print(f'Note: Could not add last_login column: {e}')
        
        # Verify AppointmentRequest table exists
        appointments = AppointmentRequest.query.count()
        print(f'✓ AppointmentRequest table verified. Current count: {appointments}')
        
        # Verify PasswordResetToken table exists
        tokens = PasswordResetToken.query.count()
        print(f'✓ PasswordResetToken table verified. Current count: {tokens}')
        
        # Add like_count column to posts table if it doesn't exist
        try:
            with db.engine.connect() as conn:
                result = conn.execute(text(
                    "SELECT COUNT(*) FROM pragma_table_info('post') WHERE name='like_count'"
                ))
                if result.scalar() == 0:
                    conn.execute(text("ALTER TABLE post ADD COLUMN like_count INTEGER DEFAULT 0"))
                    conn.commit()
                    print('✓ Added like_count column to post table')
                else:
                    print('✓ like_count column already exists in post table')
        except Exception as e:
            print(f'Note: Could not add like_count column: {e}')
        
        # Verify PostLike table exists
        post_likes = PostLike.query.count()
        print(f'✓ PostLike table verified. Current count: {post_likes}')
        
        # Verify CommentLike table exists
        comment_likes = CommentLike.query.count()
        print(f'✓ CommentLike table verified. Current count: {comment_likes}')
        
        # Show consultants count
        consultants = Consultant.query.count()
        print(f'✓ Total consultants in database: {consultants}')
        
        # Show users count
        users = User.query.count()
        print(f'✓ Total users in database: {users}')
        
        print('\n✓ Database update completed successfully!')
        print('\nLike System is ready!')
        print('Password Reset System is ready!')
        
    except Exception as e:
        print(f'✗ Error updating database: {str(e)}')
        import traceback
        traceback.print_exc()
