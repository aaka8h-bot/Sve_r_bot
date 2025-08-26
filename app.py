from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from functools import wraps
from database.db import db
from config import ADMINS
import os
import asyncio
from TechVJ.broadcast import broadcast_messages
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

# Admin authentication decorator
def admin_required(f):
    @wraps(f)
    async def decorated_function(*args, **kwargs):
        if 'admin_id' not in session or session['admin_id'] not in ADMINS:
            return redirect(url_for('login'))
        return await f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
async def login():
    if request.method == 'POST':
        admin_id = int(request.form.get('admin_id'))
        if admin_id in ADMINS:
            session['admin_id'] = admin_id
            return redirect(url_for('dashboard'))
        flash('Invalid admin ID')
    return render_template('login.html')

@app.route('/dashboard')
@admin_required
async def dashboard():
    total_users = await db.total_users_count()
    users = await db.get_all_users()
    active_sessions = sum(1 for user in await users.to_list(length=None) if user.get('session'))
    
    stats = {
        'total_users': total_users,
        'active_sessions': active_sessions,
    }
    return render_template('dashboard.html', stats=stats)

@app.route('/users')
@admin_required
async def users():
    users_list = await db.get_all_users()
    users_data = await users_list.to_list(length=None)
    return render_template('users.html', users=users_data)

@app.route('/broadcast', methods=['GET', 'POST'])
@admin_required
async def broadcast():
    if request.method == 'POST':
        message = request.form.get('message')
        users = await db.get_all_users()
        success = 0
        failed = 0
        
        async for user in users:
            try:
                result = await broadcast_messages(user['id'], message)
                if result[0]:
                    success += 1
                else:
                    failed += 1
            except:
                failed += 1
        
        flash(f'Broadcast completed. Success: {success}, Failed: {failed}')
        return redirect(url_for('broadcast'))
    
    return render_template('broadcast.html')

@app.route('/settings')
@admin_required
async def settings():
    return render_template('settings.html')

@app.route('/api/delete_user/<int:user_id>', methods=['POST'])
@admin_required
async def delete_user(user_id):
    await db.delete_user(user_id)
    return jsonify({'success': True})

@app.route('/api/revoke_session/<int:user_id>', methods=['POST'])
@admin_required
async def revoke_session(user_id):
    await db.set_session(user_id, None)
    return jsonify({'success': True})

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == "__main__":
    app.run(debug=True)
