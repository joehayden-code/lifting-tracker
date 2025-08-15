from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

# Create db instance that will be initialized by the main app
db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    first_name = db.Column(db.String(50), nullable=True)
    last_name = db.Column(db.String(50), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    workouts = db.relationship('Workout', backref='user', cascade='all, delete-orphan')
    user_routines = db.relationship('UserRoutine', backref='user', cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash and set the user's password."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if the provided password matches the hash."""
        return check_password_hash(self.password_hash, password)
    
    def get_routines(self):
        """Get all routines available to this user (shared + personal)."""
        # Get shared routines (public) and user's personal routines
        shared_routines = Routine.query.filter_by(is_public=True).all()
        personal_routines = [ur.routine for ur in self.user_routines]
        
        # Combine and deduplicate
        all_routines = shared_routines + personal_routines
        return list({r.id: r for r in all_routines}.values())
    
    def __repr__(self):
        return f'<User {self.username}>'

class Exercise(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    muscle_group = db.Column(db.String(50), nullable=False)
    web_link = db.Column(db.String(500), nullable=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # NULL for system exercises
    is_public = db.Column(db.Boolean, default=True)  # Public exercises visible to all users
    
    # Relationships
    created_by = db.relationship('User', backref='created_exercises')
    routine_exercises = db.relationship('RoutineExercise', backref='exercise', cascade='all, delete-orphan')
    workout_sets = db.relationship('WorkoutSet', backref='exercise', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Exercise {self.name}>'

class Routine(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # NULL for system routines
    is_public = db.Column(db.Boolean, default=True)  # Public routines visible to all users
    
    # Relationships
    created_by = db.relationship('User', backref='created_routines')
    routine_exercises = db.relationship('RoutineExercise', backref='routine', cascade='all, delete-orphan')
    user_routines = db.relationship('UserRoutine', backref='routine', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Routine {self.name}>'

class UserRoutine(db.Model):
    """Junction table for users and their personal routines."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    routine_id = db.Column(db.Integer, db.ForeignKey('routine.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<UserRoutine {self.user_id}-{self.routine_id}>'

class RoutineExercise(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    routine_id = db.Column(db.Integer, db.ForeignKey('routine.id'), nullable=False)
    exercise_id = db.Column(db.Integer, db.ForeignKey('exercise.id'), nullable=False)
    order_index = db.Column(db.Integer, default=0)  # For ordering exercises in routine
    
    def __repr__(self):
        return f'<RoutineExercise {self.routine_id}-{self.exercise_id}>'

class Workout(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # User-specific workouts
    date = db.Column(db.Date, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    workout_sets = db.relationship('WorkoutSet', backref='workout', cascade='all, delete-orphan')
    
    def get_exercises(self):
        """Get unique exercises for this workout"""
        exercise_ids = db.session.query(WorkoutSet.exercise_id).filter_by(workout_id=self.id).distinct().all()
        exercises = []
        for (exercise_id,) in exercise_ids:
            exercise = Exercise.query.get(exercise_id)
            if exercise:
                exercises.append(exercise)
        return exercises
    
    def get_sets_for_exercise(self, exercise_id):
        """Get all sets for a specific exercise in this workout"""
        return WorkoutSet.query.filter_by(workout_id=self.id, exercise_id=exercise_id).order_by(WorkoutSet.set_number).all()
    
    def get_exercise_totals(self, exercise_id):
        """Get totals for a specific exercise in this workout"""
        sets = self.get_sets_for_exercise(exercise_id)
        total_reps = sum(s.reps for s in sets)
        total_volume = sum(float(s.reps) * float(s.weight) for s in sets)
        return {
            'total_reps': total_reps,
            'total_volume': round(total_volume, 2)
        }
    
    def get_workout_totals(self):
        """Get totals for the entire workout"""
        total_exercises = len(self.get_exercises())
        total_sets = len(self.workout_sets)
        total_reps = sum(s.reps for s in self.workout_sets)
        total_volume = sum(float(s.reps) * float(s.weight) for s in self.workout_sets)
        return {
            'total_exercises': total_exercises,
            'total_sets': total_sets,
            'total_reps': total_reps,
            'total_volume': round(total_volume, 2)
        }
    
    def __repr__(self):
        return f'<Workout {self.date} - {self.user.username}>'

class WorkoutSet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    workout_id = db.Column(db.Integer, db.ForeignKey('workout.id'), nullable=False)
    exercise_id = db.Column(db.Integer, db.ForeignKey('exercise.id'), nullable=False)
    set_number = db.Column(db.Integer, nullable=False)
    reps = db.Column(db.Integer, nullable=False)
    weight = db.Column(db.Numeric(10, 2), nullable=False)
    
    def __repr__(self):
        return f'<WorkoutSet {self.workout_id}-{self.exercise_id}-{self.set_number}>'

class BodyWeight(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    weight = db.Column(db.Numeric(10, 2), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', backref='body_weights')
    
    def __repr__(self):
        return f'<BodyWeight {self.user.username}-{self.date}-{self.weight}>'