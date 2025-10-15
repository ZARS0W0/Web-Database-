from flask import Flask, request, jsonify, send_file, g
from flask_cors import CORS
import sqlite3
import os
import jwt
import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import csv
import io

app = Flask(__name__)
CORS(app)
app.secret_key = 'ratss-university-secret-key-2024'

DATABASE = 'RATSS.db'

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_connection(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    """Initialize the database and create admin table if needed"""
    db = sqlite3.connect(DATABASE)
    cursor = db.cursor()
    
    # Create admin table for authentication
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'admin',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP
        )
    ''')
    
    # Create default admin if none exists
    cursor.execute("SELECT COUNT(*) as count FROM admin_users")
    if cursor.fetchone()[0] == 0:
        password_hash = generate_password_hash('admin123')
        cursor.execute(
            "INSERT INTO admin_users (username, password_hash) VALUES (?, ?)",
            ('admin', password_hash)
        )
    
    db.commit()
    db.close()

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        
        if not token:
            return jsonify({'message': 'Token is missing'}), 401
        
        try:
            if token.startswith('Bearer '):
                token = token[7:]
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            current_user_id = data['user_id']
        except:
            return jsonify({'message': 'Token is invalid'}), 401
        
        return f(current_user_id, *args, **kwargs)
    
    return decorated

# Static file serving
@app.route('/')
def index():
    return send_file('index.html')

@app.route('/style.css')
def serve_css():
    return send_file('style.css', mimetype='text/css')

@app.route('/app.js')
def serve_js():
    return send_file('app.js', mimetype='application/javascript')

# Authentication routes
@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT * FROM admin_users WHERE username = ?", (username,))
    admin = cursor.fetchone()
    
    if admin and check_password_hash(admin['password_hash'], password):
        # Update last login
        cursor.execute("UPDATE admin_users SET last_login = CURRENT_TIMESTAMP WHERE id = ?", (admin['id'],))
        db.commit()
        
        # Generate JWT token
        token = jwt.encode({
            'user_id': admin['id'],
            'username': admin['username'],
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
        }, app.config['SECRET_KEY'], algorithm='HS256')
        
        return jsonify({
            'token': token,
            'username': admin['username'],
            'role': admin['role']
        })
    else:
        return jsonify({'error': 'Invalid credentials'}), 401

# Dashboard stats
@app.route('/api/dashboard/stats')
@token_required
def dashboard_stats(current_user_id):
    db = get_db()
    cursor = db.cursor()
    
    stats = {}
    
    try:
        # Count students
        cursor.execute("SELECT COUNT(*) as count FROM students")
        stats['total_students'] = cursor.fetchone()[0]
        
        # Count professors
        cursor.execute("SELECT COUNT(*) as count FROM professors")
        stats['total_professors'] = cursor.fetchone()[0]
        
        # Count courses
        cursor.execute("SELECT COUNT(*) as count FROM courses")
        stats['total_courses'] = cursor.fetchone()[0]
        
        # Count staff
        cursor.execute("SELECT COUNT(*) as count FROM staff")
        stats['total_staff'] = cursor.fetchone()[0]
        
        # Count clubs
        cursor.execute("SELECT COUNT(*) as count FROM clubs")
        stats['total_clubs'] = cursor.fetchone()[0]
        
        # Count research projects
        cursor.execute("SELECT COUNT(*) as count FROM researchProjects")
        stats['active_research'] = cursor.fetchone()[0]
        
        # Count upcoming events
        cursor.execute("SELECT COUNT(*) as count FROM events WHERE EventDate >= date('now')")
        stats['upcoming_events'] = cursor.fetchone()[0]
        
        # Count active course schedules
        cursor.execute("SELECT COUNT(*) as count FROM courseSchedule WHERE Semester = 'Fall' AND Year = 2024")
        stats['active_schedules'] = cursor.fetchone()[0]
        
    except sqlite3.OperationalError as e:
        # Handle case where tables don't exist yet
        stats = {
            'total_students': 0,
            'total_professors': 0,
            'total_courses': 0,
            'total_staff': 0,
            'total_clubs': 0,
            'active_research': 0,
            'upcoming_events': 0,
            'active_schedules': 0
        }
    
    return jsonify(stats)

# Generic CRUD operations
@app.route('/api/<entity>', methods=['GET'])
@token_required
def get_entities(current_user_id, entity):
    db = get_db()
    cursor = db.cursor()
    
    # Entity mapping with original table names
    entity_map = {
        'colleges': 'colleges',
        'departments': 'departments',
        'professors': 'professors',
        'students': 'students',
        'courses': 'courses',
        'staff': 'staff',
        'classrooms': 'classrooms',
        'schedules': 'courseSchedule',
        'enrollments': 'enrollments',
        'fees': 'tuitionAndFees',
        'accounts': 'studentAccounts',
        'payments': 'feePayments',
        'libraries': 'libraries',
        'books': 'books',
        'clubs': 'clubs',
        'events': 'events',
        'sports': 'sports',
        'research': 'researchProjects',
        'publications': 'publications',
        'alumni': 'alumni'
    }
    
    table_name = entity_map.get(entity)
    if not table_name:
        return jsonify({'error': 'Entity not found'}), 404
    
    # Pagination
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    offset = (page - 1) * per_page
    
    # Search functionality
    search = request.args.get('search', '')
    
    # Build query with proper column names
    query = f"SELECT * FROM {table_name}"
    count_query = f"SELECT COUNT(*) FROM {table_name}"
    
    params = []
    if search:
        if table_name == 'students':
            query += " WHERE FirstName LIKE ? OR LastName LIKE ? OR Email LIKE ?"
            count_query += " WHERE FirstName LIKE ? OR LastName LIKE ? OR Email LIKE ?"
            search_term = f"%{search}%"
            params = [search_term, search_term, search_term]
        elif table_name == 'professors':
            query += " WHERE FirstName LIKE ? OR LastName LIKE ?"
            count_query += " WHERE FirstName LIKE ? OR LastName LIKE ?"
            search_term = f"%{search}%"
            params = [search_term, search_term]
        elif table_name == 'courses':
            query += " WHERE CourseName LIKE ? OR CourseCode LIKE ?"
            count_query += " WHERE CourseName LIKE ? OR CourseCode LIKE ?"
            search_term = f"%{search}%"
            params = [search_term, search_term]
    
    # Add pagination
    query += " LIMIT ? OFFSET ?"
    params.extend([per_page, offset])
    
    try:
        cursor.execute(query, params)
        entities = [dict(row) for row in cursor.fetchall()]
        
        cursor.execute(count_query, params[:-2] if params else [])
        total = cursor.fetchone()[0]
        
        return jsonify({
            'data': entities,
            'total': total,
            'page': page,
            'per_page': per_page,
            'total_pages': (total + per_page - 1) // per_page
        })
    except sqlite3.OperationalError as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/<entity>', methods=['POST'])
@token_required
def create_entity(current_user_id, entity):
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    db = get_db()
    cursor = db.cursor()
    
    entity_map = {
        'colleges': 'colleges',
        'departments': 'departments',
        'professors': 'professors',
        'students': 'students',
        'courses': 'courses',
        'staff': 'staff',
        'classrooms': 'classrooms',
        'schedules': 'courseSchedule',
        'enrollments': 'enrollments',
        'fees': 'tuitionAndFees',
        'libraries': 'libraries',
        'books': 'books',
        'clubs': 'clubs',
        'events': 'events',
        'sports': 'sports',
        'research': 'researchProjects',
        'alumni': 'alumni'
    }
    
    table_name = entity_map.get(entity)
    if not table_name:
        return jsonify({'error': 'Entity not found'}), 404
    
    # Build insert query
    columns = list(data.keys())
    placeholders = ['?' for _ in columns]
    values = list(data.values())
    
    query = f"INSERT INTO {table_name} ({', '.join(columns)}) VALUES ({', '.join(placeholders)})"
    
    try:
        cursor.execute(query, values)
        db.commit()
        return jsonify({
            'id': cursor.lastrowid,
            'message': f'{entity[:-1]} created successfully'
        }), 201
    except sqlite3.IntegrityError as e:
        return jsonify({'error': f'Integrity error: {str(e)}'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/<entity>/<int:id>', methods=['PUT'])
@token_required
def update_entity(current_user_id, entity, id):
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    db = get_db()
    cursor = db.cursor()
    
    # Entity mapping with ID columns
    entity_map = {
        'colleges': ('colleges', 'CollegeID'),
        'departments': ('departments', 'DeptID'),
        'professors': ('professors', 'ProfessorID'),
        'students': ('students', 'StudentID'),
        'courses': ('courses', 'CourseID'),
        'staff': ('staff', 'StaffID'),
        'classrooms': ('classrooms', 'RoomID'),
        'schedules': ('courseSchedule', 'ScheduleID'),
        'enrollments': ('enrollments', 'EnrollmentID'),
        'fees': ('tuitionAndFees', 'FeeID'),
        'libraries': ('libraries', 'LibraryID'),
        'books': ('books', 'BookID'),
        'clubs': ('clubs', 'ClubID'),
        'events': ('events', 'EventID'),
        'sports': ('sports', 'SportID'),
        'research': ('researchProjects', 'ProjectID'),
        'alumni': ('alumni', 'AlumniID')
    }
    
    if entity not in entity_map:
        return jsonify({'error': 'Entity not found'}), 404
    
    table_name, id_column = entity_map[entity]
    
    # Build update query
    set_clauses = [f"{key} = ?" for key in data.keys()]
    values = list(data.values()) + [id]
    
    query = f"UPDATE {table_name} SET {', '.join(set_clauses)} WHERE {id_column} = ?"
    
    try:
        cursor.execute(query, values)
        db.commit()
        if cursor.rowcount == 0:
            return jsonify({'error': 'Entity not found'}), 404
        return jsonify({'message': f'{entity[:-1]} updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/<entity>/<int:id>', methods=['DELETE'])
@token_required
def delete_entity(current_user_id, entity, id):
    db = get_db()
    cursor = db.cursor()
    
    entity_map = {
        'colleges': ('colleges', 'CollegeID'),
        'departments': ('departments', 'DeptID'),
        'professors': ('professors', 'ProfessorID'),
        'students': ('students', 'StudentID'),
        'courses': ('courses', 'CourseID'),
        'staff': ('staff', 'StaffID'),
        'classrooms': ('classrooms', 'RoomID'),
        'schedules': ('courseSchedule', 'ScheduleID'),
        'enrollments': ('enrollments', 'EnrollmentID'),
        'fees': ('tuitionAndFees', 'FeeID'),
        'libraries': ('libraries', 'LibraryID'),
        'books': ('books', 'BookID'),
        'clubs': ('clubs', 'ClubID'),
        'events': ('events', 'EventID'),
        'sports': ('sports', 'SportID'),
        'research': ('researchProjects', 'ProjectID'),
        'alumni': ('alumni', 'AlumniID')
    }
    
    if entity not in entity_map:
        return jsonify({'error': 'Entity not found'}), 404
    
    table_name, id_column = entity_map[entity]
    
    try:
        cursor.execute(f"DELETE FROM {table_name} WHERE {id_column} = ?", (id,))
        db.commit()
        if cursor.rowcount == 0:
            return jsonify({'error': 'Entity not found'}), 404
        return jsonify({'message': f'{entity[:-1]} deleted successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

# Export functionality
@app.route('/api/export/<entity>')
@token_required
def export_entity(current_user_id, entity):
    db = get_db()
    cursor = db.cursor()
    
    entity_map = {
        'students': 'students',
        'professors': 'professors',
        'courses': 'courses',
        'enrollments': 'enrollments',
        'staff': 'staff',
        'clubs': 'clubs',
        'events': 'events'
    }
    
    table_name = entity_map.get(entity)
    if not table_name:
        return jsonify({'error': 'Export not available for this entity'}), 404
    
    try:
        cursor.execute(f"SELECT * FROM {table_name}")
        rows = cursor.fetchall()
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([description[0] for description in cursor.description])
        
        # Write data
        for row in rows:
            writer.writerow(row)
        
        output.seek(0)
        
        return send_file(
            io.BytesIO(output.getvalue().encode('utf-8')),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'{entity}.csv'
        )
    except sqlite3.OperationalError as e:
        return jsonify({'error': 'Table not found'}), 404

# Database maintenance
@app.route('/api/admin/vacuum', methods=['POST'])
@token_required
def vacuum_db(current_user_id):
    try:
        db = get_db()
        db.execute('VACUUM')
        db.commit()
        return jsonify({'message': 'Database vacuum completed successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/backup')
@token_required
def backup_db(current_user_id):
    return send_file(DATABASE, as_attachment=True, download_name='RATSS_backup.db')

if __name__ == '__main__':
    # Initialize database
    if not os.path.exists(DATABASE):
        print("Database not found. Please ensure RATSS.db exists in the current directory.")
    else:
        print("Initializing admin authentication...")
        init_db()
        print("System ready!")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
