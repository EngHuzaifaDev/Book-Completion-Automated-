#!/usr/bin/env python3
"""
Terminal-based book generation workflow using the FastAPI backend.
"""

import requests
import time
import sys
import itertools
import threading
from colorama import init, Fore, Style
import os

# Initialize colorama for Windows/Linux
init(autoreset=True)

# ========== Configuration ==========
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000/api")  # adjust if needed
COOKIE_JAR = requests.cookies.RequestsCookieJar()

# ========== Helper Functions ==========

def print_colored(text, color=Fore.WHITE, end="\n"):
    print(f"{color}{text}{Style.RESET_ALL}", end=end)

def loading_animation(stop_event, message="Processing"):
    """Show a spinner while a task is running."""
    spinner = itertools.cycle(['|', '/', '-', '\\'])
    while not stop_event.is_set():
        sys.stdout.write(f"\r{message} {next(spinner)} ")
        sys.stdout.flush()
        time.sleep(0.1)
    sys.stdout.write("\r" + " " * (len(message) + 2) + "\r")
    sys.stdout.flush()

async def run_with_loading(func, *args, **kwargs):
    """Run a function with a loading animation in a separate thread."""
    stop_event = threading.Event()
    t = threading.Thread(target=loading_animation, args=(stop_event,))
    t.start()
    try:
        result = func(*args, **kwargs)
        return result
    finally:
        stop_event.set()
        t.join()

def api_request(method, endpoint, json=None, params=None):
    """Make an API request, automatically handling session cookies."""
    url = f"{BASE_URL}{endpoint}"
    resp = requests.request(method, url, json=json, params=params, cookies=COOKIE_JAR)
    # Update cookies from response (for session_id)
    COOKIE_JAR.update(resp.cookies)
    resp.raise_for_status()
    return resp.json()

# ========== Authentication ==========

def signup():
    print_colored("\n=== New User Signup ===", Fore.CYAN)
    email = input("Email: ").strip()
    username = input("Username: ").strip()
    password = input("Password: ").strip()
    try:
        data = api_request("POST", "/auth/signup", json={
            "email": email,
            "username": username,
            "password": password
        })
        print_colored(f"✅ Signup successful! You are the {'admin' if data['role'] == 'admin' else 'user'}.", Fore.GREEN)
        # After signup, you are automatically logged in? Actually signup doesn't set session. Need to login.
        # So we'll call login after.
        return True
    except Exception as e:
        print_colored(f"❌ Signup failed: {e}", Fore.RED)
        return False

def login():
    print_colored("\n=== Login ===", Fore.CYAN)
    identifier = input("Email or Username: ").strip()
    password = input("Password: ").strip()
    try:
        api_request("POST", "/auth/login", json={
            "identifier": identifier,
            "password": password
        })
        print_colored("✅ Login successful.", Fore.GREEN)
        return True
    except Exception as e:
        print_colored(f"❌ Login failed: {e}", Fore.RED)
        return False

# ========== Workflow ==========

def create_outline(title, notes):
    print_colored("\n📖 Generating outline...", Fore.MAGENTA)
    start = time.time()
    data = api_request("POST", "/book/outline", json={
        "title": title,
        "notes_before": notes
    })
    elapsed = time.time() - start
    print_colored(f"✅ Outline generated in {elapsed:.2f}s", Fore.GREEN)
    return data

def regenerate_outline(node_id, new_notes):
    print_colored("\n🔄 Regenerating outline with new notes...", Fore.MAGENTA)
    start = time.time()
    data = api_request("PUT", "/book/outline/regenerate", json={
        "node_id": node_id,
        "new_notes_before": new_notes
    })
    elapsed = time.time() - start
    print_colored(f"✅ Outline regenerated in {elapsed:.2f}s", Fore.GREEN)
    return data

def create_chapter(outline_node_id, chapter_index, chapter_title, chapter_notes=""):
    print_colored(f"\n📝 Generating Chapter {chapter_index}: {chapter_title}...", Fore.MAGENTA)
    start = time.time()
    data = api_request("POST", "/book/chapter", json={
        "outline_node_id": outline_node_id,
        "chapter_index": chapter_index,
        "chapter_title": chapter_title,
        "chapter_notes": chapter_notes
    })
    elapsed = time.time() - start
    print_colored(f"✅ Chapter {chapter_index} generated in {elapsed:.2f}s", Fore.GREEN)
    return data

def regenerate_chapter(chapter_node_id, new_notes):
    print_colored(f"\n🔄 Regenerating chapter...", Fore.MAGENTA)
    start = time.time()
    data = api_request("PUT", "/book/chapter/regenerate", json={
        "node_id": chapter_node_id,
        "new_chapter_notes": new_notes
    })
    elapsed = time.time() - start
    print_colored(f"✅ Chapter regenerated in {elapsed:.2f}s", Fore.GREEN)
    return data

def compile_book(outline_node_id, output_file="book.txt"):
    print_colored("\n📚 Compiling book...", Fore.MAGENTA)
    start = time.time()
    url = f"{BASE_URL}/book/compile?outline_node_id={outline_node_id}"
    resp = requests.get(url, cookies=COOKIE_JAR, stream=True)
    resp.raise_for_status()
    with open(output_file, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
            f.write(chunk)
    elapsed = time.time() - start
    print_colored(f"✅ Book compiled and saved as '{output_file}' in {elapsed:.2f}s", Fore.GREEN)
    print_colored("📧 An email notification has been sent to your registered email address.", Fore.CYAN)
    return output_file

def show_outline(outline_data):
    print_colored("\n" + "="*60, Fore.CYAN)
    print_colored(f"BOOK TITLE: {outline_data['title']}", Fore.YELLOW)
    print_colored(f"NOTES USED: {outline_data['notes_before']}", Fore.YELLOW)
    print_colored("\n--- OUTLINE (short preview) ---", Fore.CYAN)
    print(outline_data['outline_short'])
    print_colored("\n--- FULL OUTLINE ---", Fore.CYAN)
    print(outline_data['generated_outline'])
    print_colored(f"\nCHAPTER LIST: {', '.join(outline_data.get('chapters_list', []))}", Fore.GREEN)
    print_colored("="*60, Fore.CYAN)

def show_chapter(chapter_data):
    print_colored("\n" + "-"*40, Fore.BLUE)
    print_colored(f"Chapter {chapter_data['chapter_index']}: {chapter_data['chapter_title']}", Fore.YELLOW)
    print_colored("Short preview:", Fore.CYAN)
    print(chapter_data['chapter_short'])
    print_colored("Full chapter:", Fore.CYAN)
    print(chapter_data['generated_chapter'])
    print_colored("-"*40, Fore.BLUE)

def main():
    print_colored("\n🤖 Welcome to the Automated Book Generation System", Fore.GREEN, end="\n\n")
    
    # 1. Authentication
    while True:
        print_colored("1. Signup (new user)\n2. Login (existing user)", Fore.CYAN)
        choice = input("Choose (1/2): ").strip()
        if choice == "1":
            if signup():
                # After signup, must login
                if not login():
                    continue
                break
        elif choice == "2":
            if login():
                break
        else:
            print_colored("Invalid choice", Fore.RED)
    
    # 2. Get book idea
    print_colored("\n=== Book Idea ===", Fore.CYAN)
    title = input("Book title: ").strip()
    notes = input("Mandatory notes / instructions for the outline: ").strip()
    if not title or not notes:
        print_colored("Title and notes are required.", Fore.RED)
        return
    
    # 3. Generate outline
    outline = create_outline(title, notes)
    outline_node_id = outline['node_id']
    show_outline(outline)
    
    # 4. Outline review / regenerate loop
    while True:
        print_colored("\nOptions for outline:", Fore.YELLOW)
        print("1. Proceed with this outline")
        print("2. Regenerate outline with new notes")
        opt = input("Choose (1/2): ").strip()
        if opt == "1":
            break
        elif opt == "2":
            new_notes = input("Enter new notes for regeneration: ").strip()
            if new_notes:
                outline = regenerate_outline(outline_node_id, new_notes)
                show_outline(outline)
                outline_node_id = outline['node_id']  # same node_id, updated
            else:
                print_colored("Notes cannot be empty. Cancelling regenerate.", Fore.RED)
        else:
            print_colored("Invalid option", Fore.RED)
    
    # 5. Chapter generation
    chapters_list = outline.get('chapters_list', [])
    if not chapters_list:
        print_colored("No chapters extracted from outline. Cannot proceed.", Fore.RED)
        return
    
    print_colored(f"\n📚 We will now generate {len(chapters_list)} chapter(s).", Fore.GREEN)
    chapter_nodes = []  # store {index, node_id, title}
    
    for idx, chap_title in enumerate(chapters_list, start=1):
        print_colored(f"\n=== Chapter {idx}: {chap_title} ===", Fore.CYAN)
        # Generate chapter
        chap = create_chapter(outline_node_id, idx, chap_title, chapter_notes="")
        chapter_node_id = chap['node_id']
        show_chapter(chap)
        chapter_nodes.append({'index': idx, 'node_id': chapter_node_id, 'title': chap_title})
        
        # Regeneration loop for this chapter
        while True:
            print_colored("\nOptions for this chapter:", Fore.YELLOW)
            print("1. Accept and move to next chapter")
            print("2. Regenerate this chapter with new notes")
            opt = input("Choose (1/2): ").strip()
            if opt == "1":
                break
            elif opt == "2":
                new_notes = input("Enter new notes for chapter regeneration: ").strip()
                if new_notes:
                    chap = regenerate_chapter(chapter_node_id, new_notes)
                    show_chapter(chap)
                    # Keep same node_id, but we refresh its content
                else:
                    print_colored("Notes cannot be empty. Cancelling regenerate.", Fore.RED)
            else:
                print_colored("Invalid option", Fore.RED)
    
    # 6. Final compilation
    print_colored("\n📚 All chapters generated. Ready to compile the final book.", Fore.GREEN)
    resp = input("Do you want to compile and download the book? (y/n): ").strip().lower()
    if resp == 'y':
        output_file = f"{title.replace(' ', '_')}.txt"
        compile_book(outline_node_id, output_file)
        print_colored(f"\n🎉 Book '{title}' has been compiled and sent to your email.", Fore.GREEN)
    else:
        print_colored("Compilation skipped. You can compile later via API.", Fore.YELLOW)
    
    print_colored("\nThank you for using the system! Goodbye.", Fore.CYAN)

if __name__ == "__main__":
    main()