from flask import Flask, render_template, flash, url_for, redirect, request
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, PasswordField, DateField, TimeField, IntegerRangeField, SelectField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, EqualTo
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, current_user, login_required
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
import os
from flask import send_file,jsonify
import io
from werkzeug.utils import secure_filename
import pandas as pd
from datetime import datetime,timedelta

# Flask setup
app = Flask(__name__)
app.config['SECRET_KEY'] = "123456789"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///main_task.db'

# Mail configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'hemanthkumar.r2005@gmail.com'
app.config['MAIL_PASSWORD'] = 'mbwvvwququxfabwl'  
app.config['MAIL_DEFAULT_SENDER'] = 'hemanthkumar.r2005@gmail.com'
mail = Mail(app)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = "Please log in to access this page."

# Models
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    task_completed = db.Column(db.Integer, default=0)
    task_not_completed=db.Column(db.Integer, default=0)
    max_streak = db.Column(db.Integer, default=0)
    current_streak = db.Column(db.Integer, default=0)
    due_streak=db.Column(db.Integer, default=0)
    c_streak=db.Column(db.Integer, default=0)
    progress_circle = db.Column(db.Integer, default=0)
    progress_circles_earned = db.Column(db.Integer, default=0)

    lists = db.relationship('List', backref='owner', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class List(db.Model):
    __tablename__ = 'lists'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    sor=db.Column(db.Integer, default=0)

    tasks = db.relationship('Task', backref='list', lazy=True, cascade='all, delete-orphan')

class Task(db.Model):
    __tablename__ = 'tasks'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(200), nullable=False)
    deadline_date = db.Column(db.Date, nullable=False)
    deadline_time = db.Column(db.Time, nullable=False)
    priority = db.Column(db.Integer, nullable=False)
    is_done = db.Column(db.Boolean, default=False)
    is_overdue = db.Column(db.Boolean, default=False)
    list_id = db.Column(db.Integer, db.ForeignKey('lists.id'), nullable=False)
    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "deadline_date": self.deadline_date.strftime('%Y-%m-%d'),  # Format the date
            "deadline_time": self.deadline_time.strftime('%H:%M:%S') if self.deadline_time else None,  # Format the time
            "priority": self.priority,
            "is_done": self.is_done,
            "list_id": self.list_id
        }
with app.app_context():
    db.create_all()

# Login manager user loader
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class SignUpForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired()])
    email = StringField("Email", validators=[DataRequired(),Email()])
    password = PasswordField("Password", validators=[DataRequired(),Length(min=8)])
    confirm_password=PasswordField("Confirm Password", validators=[DataRequired(),EqualTo('password', message="Passwords must match.")])
    submit = SubmitField("Submit")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(),Email()])
    password = PasswordField("Password", validators=[DataRequired(),Length(min=8)])
    submit = SubmitField("Login")

class TaskForm(FlaskForm):
    name = StringField("Task Name", validators=[DataRequired(), Length(min=1, max=250)])
    list_name = SelectField(
        "Select List",
        choices=[],
        validators=[DataRequired()]
    ) 
    deadline_date = DateField("Deadline Date", validators=[DataRequired()], format='%Y-%m-%d')
    deadline_time = TimeField("Deadline Time", validators=[DataRequired()])
    priority = IntegerRangeField("Priority (1 to 10)", default=5) 
    submit = SubmitField("Add Task")

class EditForm(FlaskForm):
    name = StringField("Task Name", validators=[DataRequired(), Length(min=1, max=250)])
    list_name = SelectField(
        "Select List",
        choices=[],
        validators=[DataRequired()]
    ) 
    deadline_date = DateField("Deadline Date", validators=[DataRequired()], format='%Y-%m-%d')
    deadline_time = TimeField("Deadline Time", validators=[DataRequired()])
    priority = IntegerRangeField("Priority (1 to 10)", default=5)
    submit = SubmitField("Save Changes")

class ContactForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(message="Name is required")])
    email = StringField('Email', validators=[DataRequired(message="Email is required"), Email(message="Invalid email address")])
    message = TextAreaField('Query', validators=[DataRequired(message="Query cannot be empty")])
    submit = SubmitField('Send')

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    form = SignUpForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash("Email is already registered.", 'danger')
            return render_template('sign_up.html', form=form)
        new_user = User(name=form.name.data, email=form.email.data)
        new_user.set_password(form.password.data)
        db.session.add(new_user)
        db.session.commit()
        login_user(new_user)
        flash("Account created successfully!", 'success')
        return redirect(url_for('tasks',list_id=" "))
    return render_template('sign_up.html', form=form)

@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        
        if user:
            # Check if the password is correct
            if user.check_password(form.password.data):
                login_user(user)
                return redirect(url_for('tasks',list_id=" "))
            else:
                # Wrong password
                flash("Incorrect password. Please try again.", 'danger')
        else:
            # Account does not exist
            flash("No account found with this email. Please sign up first.", 'warning')
    
    return render_template('login.html', form=form)

from datetime import datetime

from datetime import datetime

@app.route('/tasks/<string:list_id>')
@login_required
def tasks(list_id):
    # Get all lists and tasks for the current user
    user_lists = List.query.filter_by(user_id=current_user.id).all()
    
    # Create a dictionary to store lists and their tasks
    lists_with_tasks = {}

    # Current datetime for comparison
    now = datetime.now()

    # Loop through each list and classify tasks
    for user_list in user_lists:
        tasks = {'overdue': [], 'normal': []}  # Initialize a dict for overdue and normal tasks
        
        for task in user_list.tasks:
            task_deadline = datetime.combine(task.deadline_date, task.deadline_time)
            if not task.is_done:
                if task_deadline < now and not task.is_overdue:
                    # Mark the task as overdue and update user metrics
                    task.is_overdue = True
                    current_user.task_not_completed += 1
                    current_user.c_streak = 0
                    current_user.current_streak = 0
                    current_user.due_streak += 1

                    # Handle progress circle adjustments
                    if current_user.due_streak == 2:
                        if current_user.progress_circles_earned == 0 and current_user.progress_circle > 0:
                            current_user.progress_circle -= 0.25
                        elif current_user.progress_circles_earned > 0:
                            if current_user.progress_circle > 0:
                                current_user.progress_circle -= 0.25
                            else:
                                current_user.progress_circles_earned -= 1
                                current_user.progress_circle = 0.75
                        current_user.due_streak = 0
                    
                    db.session.commit()
                    tasks['overdue'].append(task)  # Add to overdue tasks
                elif task_deadline >= now:
                    tasks['normal'].append(task)  # Add to normal tasks
                else:
                    tasks['overdue'].append(task)  # Already overdue, just add to the list

        # Sort tasks by TaskHub Factor if the list_id matches the current list
        if list_id and str(user_list.id) == list_id:
            def taskhub_factor(task):
                time_left = min(0, (task_deadline - now).total_seconds() / 3600)  # Time left in hours
                return min(1000, task.priority / (1 + time_left))
            tasks['normal'].sort(key=taskhub_factor,reverse=True)  # Sort by TaskHub Factor descending
            user_list.sor=1
        else:
            user_list.sor=0
            

        lists_with_tasks[user_list] = tasks  # Assign the filtered tasks to the list

    # Render the template, passing the lists with tasks
    return render_template(
        'task_list.html', 
        lists=lists_with_tasks
    )



@app.route('/create_list', methods=['POST'])
@login_required
def create_list():
    list_name = request.form.get('list_name')
    if list_name:
        new_list = List(name=list_name, user_id=current_user.id)
        db.session.add(new_list)
        db.session.commit()
    return redirect(url_for('tasks',list_id=" ")) 

@app.route('/add_task', methods=['GET', 'POST'])
@login_required
def add_task():
    form = TaskForm()
    form.list_name.choices = [(lst.id, lst.name) for lst in List.query.filter_by(user_id=current_user.id).all()]
    if form.validate_on_submit():
        new_task = Task(
            title=form.name.data,
            deadline_date=form.deadline_date.data,
            deadline_time=form.deadline_time.data,
            priority=form.priority.data,
            list_id=form.list_name.data
        )
        db.session.add(new_task)
        db.session.commit()
        flash("Task added successfully!", 'success')
        return redirect(url_for('tasks',list_id=" "))
    return render_template('add_task.html', form=form)

@app.route('/edit_task/<int:task_id>', methods=['GET', 'POST'])
@login_required
def edit_task(task_id):
    # Fetch the task to be edited
    task = Task.query.get_or_404(task_id)

    # Ensure the current user owns the task
    if task.list.owner.id != current_user.id:
        flash("You don't have permission to edit this task.", 'danger')
        return redirect(url_for('tasks',list_id=" "))

    # Initialize the form with the current task details
    form = EditForm()
    form.list_name.choices = [(lst.id, lst.name) for lst in List.query.filter_by(user_id=current_user.id).all()]

    # Pre-fill the form with the task's existing data for GET requests
    if request.method == 'GET':
        form.name.data = task.title
        form.list_name.data = task.list_id
        form.deadline_date.data = task.deadline_date
        form.deadline_time.data = task.deadline_time
        form.priority.data = task.priority

    # Handle form submission for POST requests
    if form.validate_on_submit():
        # Update the task with the new data
        task.title = form.name.data
        task.list_id = form.list_name.data
        task.deadline_date = form.deadline_date.data
        task.deadline_time = form.deadline_time.data
        task.priority = form.priority.data

        # Commit changes to the database
        db.session.commit()
        return redirect(url_for('tasks',list_id=" "))

    # Render the edit task page
    return render_template('edit_task.html', form=form, task=task)




@app.route('/contact', methods=['GET', 'POST'])
def contact():
    """Contact form for user queries."""
    form = ContactForm()
    if form.validate_on_submit():
        msg = Message(
            f"Query from {form.name.data}",
            sender=form.email.data,
            recipients=[app.config['MAIL_USERNAME']]
        )
        msg.body = form.message.data
        try:
            mail.send(msg)
            flash("Your query has been sent successfully. We will get back to you soon!", "success")
            return redirect(url_for('contact'))
        except Exception as e:
            flash("An error occurred while sending your query. Please try again later.", "danger")
            app.logger.error(f"Email sending failed: {e}")
    return render_template('contact.html', form=form)

@app.route('/mark_done/<int:task_id>', methods=['POST'])
def mark_done(task_id):
    task = Task.query.get(task_id)
    if task:
        task.is_done = True
        current_user.due_streak=0
        current_user.task_completed=current_user.task_completed+1
        current_user.c_streak=current_user.c_streak+1
        current_user.current_streak=current_user.current_streak+1
        if current_user.current_streak>current_user.max_streak:
            current_user.max_streak=current_user.current_streak
        if current_user.c_streak==4:
            current_user.progress_circle=current_user.progress_circle+0.25
            current_user.c_streak=0
        if current_user.progress_circle>=1:
            current_user.progress_circles_earned=current_user.progress_circles_earned+1
            current_user.progress_circle=current_user.progress_circle-1
        
        db.session.commit()  # Save changes to the database
        return jsonify({"status": "success", "task": task.to_dict()})  # Send response with updated task
    return jsonify({"status": "error", "message": "Task not found"}), 404


@app.route('/delete_task/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    task = Task.query.get(task_id)
    if task:
        db.session.delete(task)
        db.session.commit()  # Commit the delete operation
        return jsonify({"status": "success", "message": "Task deleted"})
    return jsonify({"status": "error", "message": "Task not found"}), 404

@app.route('/send_csv/<int:list_id>', methods=['GET','POST'])
@login_required
def send_csv(list_id):
    task_list = List.query.get_or_404(list_id)
    if task_list.owner != current_user:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('tasks',list_id=" "))

    tasks = [[t.title, t.deadline_date, t.deadline_time, t.priority] for t in task_list.tasks]
    df = pd.DataFrame(tasks, columns=['Task', 'Deadline Date', 'Deadline Time', 'Priority'])
    csv_filename = f"{task_list.name}_tasks.csv"
    csv_filepath = os.path.join('tmp', csv_filename)
    os.makedirs('tmp', exist_ok=True)
    df.to_csv(csv_filepath, index=False)

    msg = Message(f"Task List: {task_list.name}", recipients=[current_user.email])
    msg.body = f"Please find attached the CSV file for the '{task_list.name}' task list."
    with open(csv_filepath, 'rb') as f:
        msg.attach(csv_filename, 'text/csv', f.read())
    mail.send(msg)
    os.remove(csv_filepath)

    flash('Task list sent via email.', 'success')
    return redirect(url_for('tasks',list_id=" "))

@app.route('/move_task_list/<int:list_id>', methods=['POST'])
@login_required
def move_task_list(list_id):
    # Get the original list and the target list
    original_list = List.query.get_or_404(list_id)
    new_list_id = request.form['new_list_id']
    new_list = List.query.get_or_404(new_list_id)

    # Prevent moving to the same list
    if original_list.id == new_list.id:
        flash('The tasks are already in this list.', 'info')
        return redirect(url_for('tasks',list_id=" "))

    # Update all tasks in the original list to belong to the new list
    for task in original_list.tasks:
        task.list_id = new_list.id  # Move the task to the new list

    db.session.commit()

    flash(f'All tasks have been moved from "{original_list.name}" to "{new_list.name}".', 'success')
    return redirect(url_for('tasks',list_id=" "))

@app.route('/delete_list/<int:list_id>', methods=['DELETE'])
@login_required
def delete_list(list_id):
    # Fetch the list by ID
    task_list = List.query.get(list_id)
    if not task_list:
        return jsonify({'status': 'error', 'message': 'List not found'}), 404
    list_name = task_list.name
    # Delete the list and its tasks
    db.session.delete(task_list)
    db.session.commit()

    return jsonify({
        'status': 'success',
        'message': f'The list "{list_name}" has been deleted successfully.'
    }), 200

@app.route('/profile')
@login_required
def profile():
    task_com=current_user.task_completed
    task_incom=current_user.task_not_completed
    if (task_com+task_incom)==0:
        comp_percent=0
    else:
        comp_percent=round((task_com/(task_com+task_incom))*100)
    pro_earned=current_user.progress_circles_earned
    pro_level=int((current_user.progress_circle)*100)
    streak=current_user.max_streak
    return render_template('profile.html',
    name=current_user.name,
    task_com=task_com,
    comp_percent=comp_percent,
    pro_earned=pro_earned,
pro_level=pro_level,
streak=streak
    )

def notify_users_based_on_deadline():
    now = datetime.now()
    
    # Query tasks where is_overdue is False
    tasks = Task.query.filter_by(is_overdue=False).all()

    for task in tasks:
        # Calculate the exact time remaining for the task deadline
        deadline = datetime.combine(task.deadline_date, task.deadline_time)
        time_remaining = deadline - now

        # Determine when to send emails
        if time_remaining == timedelta(days=3):
            subject = "Reminder: Task Deadline in 3 Days"
        elif time_remaining == timedelta(days=1):
            subject = "Reminder: Task Deadline in 1 Day"
        elif time_remaining == timedelta(hours=3):
            subject = "Critical: Task Deadline in 3 Hours"
        else:
            continue  # Skip tasks that do not match the conditions

        # Prepare email details
        user = task.list.owner  # Get the task's owner via list relationship
        recipient = user.email
        body = f"""
        Hi {user.name},

        This is a reminder for your task:
        Title: {task.title}
        Deadline: {task.deadline_date} {task.deadline_time}

        Please ensure it is completed before the deadline.

        Regards,
        TaskHub
        """
        # Send email
        msg = Message(subject, recipients=[recipient], body=body)
        mail.send(msg)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True)
