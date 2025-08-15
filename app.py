from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from datetime import datetime
import json
import os
import secrets
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)

# Generate a random secret key if one isn't set in environment
secret_key = os.environ.get('SECRET_KEY')
if not secret_key:
    # Generate a secure random key for development
    secret_key = secrets.token_hex(32)
    print("⚠️  WARNING: Using auto-generated SECRET_KEY. Set SECRET_KEY environment variable for production!")

app.config['SECRET_KEY'] = secret_key
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///weightlifting.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Import models and db
from models import db, User, Exercise, Routine, RoutineExercise, Workout, WorkoutSet, UserRoutine, BodyWeight

# Initialize extensions with app
db.init_app(app)

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

MUSCLE_GROUPS = ['Chest', 'Shoulders', 'Arms', 'Core', 'Legs', 'Back', 'Full Body']

# Authentication routes
@app.route('/')
def index():
    """Main landing page that redirects to login."""
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    # If user is already logged in, redirect to dashboard
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        remember = bool(request.form.get('remember'))
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password!', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        password = request.form['password']
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        
        # Validation
        if User.query.filter_by(username=username).first():
            flash('Username already exists!', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered!', 'error')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long!', 'error')
            return render_template('register.html')
        
        # Create new user
        user = User(
            username=username,
            email=email,
            first_name=first_name or None,
            last_name=last_name or None
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    recent_workouts = Workout.query.filter_by(user_id=current_user.id).order_by(Workout.date.desc()).limit(5).all()
    return render_template('index.html', recent_workouts=recent_workouts)

# Exercise routes - exercises are shared across users
@app.route('/exercises')
@login_required
def exercises():
    # Get sort parameter from URL
    sort_by = request.args.get('sort', 'name')
    order = request.args.get('order', 'asc')
    
    # Show all public exercises and user's private exercises
    query = Exercise.query.filter(
        (Exercise.is_public == True) | (Exercise.created_by_id == current_user.id)
    )
    
    # Apply sorting
    if sort_by == 'name':
        if order == 'desc':
            query = query.order_by(Exercise.name.desc())
        else:
            query = query.order_by(Exercise.name.asc())
    elif sort_by == 'muscle_group':
        if order == 'desc':
            query = query.order_by(Exercise.muscle_group.desc(), Exercise.name.asc())
        else:
            query = query.order_by(Exercise.muscle_group.asc(), Exercise.name.asc())
    elif sort_by == 'created_at':
        if order == 'desc':
            query = query.order_by(Exercise.created_at.desc())
        else:
            query = query.order_by(Exercise.created_at.asc())
    
    exercises = query.all()
    return render_template('exercises.html', exercises=exercises, sort_by=sort_by, order=order)

@app.route('/exercises/add', methods=['GET', 'POST'])
@login_required
def add_exercise():
    if request.method == 'POST':
        name = request.form['name']
        muscle_group = request.form['muscle_group']
        web_link = request.form.get('web_link', '').strip()
        description = request.form.get('description', '').strip()
        is_public = bool(request.form.get('is_public'))
        
        if not web_link:
            web_link = None
        if not description:
            description = None
            
        exercise = Exercise(
            name=name,
            muscle_group=muscle_group,
            web_link=web_link,
            description=description,
            created_by_id=current_user.id,
            is_public=is_public
        )
        
        db.session.add(exercise)
        db.session.commit()
        flash('Exercise added successfully!')
        return redirect(url_for('exercises'))
    
    return render_template('add_exercise.html', muscle_groups=MUSCLE_GROUPS)

@app.route('/exercises/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_exercise(id):
    exercise = Exercise.query.get_or_404(id)
    
    # Only allow editing if user created it or it's a system exercise (created_by_id is None)
    if exercise.created_by_id and exercise.created_by_id != current_user.id:
        flash('You can only edit exercises you created!', 'error')
        return redirect(url_for('exercises'))
    
    if request.method == 'POST':
        exercise.name = request.form['name']
        exercise.muscle_group = request.form['muscle_group']
        exercise.web_link = request.form.get('web_link', '').strip() or None
        exercise.description = request.form.get('description', '').strip() or None
        if exercise.created_by_id:  # Only user-created exercises can change visibility
            exercise.is_public = bool(request.form.get('is_public'))
        
        db.session.commit()
        flash('Exercise updated successfully!')
        return redirect(url_for('exercises'))
    
    return render_template('edit_exercise.html', exercise=exercise, muscle_groups=MUSCLE_GROUPS)

@app.route('/exercises/<int:id>/delete', methods=['POST'])
@login_required
def delete_exercise(id):
    exercise = Exercise.query.get_or_404(id)
    
    # Only allow deletion if user created it
    if exercise.created_by_id != current_user.id:
        flash('You can only delete exercises you created!', 'error')
        return redirect(url_for('exercises'))
    
    db.session.delete(exercise)
    db.session.commit()
    flash('Exercise deleted successfully!')
    return redirect(url_for('exercises'))

# Routine routes - routines are shared across users
@app.route('/routines')
@login_required
def routines():
    # Show all public routines and user's personal routines
    routines = Routine.query.filter(
        (Routine.is_public == True) | (Routine.created_by_id == current_user.id)
    ).all()
    return render_template('routines.html', routines=routines)

@app.route('/routines/add', methods=['GET', 'POST'])
@login_required
def add_routine():
    if request.method == 'POST':
        name = request.form['name']
        description = request.form.get('description', '').strip() or None
        exercise_ids = request.form.getlist('exercise_ids')
        is_public = bool(request.form.get('is_public'))
        
        routine = Routine(
            name=name,
            description=description,
            created_by_id=current_user.id,
            is_public=is_public
        )
        db.session.add(routine)
        db.session.flush()  # Get the routine ID
        
        for idx, exercise_id in enumerate(exercise_ids):
            routine_exercise = RoutineExercise(
                routine_id=routine.id,
                exercise_id=int(exercise_id),
                order_index=idx
            )
            db.session.add(routine_exercise)
        
        db.session.commit()
        flash('Routine added successfully!')
        return redirect(url_for('routines'))
    
    # Show available exercises (public + user's private)
    exercises = Exercise.query.filter(
        (Exercise.is_public == True) | (Exercise.created_by_id == current_user.id)
    ).all()
    return render_template('add_routine.html', exercises=exercises)

@app.route('/routines/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_routine(id):
    routine = Routine.query.get_or_404(id)
    
    # Only allow editing if user created it
    if routine.created_by_id != current_user.id:
        flash('You can only edit routines you created!', 'error')
        return redirect(url_for('routines'))
    
    if request.method == 'POST':
        routine.name = request.form['name']
        routine.description = request.form.get('description', '').strip() or None
        exercise_ids = request.form.getlist('exercise_ids')
        routine.is_public = bool(request.form.get('is_public'))
        
        # Remove existing routine exercises
        RoutineExercise.query.filter_by(routine_id=routine.id).delete()
        
        # Add new routine exercises
        for idx, exercise_id in enumerate(exercise_ids):
            routine_exercise = RoutineExercise(
                routine_id=routine.id,
                exercise_id=int(exercise_id),
                order_index=idx
            )
            db.session.add(routine_exercise)
        
        db.session.commit()
        flash('Routine updated successfully!')
        return redirect(url_for('routines'))
    
    exercises = Exercise.query.filter(
        (Exercise.is_public == True) | (Exercise.created_by_id == current_user.id)
    ).all()
    routine_exercise_ids = [re.exercise_id for re in routine.routine_exercises]
    return render_template('edit_routine.html', routine=routine, exercises=exercises, routine_exercise_ids=routine_exercise_ids)

@app.route('/routines/<int:id>/delete', methods=['POST'])
@login_required
def delete_routine(id):
    routine = Routine.query.get_or_404(id)
    
    # Only allow deletion if user created it
    if routine.created_by_id != current_user.id:
        flash('You can only delete routines you created!', 'error')
        return redirect(url_for('routines'))
    
    db.session.delete(routine)
    db.session.commit()
    flash('Routine deleted successfully!')
    return redirect(url_for('routines'))

# Workout routes - workouts are user-specific
@app.route('/workouts')
@login_required
def workouts():
    workouts = Workout.query.filter_by(user_id=current_user.id).order_by(Workout.date.desc()).all()
    return render_template('workouts.html', workouts=workouts)

@app.route('/workouts/add', methods=['GET', 'POST'])
@login_required
def add_workout():
    if request.method == 'POST':
        date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
        notes = request.form.get('notes', '').strip() or None
        
        workout = Workout(user_id=current_user.id, date=date, notes=notes)
        db.session.add(workout)
        db.session.flush()
        
        # Process workout sets
        exercises_data = json.loads(request.form['exercises_data'])
        for exercise_data in exercises_data:
            exercise_id = exercise_data['exercise_id']
            for set_data in exercise_data['sets']:
                workout_set = WorkoutSet(
                    workout_id=workout.id,
                    exercise_id=exercise_id,
                    set_number=set_data['set_number'],
                    reps=set_data['reps'],
                    weight=set_data['weight']
                )
                db.session.add(workout_set)
        
        db.session.commit()
        flash('Workout added successfully!')
        return redirect(url_for('workouts'))
    
    # Show available exercises and routines
    exercises = Exercise.query.filter(
        (Exercise.is_public == True) | (Exercise.created_by_id == current_user.id)
    ).all()
    routines = Routine.query.filter(
        (Routine.is_public == True) | (Routine.created_by_id == current_user.id)
    ).all()
    today = datetime.now().date()
    return render_template('add_workout.html', exercises=exercises, routines=routines, today=today)

@app.route('/workouts/<int:id>')
@login_required
def view_workout(id):
    workout = Workout.query.get_or_404(id)
    
    # Ensure user can only view their own workouts
    if workout.user_id != current_user.id:
        flash('You can only view your own workouts!', 'error')
        return redirect(url_for('workouts'))
    
    return render_template('view_workout.html', workout=workout)

@app.route('/workouts/<int:id>/delete', methods=['POST'])
@login_required
def delete_workout(id):
    workout = Workout.query.get_or_404(id)
    
    # Ensure user can only delete their own workouts
    if workout.user_id != current_user.id:
        flash('You can only delete your own workouts!', 'error')
        return redirect(url_for('workouts'))
    
    db.session.delete(workout)
    db.session.commit()
    flash('Workout deleted successfully!')
    return redirect(url_for('workouts'))

@app.route('/api/routine/<int:id>/exercises')
@login_required
def get_routine_exercises(id):
    routine = Routine.query.get_or_404(id)
    
    # Check if user has access to this routine
    if not routine.is_public and routine.created_by_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    exercises = []
    for re in routine.routine_exercises:
        exercises.append({
            'id': re.exercise.id,
            'name': re.exercise.name,
            'muscle_group': re.exercise.muscle_group
        })
    return jsonify(exercises)

@app.route('/progress/<int:exercise_id>')
@login_required
def exercise_progress(exercise_id):
    exercise = Exercise.query.get_or_404(exercise_id)
    
    # Get workout data for this exercise for the current user only
    workout_sets = db.session.query(WorkoutSet, Workout).join(Workout).filter(
        WorkoutSet.exercise_id == exercise_id,
        Workout.user_id == current_user.id
    ).order_by(Workout.date).all()
    
    # Prepare data for chart
    chart_data = []
    for workout_set, workout in workout_sets:
        chart_data.append({
            'date': workout.date.strftime('%Y-%m-%d'),
            'weight': float(workout_set.weight),
            'reps': workout_set.reps,
            'set_number': workout_set.set_number
        })
    
    return render_template('exercise_progress.html', exercise=exercise, chart_data=json.dumps(chart_data))

# Body weight tracking routes
@app.route('/body-weight')
@login_required
def body_weight():
    body_weights = BodyWeight.query.filter_by(user_id=current_user.id).order_by(BodyWeight.date.desc()).all()
    return render_template('body_weight.html', body_weights=body_weights)

@app.route('/body-weight/add', methods=['GET', 'POST'])
@login_required
def add_body_weight():
    if request.method == 'POST':
        date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
        weight = float(request.form['weight'])
        notes = request.form.get('notes', '').strip() or None
        
        # Check if entry already exists for this date
        existing_entry = BodyWeight.query.filter_by(user_id=current_user.id, date=date).first()
        if existing_entry:
            flash('Body weight entry already exists for this date. Please edit the existing entry.', 'error')
            return render_template('add_body_weight.html', today=datetime.now().date())
        
        body_weight = BodyWeight(
            user_id=current_user.id,
            date=date,
            weight=weight,
            notes=notes
        )
        
        db.session.add(body_weight)
        db.session.commit()
        flash('Body weight recorded successfully!')
        return redirect(url_for('body_weight'))
    
    today = datetime.now().date()
    return render_template('add_body_weight.html', today=today)

@app.route('/body-weight/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_body_weight(id):
    body_weight = BodyWeight.query.get_or_404(id)
    
    # Ensure user can only edit their own body weight entries
    if body_weight.user_id != current_user.id:
        flash('You can only edit your own body weight entries!', 'error')
        return redirect(url_for('body_weight'))
    
    if request.method == 'POST':
        date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
        weight = float(request.form['weight'])
        notes = request.form.get('notes', '').strip() or None
        
        # Check if another entry exists for this date (excluding current entry)
        existing_entry = BodyWeight.query.filter_by(user_id=current_user.id, date=date).filter(BodyWeight.id != id).first()
        if existing_entry:
            flash('Body weight entry already exists for this date!', 'error')
            return render_template('edit_body_weight.html', body_weight=body_weight)
        
        body_weight.date = date
        body_weight.weight = weight
        body_weight.notes = notes
        
        db.session.commit()
        flash('Body weight updated successfully!')
        return redirect(url_for('body_weight'))
    
    return render_template('edit_body_weight.html', body_weight=body_weight)

@app.route('/body-weight/<int:id>/delete', methods=['POST'])
@login_required
def delete_body_weight(id):
    body_weight = BodyWeight.query.get_or_404(id)
    
    # Ensure user can only delete their own body weight entries
    if body_weight.user_id != current_user.id:
        flash('You can only delete your own body weight entries!', 'error')
        return redirect(url_for('body_weight'))
    
    db.session.delete(body_weight)
    db.session.commit()
    flash('Body weight entry deleted successfully!')
    return redirect(url_for('body_weight'))

@app.route('/body-weight/progress')
@login_required
def body_weight_progress():
    # Get body weight data for the current user
    body_weights = BodyWeight.query.filter_by(user_id=current_user.id).order_by(BodyWeight.date.asc()).all()
    
    # Prepare data for chart
    chart_data = []
    for bw in body_weights:
        chart_data.append({
            'date': bw.date.strftime('%Y-%m-%d'),
            'weight': float(bw.weight),
            'notes': bw.notes or ''
        })
    
    # Calculate statistics
    stats = {}
    if body_weights:
        weights = [float(bw.weight) for bw in body_weights]
        stats = {
            'current_weight': weights[-1],
            'starting_weight': weights[0],
            'min_weight': min(weights),
            'max_weight': max(weights),
            'total_change': weights[-1] - weights[0],
            'avg_weight': sum(weights) / len(weights),
            'entries_count': len(body_weights)
        }
    
    return render_template('body_weight_progress.html', chart_data=json.dumps(chart_data), stats=stats)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        # Create default exercises if none exist
        if Exercise.query.count() == 0:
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
            print("✅ Created default exercises")
    
    app.run(debug=True)