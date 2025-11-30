import streamlit as st
import sqlite3
import hashlib
import datetime
import re
from typing import List, Dict, Optional

# Configure the page
st.set_page_config(
    page_title="Secure Notes",
    page_icon="🔒",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1f2937;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #6b7280;
        text-align: center;
        margin-bottom: 2rem;
    }
    .note-card {
        background-color: white;
        border-radius: 0.5rem;
        padding: 1.5rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        transition: all 0.3s ease;
        border-left: 4px solid #3b82f6;
        margin-bottom: 1rem;
    }
    .note-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
    }
    .note-title {
        font-size: 1.25rem;
        font-weight: 600;
        color: #1f2937;
        margin-bottom: 0.5rem;
    }
    .note-content {
        color: #4b5563;
        line-height: 1.5;
        display: -webkit-box;
        -webkit-line-clamp: 3;
        -webkit-box-orient: vertical;
        overflow: hidden;
    }
    .note-date {
        font-size: 0.875rem;
        color: #9ca3af;
        margin-top: 1rem;
    }
    .auth-container {
        max-width: 400px;
        margin: 0 auto;
        padding: 2rem;
        background-color: white;
        border-radius: 0.5rem;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
    }
    .success-message {
        background-color: #d1fae5;
        color: #065f46;
        padding: 0.75rem;
        border-radius: 0.375rem;
        margin-bottom: 1rem;
    }
    .error-message {
        background-color: #fee2e2;
        color: #991b1b;
        padding: 0.75rem;
        border-radius: 0.375rem;
        margin-bottom: 1rem;
    }
    .empty-state {
        text-align: center;
        padding: 3rem 1rem;
        color: #6b7280;
    }
    .empty-state-icon {
        font-size: 4rem;
        margin-bottom: 1rem;
        color: #d1d5db;
    }
    .gradient-text {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .stButton button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)

# Database setup
def init_db():
    conn = sqlite3.connect('secure_notes.db')
    c = conn.cursor()
    
    # Create users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create notes table
    c.execute('''
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()

# Password hashing
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# User authentication functions
def register_user(username, email, password):
    conn = sqlite3.connect('secure_notes.db')
    c = conn.cursor()
    
    try:
        hashed_password = hash_password(password)
        c.execute(
            "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
            (username, email, hashed_password)
        )
        conn.commit()
        return True, "Registration successful!"
    except sqlite3.IntegrityError:
        return False, "Username or email already exists."
    except Exception as e:
        return False, f"An error occurred: {str(e)}"
    finally:
        conn.close()

def login_user(email, password):
    conn = sqlite3.connect('secure_notes.db')
    c = conn.cursor()
    
    hashed_password = hash_password(password)
    c.execute(
        "SELECT id, username FROM users WHERE email = ? AND password = ?",
        (email, hashed_password)
    )
    user = c.fetchone()
    conn.close()
    
    if user:
        return True, {"id": user[0], "username": user[1], "email": email}
    else:
        return False, "Invalid email or password."

# Note management functions
def get_user_notes(user_id):
    conn = sqlite3.connect('secure_notes.db')
    c = conn.cursor()
    
    c.execute(
        "SELECT id, title, content, created_at, updated_at FROM notes WHERE user_id = ? ORDER BY updated_at DESC",
        (user_id,)
    )
    notes = c.fetchall()
    conn.close()
    
    return [
        {
            "id": note[0],
            "title": note[1],
            "content": note[2],
            "created_at": note[3],
            "updated_at": note[4]
        }
        for note in notes
    ]

def create_note(user_id, title, content):
    conn = sqlite3.connect('secure_notes.db')
    c = conn.cursor()
    
    c.execute(
        "INSERT INTO notes (user_id, title, content) VALUES (?, ?, ?)",
        (user_id, title, content)
    )
    conn.commit()
    note_id = c.lastrowid
    conn.close()
    
    return note_id

def update_note(note_id, title, content):
    conn = sqlite3.connect('secure_notes.db')
    c = conn.cursor()
    
    c.execute(
        "UPDATE notes SET title = ?, content = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (title, content, note_id)
    )
    conn.commit()
    conn.close()

def delete_note(note_id):
    conn = sqlite3.connect('secure_notes.db')
    c = conn.cursor()
    
    c.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    conn.commit()
    conn.close()

def search_notes(user_id, query):
    conn = sqlite3.connect('secure_notes.db')
    c = conn.cursor()
    
    c.execute(
        "SELECT id, title, content, created_at, updated_at FROM notes WHERE user_id = ? AND (title LIKE ? OR content LIKE ?) ORDER BY updated_at DESC",
        (user_id, f"%{query}%", f"%{query}%")
    )
    notes = c.fetchall()
    conn.close()
    
    return [
        {
            "id": note[0],
            "title": note[1],
            "content": note[2],
            "created_at": note[3],
            "updated_at": note[4]
        }
        for note in notes
    ]

# Format date for display
def format_date(date_string):
    try:
        date_obj = datetime.datetime.strptime(date_string, "%Y-%m-%d %H:%M:%S")
        return date_obj.strftime("%b %d, %Y")
    except:
        return date_string

def format_relative_time(date_string):
    try:
        date_obj = datetime.datetime.strptime(date_string, "%Y-%m-%d %H:%M:%S")
        now = datetime.datetime.now()
        diff = now - date_obj
        
        if diff.days == 0:
            if diff.seconds < 60:
                return "Just now"
            elif diff.seconds < 3600:
                return f"{diff.seconds // 60}m ago"
            else:
                return f"{diff.seconds // 3600}h ago"
        elif diff.days < 7:
            return f"{diff.days}d ago"
        else:
            return format_date(date_string)
    except:
        return date_string

# Initialize database
init_db()

# Session state initialization
if 'user' not in st.session_state:
    st.session_state.user = None
if 'show_register' not in st.session_state:
    st.session_state.show_register = False
if 'editing_note' not in st.session_state:
    st.session_state.editing_note = None
if 'message' not in st.session_state:
    st.session_state.message = None
if 'message_type' not in st.session_state:
    st.session_state.message_type = None

# Display messages
if st.session_state.message:
    if st.session_state.message_type == "success":
        st.markdown(f'<div class="success-message">{st.session_state.message}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="error-message">{st.session_state.message}</div>', unsafe_allow_html=True)
    
    # Clear message after display
    st.session_state.message = None
    st.session_state.message_type = None

# App header
st.markdown('<h1 class="main-header"><span class="gradient-text">🔒 Secure Notes</span></h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Your private thoughts, securely stored</p>', unsafe_allow_html=True)

# Authentication flow
if not st.session_state.user:
    # Toggle between login and register
    if st.session_state.show_register:
        st.markdown('<div class="auth-container">', unsafe_allow_html=True)
        st.subheader("Create Account")
        
        with st.form("register_form"):
            username = st.text_input("Username", placeholder="Your name")
            email = st.text_input("Email Address", placeholder="you@example.com")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            confirm_password = st.text_input("Confirm Password", type="password", placeholder="••••••••")
            
            col1, col2 = st.columns([3, 1])
            with col1:
                register_submitted = st.form_submit_button("Register")
            with col2:
                back_to_login = st.form_submit_button("Back to Login")
            
            if register_submitted:
                if not username or not email or not password:
                    st.session_state.message = "Please fill in all fields"
                    st.session_state.message_type = "error"
                    st.rerun()
                elif len(password) < 6:
                    st.session_state.message = "Password must be at least 6 characters"
                    st.session_state.message_type = "error"
                    st.rerun()
                elif password != confirm_password:
                    st.session_state.message = "Passwords do not match"
                    st.session_state.message_type = "error"
                    st.rerun()
                elif not re.match(r"[^@]+@[^@]+\.[^@]+", email):
                    st.session_state.message = "Please enter a valid email address"
                    st.session_state.message_type = "error"
                    st.rerun()
                else:
                    success, message = register_user(username, email, password)
                    if success:
                        st.session_state.message = message
                        st.session_state.message_type = "success"
                        st.session_state.show_register = False
                    else:
                        st.session_state.message = message
                        st.session_state.message_type = "error"
                    st.rerun()
            
            if back_to_login:
                st.session_state.show_register = False
                st.rerun()
        
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="auth-container">', unsafe_allow_html=True)
        st.subheader("Welcome Back")
        
        with st.form("login_form"):
            email = st.text_input("Email Address", placeholder="you@example.com")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            
            col1, col2 = st.columns([3, 1])
            with col1:
                login_submitted = st.form_submit_button("Sign In")
            with col2:
                show_register = st.form_submit_button("Create Account")
            
            if login_submitted:
                if not email or not password:
                    st.session_state.message = "Please fill in all fields"
                    st.session_state.message_type = "error"
                    st.rerun()
                else:
                    success, result = login_user(email, password)
                    if success:
                        st.session_state.user = result
                        st.session_state.message = "Login successful!"
                        st.session_state.message_type = "success"
                    else:
                        st.session_state.message = result
                        st.session_state.message_type = "error"
                    st.rerun()
            
            if show_register:
                st.session_state.show_register = True
                st.rerun()
        
        st.markdown('</div>', unsafe_allow_html=True)
else:
    # User is logged in - show notes interface
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.subheader(f"Welcome, {st.session_state.user['username']}!")
    
    with col2:
        if st.button("➕ New Note"):
            st.session_state.editing_note = {"id": None, "title": "", "content": ""}
            st.rerun()
    
    with col3:
        if st.button("🚪 Logout"):
            st.session_state.user = None
            st.session_state.message = "Logged out successfully"
            st.session_state.message_type = "success"
            st.rerun()
    
    # Search and filter
    col1, col2 = st.columns([3, 1])
    
    with col1:
        search_query = st.text_input("Search notes", placeholder="Search by title or content...")
    
    with col2:
        sort_option = st.selectbox("Sort by", ["Newest first", "Oldest first", "Title (A-Z)", "Title (Z-A)"])
    
    # Get and display notes
    if search_query:
        notes = search_notes(st.session_state.user['id'], search_query)
    else:
        notes = get_user_notes(st.session_state.user['id'])
    
    # Sort notes
    if sort_option == "Newest first":
        notes.sort(key=lambda x: x['updated_at'], reverse=True)
    elif sort_option == "Oldest first":
        notes.sort(key=lambda x: x['updated_at'])
    elif sort_option == "Title (A-Z)":
        notes.sort(key=lambda x: x['title'].lower())
    elif sort_option == "Title (Z-A)":
        notes.sort(key=lambda x: x['title'].lower(), reverse=True)
    
    # Display notes or empty state
    if not notes:
        st.markdown('<div class="empty-state">', unsafe_allow_html=True)
        st.markdown('<div class="empty-state-icon">📝</div>', unsafe_allow_html=True)
        st.markdown('<h3>No notes yet</h3>', unsafe_allow_html=True)
        st.markdown('<p>Get started by creating your first secure note</p>', unsafe_allow_html=True)
        if st.button("Create Note"):
            st.session_state.editing_note = {"id": None, "title": "", "content": ""}
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        # Display notes in columns for better responsiveness
        cols = st.columns(2)
        for i, note in enumerate(notes):
            with cols[i % 2]:
                st.markdown(f'''
                <div class="note-card">
                    <div class="note-title">{note['title'] or 'Untitled Note'}</div>
                    <div class="note-content">{note['content'] or 'No content'}</div>
                    <div class="note-date">{format_relative_time(note['updated_at'])}</div>
                </div>
                ''', unsafe_allow_html=True)
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("✏️ Edit", key=f"edit_{note['id']}"):
                        st.session_state.editing_note = note
                        st.rerun()
                with col2:
                    if st.button("🗑️ Delete", key=f"delete_{note['id']}"):
                        delete_note(note['id'])
                        st.session_state.message = "Note deleted successfully"
                        st.session_state.message_type = "success"
                        st.rerun()

    # Note editor modal
    if st.session_state.editing_note is not None:
        st.markdown("---")
        st.subheader("Edit Note" if st.session_state.editing_note['id'] else "New Note")
        
        with st.form("note_form"):
            title = st.text_input(
                "Title", 
                value=st.session_state.editing_note['title'],
                placeholder="Note title"
            )
            content = st.text_area(
                "Content", 
                value=st.session_state.editing_note['content'],
                placeholder="Write your note here...",
                height=200
            )
            
            col1, col2, col3 = st.columns([1, 1, 1])
            
            with col1:
                save_submitted = st.form_submit_button("💾 Save")
            with col2:
                if st.session_state.editing_note['id']:
                    delete_submitted = st.form_submit_button("🗑️ Delete")
                else:
                    delete_submitted = False
            with col3:
                cancel_submitted = st.form_submit_button("❌ Cancel")
            
            if save_submitted:
                if not title:
                    st.session_state.message = "Please enter a title"
                    st.session_state.message_type = "error"
                    st.rerun()
                else:
                    if st.session_state.editing_note['id']:
                        update_note(st.session_state.editing_note['id'], title, content)
                        st.session_state.message = "Note updated successfully"
                    else:
                        create_note(st.session_state.user['id'], title, content)
                        st.session_state.message = "Note created successfully"
                    
                    st.session_state.message_type = "success"
                    st.session_state.editing_note = None
                    st.rerun()
            
            if delete_submitted:
                delete_note(st.session_state.editing_note['id'])
                st.session_state.message = "Note deleted successfully"
                st.session_state.message_type = "success"
                st.session_state.editing_note = None
                st.rerun()
            
            if cancel_submitted:
                st.session_state.editing_note = None
                st.rerun()