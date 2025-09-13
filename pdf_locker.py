#!/usr/bin/env python3
"""
PDF File Locker Tool
A secure tool to password-protect and unlock PDF files
"""

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.ttk import Style
import PyPDF2
import pikepdf
from pathlib import Path
import threading
import hashlib
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

class PDFLocker:
    def __init__(self):
        self.root = tk.Tk()
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the modern UI"""
        self.root.title("🔒 PDF File Locker")
        self.root.geometry("800x600")
        self.root.configure(bg='#f8f9fa')
        
        # Configure style
        style = Style()
        style.theme_use('clam')
        
        # Configure custom styles
        style.configure('Title.TLabel', 
                       font=('Segoe UI', 20, 'bold'),
                       background='#f8f9fa',
                       foreground='#2d3748')
        
        style.configure('Heading.TLabel',
                       font=('Segoe UI', 12, 'bold'),
                       background='#f8f9fa',
                       foreground='#4a5568')
        
        style.configure('Custom.TButton',
                       font=('Segoe UI', 10, 'bold'),
                       relief='flat',
                       borderwidth=0)
        
        # Main container
        main_frame = ttk.Frame(self.root, padding="30")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="🔒 PDF File Locker", style='Title.TLabel')
        title_label.pack(pady=(0, 10))
        
        subtitle_label = ttk.Label(main_frame, text="Secure your PDF documents with password protection",
                                 font=('Segoe UI', 10), background='#f8f9fa', foreground='#718096')
        subtitle_label.pack(pady=(0, 30))
        
        # Notebook for tabs
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        # Lock PDF Tab
        self.lock_frame = ttk.Frame(self.notebook, padding="20")
        self.notebook.add(self.lock_frame, text="🔒 Lock PDF")
        self.setup_lock_tab()
        
        # Unlock PDF Tab
        self.unlock_frame = ttk.Frame(self.notebook, padding="20")
        self.notebook.add(self.unlock_frame, text="🔓 Unlock PDF")
        self.setup_unlock_tab()
        
        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var,
                              font=('Segoe UI', 9), background='#e2e8f0',
                              foreground='#4a5568', relief='sunken')
        status_bar.pack(fill=tk.X, pady=(10, 0))
        
    def setup_lock_tab(self):
        """Setup the lock PDF tab"""
        # File selection
        file_frame = ttk.LabelFrame(self.lock_frame, text="Select PDF File", padding="15")
        file_frame.pack(fill=tk.X, pady=(0, 20))
        
        self.lock_file_var = tk.StringVar()
        ttk.Label(file_frame, text="PDF File:").pack(anchor=tk.W)
        
        file_entry_frame = ttk.Frame(file_frame)
        file_entry_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.lock_file_entry = ttk.Entry(file_entry_frame, textvariable=self.lock_file_var,
                                        font=('Segoe UI', 10), state='readonly')
        self.lock_file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        browse_btn = ttk.Button(file_entry_frame, text="Browse",
                               command=self.browse_lock_file, style='Custom.TButton')
        browse_btn.pack(side=tk.RIGHT, padx=(10, 0))
        
        # Password section
        password_frame = ttk.LabelFrame(self.lock_frame, text="Set Password", padding="15")
        password_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(password_frame, text="Password:").pack(anchor=tk.W)
        self.lock_password_var = tk.StringVar()
        self.lock_password_entry = ttk.Entry(password_frame, textvariable=self.lock_password_var,
                                           show="*", font=('Segoe UI', 10))
        self.lock_password_entry.pack(fill=tk.X, pady=(5, 10))
        self.lock_password_entry.bind('<KeyRelease>', self.check_password_strength)
        
        # Password strength indicator
        self.strength_frame = ttk.Frame(password_frame)
        self.strength_frame.pack(fill=tk.X)
        
        self.strength_var = tk.StringVar()
        self.strength_label = ttk.Label(self.strength_frame, textvariable=self.strength_var,
                                       font=('Segoe UI', 9))
        self.strength_label.pack(anchor=tk.W)
        
        # Progress bar
        self.lock_progress = ttk.Progressbar(self.lock_frame, mode='indeterminate')
        
        # Lock button
        self.lock_btn = ttk.Button(self.lock_frame, text="🔒 Lock PDF",
                                  command=self.lock_pdf_threaded, style='Custom.TButton')
        self.lock_btn.pack(pady=20)
        
    def setup_unlock_tab(self):
        """Setup the unlock PDF tab"""
        # File selection
        file_frame = ttk.LabelFrame(self.unlock_frame, text="Select Locked PDF File", padding="15")
        file_frame.pack(fill=tk.X, pady=(0, 20))
        
        self.unlock_file_var = tk.StringVar()
        ttk.Label(file_frame, text="Locked PDF File:").pack(anchor=tk.W)
        
        file_entry_frame = ttk.Frame(file_frame)
        file_entry_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.unlock_file_entry = ttk.Entry(file_entry_frame, textvariable=self.unlock_file_var,
                                          font=('Segoe UI', 10), state='readonly')
        self.unlock_file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        browse_btn = ttk.Button(file_entry_frame, text="Browse",
                               command=self.browse_unlock_file, style='Custom.TButton')
        browse_btn.pack(side=tk.RIGHT, padx=(10, 0))
        
        # Password section
        password_frame = ttk.LabelFrame(self.unlock_frame, text="Enter Password", padding="15")
        password_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(password_frame, text="Password:").pack(anchor=tk.W)
        self.unlock_password_var = tk.StringVar()
        self.unlock_password_entry = ttk.Entry(password_frame, textvariable=self.unlock_password_var,
                                             show="*", font=('Segoe UI', 10))
        self.unlock_password_entry.pack(fill=tk.X, pady=(5, 0))
        
        # Progress bar
        self.unlock_progress = ttk.Progressbar(self.unlock_frame, mode='indeterminate')
        
        # Unlock button
        self.unlock_btn = ttk.Button(self.unlock_frame, text="🔓 Unlock PDF",
                                    command=self.unlock_pdf_threaded, style='Custom.TButton')
        self.unlock_btn.pack(pady=20)
        
    def browse_lock_file(self):
        """Browse for PDF file to lock"""
        filename = filedialog.askopenfilename(
            title="Select PDF file to lock",
            filetypes=[("PDF files", "*.pdf")]
        )
        if filename:
            self.lock_file_var.set(filename)
            
    def browse_unlock_file(self):
        """Browse for PDF file to unlock"""
        filename = filedialog.askopenfilename(
            title="Select locked PDF file",
            filetypes=[("PDF files", "*.pdf")]
        )
        if filename:
            self.unlock_file_var.set(filename)
            
    def check_password_strength(self, event=None):
        """Check password strength and update indicator"""
        password = self.lock_password_var.get()
        strength = self.calculate_password_strength(password)
        
        if not password:
            self.strength_var.set("")
        elif strength < 30:
            self.strength_var.set("Weak password - Use at least 8 characters with mixed case, numbers, and symbols")
            self.strength_label.configure(foreground='#e53e3e')
        elif strength < 60:
            self.strength_var.set("Medium strength - Consider adding more complexity")
            self.strength_label.configure(foreground='#dd6b20')
        else:
            self.strength_var.set("Strong password - Good security level")
            self.strength_label.configure(foreground='#38a169')
            
    def calculate_password_strength(self, password):
        """Calculate password strength score (0-100)"""
        if not password:
            return 0
            
        score = 0
        
        # Length bonus
        if len(password) >= 8:
            score += 25
        if len(password) >= 12:
            score += 15
        if len(password) >= 16:
            score += 10
            
        # Character variety
        if any(c.islower() for c in password):
            score += 10
        if any(c.isupper() for c in password):
            score += 10
        if any(c.isdigit() for c in password):
            score += 15
        if any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
            score += 15
            
        return min(score, 100)
        
    def lock_pdf_threaded(self):
        """Lock PDF in a separate thread"""
        thread = threading.Thread(target=self.lock_pdf)
        thread.daemon = True
        thread.start()
        
    def lock_pdf(self):
        """Lock PDF with password protection"""
        input_file = self.lock_file_var.get()
        password = self.lock_password_var.get()
        
        if not input_file:
            messagebox.showerror("Error", "Please select a PDF file to lock")
            return
            
        if not password:
            messagebox.showerror("Error", "Please enter a password")
            return
            
        if len(password) < 6:
            messagebox.showerror("Error", "Password must be at least 6 characters long")
            return
            
        try:
            # Update UI
            self.root.after(0, self.update_lock_ui_start)
            
            # Generate output filename
            input_path = Path(input_file)
            output_file = input_path.parent / f"{input_path.stem}_protected.pdf"
            
            # Method 1: Using pikepdf (recommended)
            self.lock_with_pikepdf(input_file, str(output_file), password)
            
            # Update UI and show success
            self.root.after(0, lambda: self.update_lock_ui_complete(str(output_file)))
            
        except Exception as e:
            # Try alternative method with PyPDF2
            try:
                self.lock_with_pypdf2(input_file, str(output_file), password)
                self.root.after(0, lambda: self.update_lock_ui_complete(str(output_file)))
            except Exception as e2:
                self.root.after(0, lambda: self.update_lock_ui_error(str(e2)))
                
    def lock_with_pikepdf(self, input_file, output_file, password):
        """Lock PDF using pikepdf library"""
        with pikepdf.open(input_file) as pdf:
            pdf.save(output_file, encryption=pikepdf.Encryption(user=password, owner=password))
            
    def lock_with_pypdf2(self, input_file, output_file, password):
        """Lock PDF using PyPDF2 library (fallback method)"""
        with open(input_file, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            writer = PyPDF2.PdfWriter()
            
            # Copy all pages
            for page in reader.pages:
                writer.add_page(page)
                
            # Encrypt the PDF
            writer.encrypt(password)
            
            # Save encrypted PDF
            with open(output_file, 'wb') as output:
                writer.write(output)
                
    def unlock_pdf_threaded(self):
        """Unlock PDF in a separate thread"""
        thread = threading.Thread(target=self.unlock_pdf)
        thread.daemon = True
        thread.start()
        
    def unlock_pdf(self):
        """Unlock password-protected PDF"""
        input_file = self.unlock_file_var.get()
        password = self.unlock_password_var.get()
        
        if not input_file:
            messagebox.showerror("Error", "Please select a locked PDF file")
            return
            
        if not password:
            messagebox.showerror("Error", "Please enter the password")
            return
            
        try:
            # Update UI
            self.root.after(0, self.update_unlock_ui_start)
            
            # Generate output filename
            input_path = Path(input_file)
            if "_protected" in input_path.stem:
                output_name = input_path.stem.replace("_protected", "_unlocked")
            else:
                output_name = f"{input_path.stem}_unlocked"
            output_file = input_path.parent / f"{output_name}.pdf"
            
            # Method 1: Using pikepdf
            self.unlock_with_pikepdf(input_file, str(output_file), password)
            
            # Update UI and show success
            self.root.after(0, lambda: self.update_unlock_ui_complete(str(output_file)))
            
        except Exception as e:
            # Try alternative method with PyPDF2
            try:
                self.unlock_with_pypdf2(input_file, str(output_file), password)
                self.root.after(0, lambda: self.update_unlock_ui_complete(str(output_file)))
            except Exception as e2:
                self.root.after(0, lambda: self.update_unlock_ui_error("Invalid password or corrupted file"))
                
    def unlock_with_pikepdf(self, input_file, output_file, password):
        """Unlock PDF using pikepdf library"""
        with pikepdf.open(input_file, password=password) as pdf:
            pdf.save(output_file)
            
    def unlock_with_pypdf2(self, input_file, output_file, password):
        """Unlock PDF using PyPDF2 library (fallback method)"""
        with open(input_file, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            
            # Check if PDF is encrypted
            if reader.is_encrypted:
                # Try to decrypt
                if not reader.decrypt(password):
                    raise Exception("Invalid password")
                    
            writer = PyPDF2.PdfWriter()
            
            # Copy all pages
            for page in reader.pages:
                writer.add_page(page)
                
            # Save unlocked PDF
            with open(output_file, 'wb') as output:
                writer.write(output)
                
    def update_lock_ui_start(self):
        """Update UI when locking starts"""
        self.lock_btn.configure(state='disabled', text='🔄 Locking PDF...')
        self.lock_progress.pack(pady=(0, 20))
        self.lock_progress.start(10)
        self.status_var.set("Locking PDF file...")
        
    def update_lock_ui_complete(self, output_file):
        """Update UI when locking completes"""
        self.lock_btn.configure(state='normal', text='🔒 Lock PDF')
        self.lock_progress.stop()
        self.lock_progress.pack_forget()
        self.status_var.set("Ready")
        
        messagebox.showinfo("Success", f"PDF successfully locked!\n\nSaved as: {Path(output_file).name}")
        
    def update_lock_ui_error(self, error_msg):
        """Update UI when locking fails"""
        self.lock_btn.configure(state='normal', text='🔒 Lock PDF')
        self.lock_progress.stop()
        self.lock_progress.pack_forget()
        self.status_var.set("Ready")
        
        messagebox.showerror("Error", f"Failed to lock PDF:\n{error_msg}")
        
    def update_unlock_ui_start(self):
        """Update UI when unlocking starts"""
        self.unlock_btn.configure(state='disabled', text='🔄 Unlocking PDF...')
        self.unlock_progress.pack(pady=(0, 20))
        self.unlock_progress.start(10)
        self.status_var.set("Unlocking PDF file...")
        
    def update_unlock_ui_complete(self, output_file):
        """Update UI when unlocking completes"""
        self.unlock_btn.configure(state='normal', text='🔓 Unlock PDF')
        self.unlock_progress.stop()
        self.unlock_progress.pack_forget()
        self.status_var.set("Ready")
        
        messagebox.showinfo("Success", f"PDF successfully unlocked!\n\nSaved as: {Path(output_file).name}")
        
    def update_unlock_ui_error(self, error_msg):
        """Update UI when unlocking fails"""
        self.unlock_btn.configure(state='normal', text='🔓 Unlock PDF')
        self.unlock_progress.stop()
        self.unlock_progress.pack_forget()
        self.status_var.set("Ready")
        
        messagebox.showerror("Error", f"Failed to unlock PDF:\n{error_msg}")
        
    def run(self):
        """Start the application"""
        self.root.mainloop()


class CommandLineInterface:
    """Command line interface for the PDF locker"""
    
    def __init__(self):
        pass
        
    def run(self):
        """Run the command line interface"""
        if len(sys.argv) < 2:
            self.show_help()
            return
            
        command = sys.argv[1].lower()
        
        if command == 'lock':
            self.lock_command()
        elif command == 'unlock':
            self.unlock_command()
        elif command == 'help' or command == '-h' or command == '--help':
            self.show_help()
        else:
            print(f"Unknown command: {command}")
            self.show_help()
            
    def lock_command(self):
        """Handle lock command"""
        if len(sys.argv) < 4:
            print("Usage: python pdf_locker.py lock <input.pdf> <password>")
            return
            
        input_file = sys.argv[2]
        password = sys.argv[3]
        
        if not os.path.exists(input_file):
            print(f"Error: File '{input_file}' not found")
            return
            
        if len(password) < 6:
            print("Error: Password must be at least 6 characters long")
            return
            
        try:
            input_path = Path(input_file)
            output_file = input_path.parent / f"{input_path.stem}_protected.pdf"
            
            print(f"Locking PDF: {input_file}")
            
            # Try pikepdf first
            try:
                with pikepdf.open(input_file) as pdf:
                    pdf.save(str(output_file), encryption=pikepdf.Encryption(user=password, owner=password))
                print(f"✅ PDF successfully locked: {output_file}")
            except ImportError:
                # Fallback to PyPDF2
                with open(input_file, 'rb') as file:
                    reader = PyPDF2.PdfReader(file)
                    writer = PyPDF2.PdfWriter()
                    
                    for page in reader.pages:
                        writer.add_page(page)
                        
                    writer.encrypt(password)
                    
                    with open(str(output_file), 'wb') as output:
                        writer.write(output)
                        
                print(f"✅ PDF successfully locked: {output_file}")
                
        except Exception as e:
            print(f"❌ Error locking PDF: {e}")
            
    def unlock_command(self):
        """Handle unlock command"""
        if len(sys.argv) < 4:
            print("Usage: python pdf_locker.py unlock <locked.pdf> <password>")
            return
            
        input_file = sys.argv[2]
        password = sys.argv[3]
        
        if not os.path.exists(input_file):
            print(f"Error: File '{input_file}' not found")
            return
            
        try:
            input_path = Path(input_file)
            if "_protected" in input_path.stem:
                output_name = input_path.stem.replace("_protected", "_unlocked")
            else:
                output_name = f"{input_path.stem}_unlocked"
            output_file = input_path.parent / f"{output_name}.pdf"
            
            print(f"Unlocking PDF: {input_file}")
            
            # Try pikepdf first
            try:
                with pikepdf.open(input_file, password=password) as pdf:
                    pdf.save(str(output_file))
                print(f"✅ PDF successfully unlocked: {output_file}")
            except ImportError:
                # Fallback to PyPDF2
                with open(input_file, 'rb') as file:
                    reader = PyPDF2.PdfReader(file)
                    
                    if reader.is_encrypted:
                        if not reader.decrypt(password):
                            raise Exception("Invalid password")
                            
                    writer = PyPDF2.PdfWriter()
                    
                    for page in reader.pages:
                        writer.add_page(page)
                        
                    with open(str(output_file), 'wb') as output:
                        writer.write(output)
                        
                print(f"✅ PDF successfully unlocked: {output_file}")
                
        except Exception as e:
            print(f"❌ Error unlocking PDF: {e}")
            
    def show_help(self):
        """Show help information"""
        help_text = """
🔒 PDF File Locker - Secure your PDF documents

USAGE:
    python pdf_locker.py [COMMAND] [OPTIONS]

COMMANDS:
    lock <input.pdf> <password>     Lock a PDF with password protection
    unlock <locked.pdf> <password>  Unlock a password-protected PDF
    help                            Show this help message

EXAMPLES:
    python pdf_locker.py lock document.pdf mypassword123
    python pdf_locker.py unlock document_protected.pdf mypassword123

REQUIREMENTS:
    pip install PyPDF2 pikepdf cryptography

For GUI mode, run without arguments:
    python pdf_locker.py

NOTES:
    - Passwords must be at least 6 characters long
    - Protected files are saved with '_protected' suffix
    - Unlocked files are saved with '_unlocked' suffix
    - Both PyPDF2 and pikepdf are supported for maximum compatibility
"""
        print(help_text)


def install_requirements():
    """Install required packages"""
    import subprocess
    import sys
    
    packages = ['PyPDF2', 'pikepdf', 'cryptography']
    
    for package in packages:
        try:
            __import__(package.lower().replace('-', '_'))
        except ImportError:
            print(f"Installing {package}...")
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])


def main():
    """Main entry point"""
    try:
        # Check if running in GUI mode (no command line arguments)
        if len(sys.argv) == 1:
            # Try to import required packages
            try:
                import PyPDF2
                import pikepdf
                from cryptography.hazmat.primitives import hashes
            except ImportError as e:
                print(f"Missing required package: {e}")
                print("Installing required packages...")
                install_requirements()
                
            # Start GUI
            app = PDFLocker()
            app.run()
        else:
            # Start command line interface
            cli = CommandLineInterface()
            cli.run()
            
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
    except Exception as e:
        print(f"Unexpected error: {e}")


if __name__ == "__main__":
    main()