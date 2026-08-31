from flask import Flask, render_template, request, redirect, url_for, session, flash
from models import db, Student, Course, Admin, CourseContent, Quiz, QuizAttempt
from functools import wraps
from course_icons import get_course_icon

app = Flask(__name__)
app.secret_key = 'your-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///course_system.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Add course icon helper to template context
@app.context_processor
def utility_processor():
    return dict(get_course_icon=get_course_icon)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Admin access required', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def init_db():
    with app.app_context():
        db.create_all()
        
        # Add default admin if doesn't exist
        if Admin.query.count() == 0:
            admin = Admin(username='admin')
            admin.set_password('admin123')
            db.session.add(admin)
        
        # Add sample courses if they don't exist
        if Course.query.count() == 0:
            courses = [
                Course(code='CS101', name='Introduction to Programming', description='Learn fundamental programming concepts using Python. Covers variables, loops, functions, and basic algorithms.', credits=3),
                Course(code='CS201', name='Data Structures', description='Advanced programming course covering arrays, linked lists, stacks, queues, trees, and graphs with practical implementations.', credits=4),
                Course(code='MATH101', name='Calculus I', description='Introduction to differential calculus including limits, derivatives, and applications to real-world problems.', credits=3),
                Course(code='ENG101', name='English Composition', description='Develop writing skills through essays, research papers, and critical analysis of literature and media.', credits=2),
                Course(code='PHYS101', name='Physics I', description='Classical mechanics covering motion, forces, energy, momentum, and rotational dynamics with laboratory work.', credits=4),
                Course(code='CHEM101', name='General Chemistry', description='Fundamental chemistry principles including atomic structure, chemical bonding, reactions, and stoichiometry.', credits=4),
                Course(code='BUS101', name='Introduction to Business', description='Overview of business fundamentals including management, marketing, finance, and entrepreneurship concepts.', credits=3),
                Course(code='ART101', name='Digital Art Fundamentals', description='Explore digital art creation using modern software tools, color theory, and composition techniques.', credits=3)
            ]
            
            for course in courses:
                db.session.add(course)
        
        db.session.commit()

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    
    # Check admin first
    admin = Admin.query.filter_by(username=username).first()
    if admin and admin.check_password(password):
        session['user_id'] = admin.id
        session['username'] = username
        session['role'] = 'admin'
        return redirect(url_for('admin_dashboard'))
    
    # Check student
    student = Student.query.filter_by(username=username).first()
    if student and student.check_password(password):
        session['user_id'] = student.id
        session['username'] = username
        session['role'] = 'student'
        return redirect(url_for('dashboard'))
    
    flash('Invalid username or password', 'error')
    return redirect(url_for('index'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if Student.query.filter_by(username=username).first() or Admin.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
        else:
            student = Student(username=username, role='student')
            student.set_password(password)
            db.session.add(student)
            db.session.commit()
            flash('Account created successfully! Please login.', 'success')
            return redirect(url_for('index'))
    
    return render_template('signup.html')

@app.route('/dashboard')
@login_required
def dashboard():
    if session.get('role') == 'admin':
        return redirect(url_for('admin_dashboard'))
    
    student = Student.query.get(session['user_id'])
    enrolled_course_ids = [course.id for course in student.courses]
    
    # Get available courses (not enrolled)
    available_courses = Course.query.filter(~Course.id.in_(enrolled_course_ids)).all()
    
    # Convert courses to dictionaries for JSON serialization
    enrolled_courses_dict = [{
        'id': course.id,
        'code': course.code,
        'name': course.name,
        'credits': course.credits
    } for course in student.courses]
    
    return render_template('dashboard.html', 
                         available_courses=available_courses,
                         enrolled_courses=student.courses,
                         enrolled_courses_json=enrolled_courses_dict)

@app.route('/admin')
@admin_required
def admin_dashboard():
    students = Student.query.all()
    courses = Course.query.all()
    return render_template('admin_dashboard.html', students=students, courses=courses)

@app.route('/register/<int:course_id>')
@login_required
def register_course(course_id):
    if session.get('role') != 'student':
        flash('Only students can register for courses', 'error')
        return redirect(url_for('dashboard'))
    
    student = Student.query.get(session['user_id'])
    course = Course.query.get(course_id)
    
    if not course:
        flash('Course not found', 'error')
        return redirect(url_for('dashboard'))
    
    if course in student.courses:
        flash(f'You are already registered for {course.name} ({course.code})', 'error')
    else:
        student.courses.append(course)
        db.session.commit()
        flash(f'Successfully registered for {course.name} ({course.code})', 'success')
    
    return redirect(url_for('dashboard'))

@app.route('/drop/<course_code>')
@login_required
def drop_course(course_code):
    if session.get('role') != 'student':
        flash('Only students can drop courses', 'error')
        return redirect(url_for('dashboard'))
    
    student = Student.query.get(session['user_id'])
    course = Course.query.filter_by(code=course_code).first()
    
    if not course:
        flash('Course not found', 'error')
        return redirect(url_for('dashboard'))
    
    if course in student.courses:
        student.courses.remove(course)
        db.session.commit()
        flash(f'Successfully dropped {course.name} ({course.code})', 'success')
    else:
        flash(f'You are not registered for {course.name} ({course.code})', 'error')
    
    return redirect(url_for('dashboard'))

@app.route('/learn/<course_code>')
@login_required
def learn_course(course_code):
    if session.get('role') != 'student':
        flash('Only students can access learning materials', 'error')
        return redirect(url_for('dashboard'))
    
    student = Student.query.get(session['user_id'])
    course = Course.query.filter_by(code=course_code).first()
    
    if not course or course not in student.courses:
        flash('Course not found or not enrolled', 'error')
        return redirect(url_for('dashboard'))
    
    # Course topics and content
    course_content = {
        'CS101': [
            {'title': 'Variables and Data Types', 'content': 'Learn about different data types in Python: integers, strings, lists, and dictionaries.'},
            {'title': 'Control Structures', 'content': 'Master if-else statements, loops (for and while), and conditional logic.'},
            {'title': 'Functions', 'content': 'Create reusable code with functions, parameters, and return values.'}
        ],
        'CS201': [
            {'title': 'Arrays and Lists', 'content': 'Understanding array operations, indexing, and list manipulations.'},
            {'title': 'Linked Lists', 'content': 'Implementation of singly and doubly linked lists with operations.'},
            {'title': 'Stacks and Queues', 'content': 'LIFO and FIFO data structures with real-world applications.'}
        ],
        'MATH101': [
            {'title': 'Limits', 'content': 'Understanding limits, continuity, and limit theorems.'},
            {'title': 'Derivatives', 'content': 'Differentiation rules, chain rule, and applications.'}
        ]
    }
    
    topics = course_content.get(course_code, [])
    # Get course content from database
    topics = CourseContent.query.filter_by(course_id=course.id).order_by(CourseContent.order).all()
    return render_template('learn.html', course=course, topics=topics)

@app.route('/admin/course_content/<int:course_id>')
@admin_required
def manage_course_content(course_id):
    course = Course.query.get(course_id)
    if not course:
        flash('Course not found', 'error')
        return redirect(url_for('admin_dashboard'))
    
    content_items = CourseContent.query.filter_by(course_id=course_id).order_by(CourseContent.order).all()
    return render_template('course_content.html', course=course, content_items=content_items)

@app.route('/admin/add_content/<int:course_id>', methods=['POST'])
@admin_required
def add_course_content(course_id):
    title = request.form['title']
    content = request.form['content']
    
    # Get next order number
    max_order = db.session.query(db.func.max(CourseContent.order)).filter_by(course_id=course_id).scalar() or 0
    
    content_item = CourseContent(
        course_id=course_id,
        title=title,
        content=content,
        order=max_order + 1
    )
    
    db.session.add(content_item)
    db.session.commit()
    flash('Content added successfully', 'success')
    return redirect(url_for('manage_course_content', course_id=course_id))

@app.route('/admin/course_students/<int:course_id>')
@admin_required
def course_students(course_id):
    course = Course.query.get(course_id)
    if not course:
        flash('Course not found', 'error')
        return redirect(url_for('admin_dashboard'))
    
    return render_template('course_students.html', course=course)

@app.route('/admin/add_course', methods=['POST'])
@admin_required
def add_course():
    code = request.form['code']
    name = request.form['name']
    description = request.form['description']
    credits = int(request.form['credits'])
    
    if Course.query.filter_by(code=code).first():
        flash(f'Course code {code} already exists', 'error')
    else:
        course = Course(code=code, name=name, description=description, credits=credits)
        db.session.add(course)
        db.session.commit()
        flash(f'Course {name} ({code}) added successfully', 'success')
    
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/edit_course/<int:course_id>', methods=['GET', 'POST'])
@admin_required
def edit_course(course_id):
    course = Course.query.get(course_id)
    if not course:
        flash('Course not found', 'error')
        return redirect(url_for('admin_dashboard'))
    
    if request.method == 'POST':
        code = request.form['code']
        name = request.form['name']
        description = request.form['description']
        credits = int(request.form['credits'])
        
        # Check if code exists for other courses
        existing = Course.query.filter(Course.code == code, Course.id != course_id).first()
        if existing:
            flash(f'Course code {code} already exists', 'error')
        else:
            course.code = code
            course.name = name
            course.description = description
            course.credits = credits
            db.session.commit()
            flash(f'Course {name} ({code}) updated successfully', 'success')
            return redirect(url_for('admin_dashboard'))
    
    return render_template('edit_course.html', course=course)

@app.route('/admin/delete_course/<int:course_id>')
@admin_required
def delete_course(course_id):
    course = Course.query.get(course_id)
    if course:
        course_name = course.name
        course_code = course.code
        db.session.delete(course)
        db.session.commit()
        flash(f'Course {course_name} ({course_code}) deleted successfully', 'success')
    else:
        flash('Course not found', 'error')
    return redirect(url_for('admin_dashboard'))

# Quiz routes
@app.route('/admin/quiz/<int:course_id>')
@admin_required
def manage_quiz(course_id):
    course = Course.query.get(course_id)
    if not course:
        flash('Course not found', 'error')
        return redirect(url_for('admin_dashboard'))
    
    quiz = Quiz.query.filter_by(course_id=course_id).first()
    return render_template('quiz_admin.html', course=course, quiz=quiz)

@app.route('/admin/add_quiz/<int:course_id>', methods=['POST'])
@admin_required
def add_quiz(course_id):
    import json
    title = request.form['title']
    questions_data = []
    
    i = 0
    while f'question_{i}' in request.form:
        question = {
            'question': request.form[f'question_{i}'],
            'options': [request.form[f'option_{i}_0'], request.form[f'option_{i}_1'], request.form[f'option_{i}_2'], request.form[f'option_{i}_3']],
            'correct': int(request.form[f'correct_{i}'])
        }
        questions_data.append(question)
        i += 1
    
    # Delete existing quiz if any
    existing_quiz = Quiz.query.filter_by(course_id=course_id).first()
    if existing_quiz:
        db.session.delete(existing_quiz)
    
    quiz = Quiz(course_id=course_id, title=title, questions=json.dumps(questions_data))
    db.session.add(quiz)
    db.session.commit()
    flash('Quiz created successfully', 'success')
    return redirect(url_for('manage_quiz', course_id=course_id))

@app.route('/quiz/<int:course_id>')
@login_required
def take_quiz(course_id):
    if session.get('role') != 'student':
        flash('Only students can take quizzes', 'error')
        return redirect(url_for('dashboard'))
    
    student = Student.query.get(session['user_id'])
    course = Course.query.get(course_id)
    
    if not course or course not in student.courses:
        flash('Course not found or not enrolled', 'error')
        return redirect(url_for('dashboard'))
    
    quiz = Quiz.query.filter_by(course_id=course_id).first()
    if not quiz:
        flash('No quiz available for this course', 'error')
        return redirect(url_for('dashboard'))
    
    # Check if already attempted
    attempt = QuizAttempt.query.filter_by(student_id=student.id, quiz_id=quiz.id).first()
    if attempt:
        flash(f'Quiz already completed. Score: {attempt.score}%', 'info')
        return redirect(url_for('dashboard'))
    
    import json
    questions = json.loads(quiz.questions)
    return render_template('quiz_student.html', course=course, quiz=quiz, questions=questions)

@app.route('/submit_quiz/<int:quiz_id>', methods=['POST'])
@login_required
def submit_quiz(quiz_id):
    import json
    student = Student.query.get(session['user_id'])
    quiz = Quiz.query.get(quiz_id)
    
    if not quiz:
        flash('Quiz not found', 'error')
        return redirect(url_for('dashboard'))
    
    questions = json.loads(quiz.questions)
    answers = []
    score = 0
    
    for i, question in enumerate(questions):
        answer = int(request.form.get(f'answer_{i}', -1))
        answers.append(answer)
        if answer == question['correct']:
            score += 1
    
    score_percentage = int((score / len(questions)) * 100)
    
    attempt = QuizAttempt(
        student_id=student.id,
        quiz_id=quiz_id,
        answers=json.dumps(answers),
        score=score_percentage
    )
    
    db.session.add(attempt)
    db.session.commit()
    flash(f'Quiz submitted! Your score: {score_percentage}%', 'success')
    return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=8080)