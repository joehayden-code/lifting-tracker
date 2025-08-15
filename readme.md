# Weight Lifting Tracker

A comprehensive Flask-based web application for tracking weight lifting workouts, exercises, and progress over time with multi-user support.

## Features

- **User Authentication**: Secure registration and login system
- **Multi-User Support**: Each user has their own workout data and progress tracking
- **Shared Exercise Library**: Public exercises available to all users, plus private user exercises
- **Shared Routine System**: Public routines available to all users, plus private user routines
- **Personal Workout Tracking**: User-specific workout logging and history
- **Individual Progress Visualization**: Personal progress charts for each user
- **Mobile Responsive**: Works seamlessly on desktop and mobile devices
- **Dark Theme**: Easy-on-the-eyes dark theme interface

## Multi-User Architecture

### Shared Resources
- **Exercises**: Can be public (visible to all) or private (user-specific)
- **Routines**: Can be public (visible to all) or private (user-specific)

### User-Specific Resources
- **Workouts**: Each workout belongs to a specific user
- **Progress Data**: Progress tracking is individual per user
- **User Accounts**: Secure authentication with password hashing

## File Structure

```
weight_lifting_tracker/
├── app.py                      # Main Flask application with authentication
├── models.py                   # Database models (User, Exercise, Routine, Workout)
├── migrate_db.py              # Database migration script
├── generate_secret_key.py     # Secret key generator
├── requirements.txt           # Python dependencies
├── .env                       # Environment variables (create this)
├── .gitignore                # Git ignore file
├── static/
│   └── css/
│       └── styles.css        # Dark theme CSS styles
├── templates/
│   ├── base.html             # Base template with navigation
│   ├── login.html            # User login form
│   ├── register.html         # User registration form
│   ├── index.html            # Dashboard (user-specific)
│   ├── exercises.html        # Exercise list (shared + personal)
│   ├── add_exercise.html     # Add exercise form
│   ├── edit_exercise.html    # Edit exercise form
│   ├── routines.html         # Routine list (shared + personal)
│   ├── add_routine.html      # Add routine form
│   ├── edit_routine.html     # Edit routine form
│   ├── workouts.html         # Workout list (user-specific)
│   ├── add_workout.html      # Add workout form
│   ├── view_workout.html     # View workout details
│   └── exercise_progress.html # Exercise progress charts (user-specific)
└── weightlifting.db          # SQLite database (created on first run)
```

## Setup Instructions

### 1. Create Project Directory
```bash
mkdir weight_lifting_tracker
cd weight_lifting_tracker
```

### 2. Create Virtual Environment
```bash
python -m venv venv

# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

### 3. Generate Secret Key
```bash
python generate_secret_key.py
```
Copy one of the generated keys for the next step.

### 4. Setup Environment Variables
Create a `.env` file in your project root:
```bash
# Copy this content and replace with your actual secret key
SECRET_KEY=your_generated_secret_key_here
DATABASE_URL=sqlite:///weightlifting.db
FLASK_ENV=development
```

**Important**: Never commit the `.env` file to version control!

### 5. Install Dependencies
```bash
pip install -r requirements.txt
```

### 6. Create Directory Structure
```bash
mkdir static static/css templates
```

### 7. Add Files
- Copy the provided files to their respective locations
- Ensure all template files are in the `templates/` directory
- Ensure `styles.css` is in the `static/css/` directory

### 8. Run Database Migration (if upgrading)
If you have an existing database without user support:
```bash
python migrate_db.py
```
This will:
- Backup your existing database
- Add user support to existing tables
- Create a default admin user (username: admin, password: admin123)
- Migrate existing workouts to the admin user

### 9. Run the Application
```bash
python app.py
```

The application will be available at `http://localhost:5000`

## Usage Guide

### First Time Setup
1. **Run the application**: `python app.py`
2. **Register an account**: Click "Sign up here" on the login page
3. **Log in**: Use your new credentials to access the application

### If Migrating from Single-User Version
1. **Run migration**: `python migrate_db.py`
2. **Log in with default account**: Username: `admin`, Password: `admin123`
3. **Change your password**: (Feature to be added in user settings)
4. **Create additional users**: Register new accounts as needed

### Using the Application

### Getting Started
1. **Add Exercises**: Start by adding exercises you want to track
2. **Create Routines**: (Optional) Group exercises into reusable routines
3. **Log Workouts**: Record your workout sessions with sets, reps, and weights
4. **View Progress**: Track your improvement over time with interactive charts

### Adding Exercises
- Navigate to "Exercises" → "Add Exercise"
- Enter exercise name (required)
- Select muscle group from predefined list
- Choose visibility: Public (shared with all users) or Private (only you can see)
- Optionally add a web link to exercise tutorials
- Optionally add description or notes

### Creating Routines
- Navigate to "Routines" → "Create Routine"
- Give your routine a name and optional description
- Select exercises to include in the routine
- Choose visibility: Public (shared with all users) or Private (only you can see)
- Use routines to quickly populate workouts

### Logging Workouts
- Navigate to "Workouts" → "Log Workout"
- Set the workout date
- Add exercises individually or load from a routine
- For each exercise, add multiple sets with reps and weight
- Dynamically adjust the number of sets as needed
- Add workout notes
- All workouts are private to your account

### Viewing Progress
- From any exercise, click "📈 Progress"
- View your personal weight progression over time
- View your personal volume (total weight × reps) progression
- See your detailed workout history for that exercise

## Database Schema

### User
- ID (Primary Key)
- Username (Unique, Required)
- Email (Unique, Required)
- Password Hash (Required)
- First Name, Last Name (Optional)
- Created At, Is Active

### Exercise
- ID (Primary Key)
- Name (Required)
- Muscle Group (Required)
- Web Link, Description (Optional)
- Created By ID (Foreign Key to User, NULL for system exercises)
- Is Public (Boolean - visible to all users)
- Created At

### Routine
- ID (Primary Key)
- Name (Required)
- Description (Optional)
- Created By ID (Foreign Key to User, NULL for system routines)
- Is Public (Boolean - visible to all users)
- Created At

### UserRoutine (Junction Table)
- ID (Primary Key)
- User ID (Foreign Key)
- Routine ID (Foreign Key)

### RoutineExercise (Junction Table)
- ID (Primary Key)
- Routine ID (Foreign Key)
- Exercise ID (Foreign Key)
- Order Index (For ordering exercises)

### Workout
- ID (Primary Key)
- User ID (Foreign Key - user-specific)
- Date (Required)
- Notes (Optional)
- Created At

### WorkoutSet
- ID (Primary Key)
- Workout ID (Foreign Key)
- Exercise ID (Foreign Key)
- Set Number, Reps, Weight (Required)

## Muscle Groups
- Chest
- Shoulders
- Arms
- Core
- Legs
- Back
- Full Body

## Technology Stack
- **Backend**: Flask, SQLAlchemy, Flask-Login
- **Database**: SQLite (with PostgreSQL support for production)
- **Authentication**: Werkzeug password hashing
- **Frontend**: HTML5, CSS3, JavaScript
- **Charts**: Chart.js
- **Styling**: Custom CSS with CSS Grid and Flexbox

## Features in Detail

### Multi-User Features
- Secure user registration and authentication
- User-specific workout data and progress tracking
- Shared exercise and routine libraries with public/private options
- User permission controls (edit/delete only own content)
- Individual progress visualization per user

### User Experience
- User-specific dashboards showing personal recent workouts
- Clear indication of exercise/routine creators
- Public vs private content visibility controls
- Seamless sharing of exercises and routines between users

### Dark Theme
- Carefully chosen color palette avoiding pure black
- High contrast for readability
- Consistent theming across all components
- CSS custom properties for easy theme management

### Dynamic Workout Builder
- Add/remove exercises during workout creation
- Dynamic set management (add/remove sets)
- Real-time validation
- Load exercises from existing routines

### Progress Tracking
- Interactive charts showing weight progression
- Volume tracking (weight × reps)
- Historical workout data
- Exercise-specific progress visualization

## Security Best Practices

### Secret Key Management
- **Development**: Use the provided key generator script
- **Production**: Use environment variables or a proper secrets management service
- **Never** commit secret keys to version control
- Use at least 64-character keys for maximum security

### Production Deployment
```bash
# Set environment variables on your server
export SECRET_KEY="your-production-secret-key"
export DATABASE_URL="postgresql://user:pass@localhost/dbname"  # Use PostgreSQL in production
export FLASK_ENV="production"
```

### Alternative Secret Key Sources
1. **Cloud Services**: AWS Secrets Manager, Azure Key Vault, Google Secret Manager
2. **Container Orchestration**: Kubernetes secrets, Docker secrets
3. **CI/CD Pipelines**: GitHub Secrets, GitLab CI variables
4. **Configuration Management**: Ansible Vault, HashiCorp Vault

## Security Notes

- The application automatically generates a temporary secret key for development if none is provided
- Always use environment variables for production deployments
- The `.gitignore` file prevents accidental commits of sensitive files

## Future Enhancements

Potential features to add:
- User authentication and multi-user support
- Exercise categories and custom muscle groups
- Workout templates and programs
- Body weight tracking
- Photo progress tracking
- Exercise instruction videos
- Social features and workout sharing
- Mobile app companion
- Data export/import functionality
- Advanced analytics and insights