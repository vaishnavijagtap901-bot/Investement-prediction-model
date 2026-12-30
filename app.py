import os, csv, io
from datetime import date, datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, abort, Response
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from sqlalchemy import or_
from config import Config
from models import db, User, Team, Client, ComplianceTask, TaskUpdate, OfficeReport, ReminderLog, AuditLog
from whatsapp import send_template_message, log_reminder

app = Flask(__name__); app.config.from_object(Config); db.init_app(app)
login_manager = LoginManager(app); login_manager.login_view = 'login'; login_manager.login_message = 'Please log in to continue.'
@login_manager.user_loader
def load_user(user_id): return db.session.get(User, int(user_id))

STATUSES = ['Not Started','In Progress','Documents Pending','Submitted to CA','Changes Required','Approved','Completed','Overdue']
def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != 'admin': abort(403)
        return fn(*args, **kwargs)
    return wrapped

def can_access_client(client):
    return current_user.role == 'admin' or (client.team_id == current_user.team_id and (client.assigned_user_id == current_user.id or current_user.team_id is not None))
def can_access_task(task):
    return current_user.role == 'admin' or task.assigned_user_id == current_user.id or (task.client.team_id == current_user.team_id and current_user.team_id is not None)
def audit(action, details=''):
    db.session.add(AuditLog(user_id=current_user.id if current_user.is_authenticated else None, action=action, details=details))

@app.route('/')
def home(): return redirect(url_for('dashboard') if current_user.is_authenticated else url_for('login'))
@app.route('/login', methods=['GET','POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('dashboard'))
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username','').strip(), active=True).first()
        if user and user.check_password(request.form.get('password','')):
            login_user(user); audit('Login'); db.session.commit(); return redirect(url_for('dashboard'))
        flash('Invalid username or password.','danger')
    return render_template('login.html')
@app.route('/logout')
@login_required
def logout():
    audit('Logout'); db.session.commit(); logout_user(); return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    clients_q = Client.query if current_user.role == 'admin' else Client.query.filter_by(team_id=current_user.team_id)
    tasks_q = ComplianceTask.query if current_user.role == 'admin' else ComplianceTask.query.join(Client).filter(Client.team_id == current_user.team_id)
    clients = clients_q.count(); tasks = tasks_q.all(); today = date.today()
    upcoming = [t for t in tasks if t.due_date >= today and t.due_date <= today+timedelta(days=7) and t.status not in ['Completed','Approved']]
    overdue = [t for t in tasks if t.due_date < today and t.status not in ['Completed','Approved']]
    pending_reports = OfficeReport.query.filter_by(status='Pending Approval').count() if current_user.role == 'admin' else OfficeReport.query.filter_by(created_by_id=current_user.id).count()
    return render_template('dashboard.html', client_count=clients, task_count=len(tasks), upcoming=upcoming[:8], overdue=overdue[:8], pending_reports=pending_reports, teams=Team.query.count() if current_user.role=='admin' else None)

@app.route('/teams', methods=['GET','POST'])
@admin_required
def teams():
    if request.method == 'POST':
        name=request.form.get('name','').strip()
        if name and not Team.query.filter_by(name=name).first():
            db.session.add(Team(name=name, description=request.form.get('description','').strip())); audit('Create team',name); db.session.commit(); flash('Team created.','success')
        else: flash('Enter a unique team name.','warning')
        return redirect(url_for('teams'))
    return render_template('teams.html', teams=Team.query.order_by(Team.name).all())

@app.route('/staff', methods=['GET','POST'])
@admin_required
def staff():
    if request.method == 'POST':
        username=request.form.get('username','').strip(); password=request.form.get('password','')
        if not username or len(password)<8 or User.query.filter_by(username=username).first():
            flash('Use a unique username and password of at least 8 characters.','danger')
        else:
            u=User(full_name=request.form.get('full_name','').strip(),username=username,role='staff',team_id=request.form.get('team_id') or None,phone=request.form.get('phone','').strip())
            u.set_password(password); db.session.add(u); audit('Create staff account',username); db.session.commit(); flash('Staff account created.','success')
        return redirect(url_for('staff'))
    return render_template('staff.html', users=User.query.filter_by(role='staff').all(), teams=Team.query.all())

@app.route('/staff/<int:user_id>/toggle', methods=['POST'])
@admin_required
def toggle_staff(user_id):
    u=User.query.get_or_404(user_id); u.active=not u.active; audit('Change staff active status',u.username); db.session.commit(); flash('Staff account updated.','success'); return redirect(url_for('staff'))

@app.route('/clients', methods=['GET','POST'])
@login_required
def clients():
    if request.method=='POST':
        if current_user.role!='admin': abort(403)
        name=request.form.get('name','').strip(); code=request.form.get('client_code','').strip()
        if not name or not code or Client.query.filter_by(client_code=code).first(): flash('Client name and unique client code are required.','danger')
        else:
            c=Client(client_code=code,name=name,phone=request.form.get('phone','').strip(),email=request.form.get('email','').strip(),category=request.form.get('category','Business'),gstin=request.form.get('gstin','').strip(),team_id=request.form.get('team_id') or None,assigned_user_id=request.form.get('assigned_user_id') or None,notes=request.form.get('notes','').strip())
            db.session.add(c); audit('Create client',f'{code} - {name}'); db.session.commit(); flash('Client added.','success')
        return redirect(url_for('clients'))
    q=Client.query
    if current_user.role!='admin': q=q.filter_by(team_id=current_user.team_id)
    search=request.args.get('q','').strip()
    if search: q=q.filter(or_(Client.name.ilike(f'%{search}%'),Client.client_code.ilike(f'%{search}%'),Client.gstin.ilike(f'%{search}%')))
    return render_template('clients.html', clients=q.order_by(Client.name).all(), teams=Team.query.all(), staff=User.query.filter_by(role='staff',active=True).all())

@app.route('/clients/<int:client_id>/assign', methods=['POST'])
@admin_required
def assign_client(client_id):
    c=Client.query.get_or_404(client_id); c.team_id=request.form.get('team_id') or None; c.assigned_user_id=request.form.get('assigned_user_id') or None
    audit('Assign client',f'{c.client_code} to team {c.team_id}, staff {c.assigned_user_id}'); db.session.commit(); flash('Client assignment updated.','success'); return redirect(url_for('clients'))

@app.route('/tasks', methods=['GET','POST'])
@login_required
def tasks():
    if request.method=='POST':
        if current_user.role!='admin': abort(403)
        c=Client.query.get_or_404(request.form.get('client_id',type=int))
        if not can_access_client(c): abort(403)
        due=date.fromisoformat(request.form.get('due_date'))
        t=ComplianceTask(client_id=c.id,title=request.form.get('title','').strip(),task_type=request.form.get('task_type','GST'),due_date=due,assigned_user_id=request.form.get('assigned_user_id') or c.assigned_user_id,reminder_days=request.form.get('reminder_days',3,type=int))
        db.session.add(t); audit('Create compliance task',f'{c.client_code}: {t.title}'); db.session.commit(); flash('Compliance task created.','success'); return redirect(url_for('tasks'))
    q=ComplianceTask.query.join(Client)
    if current_user.role!='admin': q=q.filter(Client.team_id==current_user.team_id)
    return render_template('tasks.html',tasks=q.order_by(ComplianceTask.due_date).all(),clients=Client.query.all() if current_user.role=='admin' else Client.query.filter_by(team_id=current_user.team_id).all(),staff=User.query.filter_by(role='staff',active=True).all(),statuses=STATUSES)

@app.route('/tasks/<int:task_id>/status',methods=['POST'])
@login_required
def update_task(task_id):
    t=ComplianceTask.query.get_or_404(task_id)
    if not can_access_task(t): abort(403)
    new=request.form.get('status')
    if new not in STATUSES: abort(400)
    old=t.status; t.status=new; db.session.add(TaskUpdate(task_id=t.id,user_id=current_user.id,old_status=old,new_status=new,note=request.form.get('note','').strip())); audit('Update task status',f'{t.title}: {old} -> {new}'); db.session.commit(); flash('Task status updated.','success'); return redirect(url_for('tasks'))

@app.route('/reports',methods=['GET','POST'])
@login_required
def reports():
    if request.method=='POST':
        content=request.form.get('content','').strip()
        if not content: flash('Please enter report details.','warning')
        else:
            r=OfficeReport(title=request.form.get('title','').strip() or 'Team Work Report',report_type=request.form.get('report_type','Client Work'),content=content,created_by_id=current_user.id)
            db.session.add(r); audit('Submit report',r.title); db.session.commit(); flash('Report submitted for CA review.','success')
        return redirect(url_for('reports'))
    q=OfficeReport.query if current_user.role=='admin' else OfficeReport.query.filter_by(created_by_id=current_user.id)
    return render_template('reports.html',reports=q.order_by(OfficeReport.created_at.desc()).all())

@app.route('/reports/<int:report_id>/review',methods=['POST'])
@admin_required
def review_report(report_id):
    r=OfficeReport.query.get_or_404(report_id); decision=request.form.get('decision')
    if decision not in ['Approved','Changes Required']: abort(400)
    r.status=decision; r.ca_comment=request.form.get('comment','').strip(); r.reviewed_at=datetime.utcnow(); audit('Review report',f'{r.title}: {decision}'); db.session.commit(); flash('Report review saved.','success'); return redirect(url_for('reports'))

@app.route('/reports/export.csv')
@login_required
def export_csv():
    output=io.StringIO(); writer=csv.writer(output); writer.writerow(['Client Code','Client','Task','Type','Due Date','Status','Team','Assigned Employee'])
    q=ComplianceTask.query.join(Client)
    if current_user.role!='admin': q=q.filter(Client.team_id==current_user.team_id)
    for t in q.all(): writer.writerow([t.client.client_code,t.client.name,t.title,t.task_type,t.due_date.isoformat(),t.status,t.client.team.name if t.client.team else '',t.assigned_user.full_name if t.assigned_user else ''])
    return Response(output.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=finai_compliance_report.csv'})

@app.route('/reminders')
@login_required
def reminders():
    q=ReminderLog.query.join(ComplianceTask).join(Client)
    if current_user.role!='admin': q=q.filter(Client.team_id==current_user.team_id)
    return render_template('reminders.html',logs=q.order_by(ReminderLog.created_at.desc()).limit(200).all())

@app.cli.command('send-reminders')
def send_reminders_command():
    """Send due-soon reminders; schedule this command using Windows Task Scheduler."""
    today=date.today(); tasks=ComplianceTask.query.filter(ComplianceTask.due_date>=today,ComplianceTask.status.notin_(['Completed','Approved'])).all()
    ca_numbers=[x.strip() for x in app.config.get('CA_WHATSAPP_NUMBERS','').split(',') if x.strip()]
    for task in tasks:
        days=(task.due_date-today).days
        if days>task.reminder_days or task.last_reminded_on==today: continue
        recipients=[]
        if task.assigned_user and task.assigned_user.phone: recipients.append(task.assigned_user.phone)
        recipients.extend(ca_numbers)
        for number in dict.fromkeys(recipients):
            ok,detail=send_template_message(number,task); log_reminder(task,number,ok,detail)
        task.last_reminded_on=today
    db.session.commit(); print(f'Checked {len(tasks)} tasks. Review Reminder Logs for delivery results.')

@app.cli.command('create-admin')
def create_admin_command():
    """Create the first CA admin account interactively."""
    username=input('CA admin username: ').strip(); name=input('CA full name: ').strip(); password=input('Password (minimum 12 characters): ')
    if len(password)<12: print('Password must contain at least 12 characters.'); return
    if User.query.filter_by(username=username).first(): print('Username already exists.'); return
    user=User(username=username,full_name=name,role='admin'); user.set_password(password); db.session.add(user); db.session.commit(); print('CA admin created successfully.')

@app.cli.command('init-db')
def init_db_command():
    db.create_all(); print('Database tables created.')

@app.errorhandler(403)
def forbidden(e): return render_template('error.html',code=403,message='You do not have permission to access this page.'),403
@app.errorhandler(404)
def not_found(e): return render_template('error.html',code=404,message='The requested record was not found.'),404

if __name__=='__main__':
    with app.app_context(): db.create_all()
    app.run(debug=True)
