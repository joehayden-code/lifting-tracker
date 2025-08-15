#!/usr/bin/env python3
"""
Database migration script to upgrade existing database to support multi-user functionality.
Run this script if you have an existing database without user support.
"""

import os
import sys
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from models import db, User, Exercise, Routine, Workout
from sqlalchemy import text

def create_app():
    """Create Flask app for migration."""
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'migration-key')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///weightlifting.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    db.init_app(app)
    return app

def backup_database():
    """Create a backup of the current database."""
    db_path = os.environ.get('DATABASE_URL', 'sqlite:///weightlifting.db').replace('sqlite:///', '')
    backup_path = f"{db_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    try:
        import shutil
        shutil.copy2(db_path, backup_path)
        print(f"✅ Database backed up to: {backup_path}")
        return True
    except Exception as e:
        print(f"❌ Failed to backup database: {e}")
        return False

def check_table_exists(table_name):
    """Check if a table exists in the database."""
    try:
        result = db.session.execute(text(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table_name}';"))
        return len(result.fetchall()) > 0
    except Exception:
        return False

def check_column_exists(table_name, column_name):
    """Check if a column exists in a table."""
    try:
        result = db.session.execute(text(f"PRAGMA table_info({table_name});"))
        columns = [row[1] for row in result.fetchall()]
        return column_name in columns
    except Exception:
        return False

def migrate_database():
    """Perform the database migration."""
    print("🔄 Starting database migration...")
    
    # Check if User table exists
    if not check_table_exists('user'):
        print("📝 Creating User table...")
        db.create_all()
    else:
        print("✅ User table already exists")
    
    # Check and add new columns to existing tables
    migrations_needed = []
    
    # Check Exercise table for new columns
    if check_table_exists('exercise'):
        if not check_column_exists('exercise', 'created_by_id'):
            migrations_needed.append("ALTER TABLE exercise ADD COLUMN created_by_id INTEGER;")
        if not check_column_exists('exercise', 'is_public'):
            migrations_needed.append("ALTER TABLE exercise ADD COLUMN is_public BOOLEAN DEFAULT 1;")
    
    # Check Routine table for new columns
    if check_table_exists('routine'):
        if not check_column_exists('routine', 'description'):
            migrations_needed.append("ALTER TABLE routine ADD COLUMN description TEXT;")
        if not check_column_exists('routine', 'created_by_id'):
            migrations_needed.append("ALTER TABLE routine ADD COLUMN created_by_id INTEGER;")
        if not check_column_exists('routine', 'is_public'):
            migrations_needed.append("ALTER TABLE routine ADD COLUMN is_public BOOLEAN DEFAULT 1;")
    
    # Check Workout table for user_id column
    if check_table_exists('workout'):
        if not check_column_exists('workout', 'user_id'):
            migrations_needed.append("ALTER TABLE workout ADD COLUMN user_id INTEGER;")
    
    # Check RoutineExercise table for order_index
    if check_table_exists('routine_exercise'):
        if not check_column_exists('routine_exercise', 'order_index'):
            migrations_needed.append("ALTER TABLE routine_exercise ADD COLUMN order_index INTEGER DEFAULT 0;")
    
    # Execute migrations
    if migrations_needed:
        print(f"📝 Executing {len(migrations_needed)} database migrations...")
        for migration in migrations_needed:
            try:
                db.session.execute(text(migration))
                print(f"  ✅ {migration}")
            except Exception as e:
                print(f"  ❌ Failed: {migration} - {e}")
        
        db.session.commit()
    else:
        print("✅ No database migrations needed")
    
    # Create UserRoutine table if it doesn't exist
    if not check_table_exists('user_routine'):
        print("📝 Creating UserRoutine table...")
        db.create_all()

def create_default_user():
    """Create a default user for existing data."""
    if User.query.count() == 0:
        print("👤 Creating default user...")
        user = User(
            username='admin',
            email='admin@weighttracker.local',
            first_name='Admin',
            last_name='User'
        )
        user.set_password('admin123')
        
        db.session.add(user)
        db.session.commit()
        
        print("✅ Default user created:")
        print("   Username: admin")
        print("   Password: admin123")
        print("   Email: admin@weighttracker.local")
        print("   ⚠️  Please change this password after logging in!")
        
        return user
    else:
        return User.query.first()

def migrate_existing_data():
    """Migrate existing workouts to the default user."""
    default_user = User.query.first()
    if not default_user:
        print("❌ No users found in database")
        return
    
    # Migrate workouts without user_id
    orphaned_workouts = Workout.query.filter_by(user_id=None).all()
    if orphaned_workouts:
        print(f"📝 Migrating {len(orphaned_workouts)} workouts to user: {default_user.username}")
        for workout in orphaned_workouts:
            workout.user_id = default_user.id
        db.session.commit()
        print("✅ Workout migration completed")
    else:
        print("✅ No orphaned workouts found")

def create_default_exercises():
    """Create default exercises if none exist."""
    if Exercise.query.count() == 0:
        print("💪 Creating default exercises...")
        default_exercises = [
            Exercise(name='Push-ups', muscle_group='Chest', is_public=True, description='Basic bodyweight chest exercise'),
            Exercise(name='Pull-ups', muscle_group='Back', is_public=True, description='Upper body pulling exercise'),
            Exercise(name='Squats', muscle_group='Legs', is_public=True, description='Fundamental leg exercise'),
            Exercise(name='Overhead Press', muscle_group='Shoulders', is_public=True, description='Vertical pressing movement'),
            Exercise(name='Deadlifts', muscle_group='Full Body', is_public=True, description='Hip hinge movement pattern'),
            Exercise(name='Bench Press', muscle_group='Chest', is_public=True, description='Horizontal pressing movement'),
            Exercise(name='Rows', muscle_group='Back', is_public=True, description='Horizontal pulling movement'),
            Exercise(name='Planks', muscle_group='Core', is_public=True, description='Isometric core strengthening'),
        ]
        
        for exercise in default_exercises:
            db.session.add(exercise)
        
        db.session.commit()
        print(f"✅ Created {len(default_exercises)} default exercises")

def main():
    """Main migration function."""
    print("🚀 Weight Lifting Tracker - Database Migration")
    print("=" * 50)
    
    app = create_app()
    
    with app.app_context():
        # Check if database exists
        db_path = os.environ.get('DATABASE_URL', 'sqlite:///weightlifting.db').replace('sqlite:///', '')
        if not os.path.exists(db_path):
            print("📂 No existing database found. Creating new database...")
            db.create_all()
            create_default_user()
            create_default_exercises()
            print("✅ New database created successfully!")
            return
        
        # Backup existing database
        if not backup_database():
            response = input("⚠️  Backup failed. Continue anyway? (y/N): ")
            if response.lower() != 'y':
                print("❌ Migration aborted")
                return
        
        try:
            # Perform migration
            migrate_database()
            
            # Create default user if needed
            default_user = create_default_user()
            
            # Migrate existing data
            migrate_existing_data()
            
            # Create default exercises if needed
            create_default_exercises()
            
            print("\n🎉 Migration completed successfully!")
            print("\n📋 Next steps:")
            print("1. Start the application: python app.py")
            print("2. Log in with the default credentials")
            print("3. Change your password in the user settings")
            print("4. Create additional user accounts as needed")
            
        except Exception as e:
            print(f"\n❌ Migration failed: {e}")
            print("🔄 Please restore from backup if needed")
            raise

if __name__ == "__main__":
    main()