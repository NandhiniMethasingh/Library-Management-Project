import streamlit as st
import time
from datetime import datetime, date
from student_page_api import (
    verify_student_api,
    return_book_api,
    get_book_details_api,
    rent_book_api
)

# ---------------- CONFIG ----------------
API_BASE = "http://localhost:8000"

st.set_page_config(
    page_title="Library RFID Check-In",
    layout="wide",
    page_icon="📚",
    initial_sidebar_state="expanded"
)

# ---------------- SESSION STATE MANAGEMENT ----------------
def initialize_session_state():
    """Initialize all session state variables"""
    if 'page' not in st.session_state:
        st.session_state.page = 'checkin'
        st.session_state.student_data = None
    if 'rented_books' not in st.session_state:
        st.session_state.rented_books = None
    if 'return_status' not in st.session_state:
        st.session_state.return_status = None
    if 'verification_in_progress' not in st.session_state:
        st.session_state.verification_in_progress = False
    if 'rent_book_data' not in st.session_state:
        st.session_state.rent_book_data = None
    if 'rent_book_id' not in st.session_state:
        st.session_state.rent_book_id = None
    if 'refresh_rented_books' not in st.session_state:
        st.session_state.refresh_rented_books = False

def clear_session_state():
    """Clear all session state variables"""
    st.session_state.student_data = None
    st.session_state.rented_books = None
    st.session_state.return_status = None
    st.session_state.verification_in_progress = False
    st.session_state.rent_book_data = None
    st.session_state.rent_book_id = None
    st.session_state.refresh_rented_books = False

def show_error_message(message: str, error_type: str = "error"):
    """Display error messages with consistent styling"""
    if error_type == "error":
        st.error(f"❌ {message}")
    elif error_type == "warning":
        st.warning(f"⚠️ {message}")
    elif error_type == "info":
        st.info(f"ℹ️ {message}")
    elif error_type == "success":
        st.success(f"✅ {message}")

# ---------------- UI COMPONENTS ----------------
def show_loading_spinner(message: str = "Processing..."):
    """Show a loading spinner with message"""
    return st.spinner(f"⏳ {message}")

# ---------------- PAGE NAVIGATION ----------------
def navigate_to_page(page: str):
    """Navigate to a specific page"""
    st.session_state.page = page
    st.rerun()

def show_checkin_page():
    """Navigate to checkin page"""
    st.session_state.page = 'checkin'
    clear_session_state()

def show_rent_book_page():
    """Navigate to rent book page"""
    st.session_state.page = 'rent_book'

# ---------------- SIDEBAR ----------------
def render_sidebar():
    """Render the sidebar with navigation and info"""
    with st.sidebar:
        st.title("📚 Library System")

        if st.session_state.student_data:
            if st.button("🔍 New Student Check-In", use_container_width=True):
                show_checkin_page()
            if st.button("📖 Rent a Book", use_container_width=True):
                show_rent_book_page()

        st.markdown("---")
        st.markdown("### ℹ️ Quick Guide")
        st.markdown("""
        1. Scan or enter student ID
        2. View student details
        3. Manage book returns
        """)

# ---------------- CHECK-IN PAGE ----------------
def render_checkin_page():
    """Render the student check-in page"""
    st.markdown("<h1 style='text-align: center;'>🎯 Student Check-In</h1>", unsafe_allow_html=True)

    with st.container():
        st.markdown('<div class="rfid-box">', unsafe_allow_html=True)

        rfid_input = st.text_input(
            "**Student ID / RFID:**",
            placeholder="Enter or scan student ID...",
            key="rfid_input"
        )

        if st.button("🔍 Find Student", use_container_width=True, type="primary"):
            if rfid_input and rfid_input.strip():
                if not st.session_state.get('verification_in_progress', False):
                    st.session_state.verification_in_progress = True
                    st.session_state.rfid_hash = rfid_input.strip()
                    st.rerun()
                else:
                    show_error_message("Verification in progress. Please wait...", "info")
            else:
                show_error_message("Please enter a student ID or RFID", "warning")

        # Handle the verification
        if 'rfid_hash' in st.session_state and st.session_state.rfid_hash and st.session_state.verification_in_progress:
            error_container = st.container()

            try:
                with show_loading_spinner("Verifying student details..."):
                    time.sleep(0.5)  # Prevent UI flickering
                    response = verify_student_api(st.session_state.rfid_hash)

                # Reset verification state
                st.session_state.verification_in_progress = False

                if response.get("status") == "success":
                    # Store student data and redirect to dashboard
                    st.session_state.student_data = response.get("student_data", {})
                    st.session_state.rented_books = response.get("rented_books", [])
                    st.session_state.page = 'student_dashboard'

                    # Clear sensitive data
                    if 'rfid_hash' in st.session_state:
                        del st.session_state.rfid_hash

                    st.rerun()
                else:
                    # Handle API-level errors
                    error_message = response.get('message', 'Verification failed')
                    error_code = response.get('code', 'VERIFICATION_FAILED')

                    with error_container:
                        show_error_message(error_message)

                        # Show specific guidance based on error type
                        if "academic year" in error_message.lower():
                            st.info("ℹ️ Your academic access has expired. Please visit the library office to renew your membership.")
                        elif "not found" in error_message.lower() or error_code == 'STUDENT_NOT_FOUND':
                            st.info("ℹ️ Please check your ID/RFID and try again. If the problem persists, contact the library staff.")
                        elif "inactive" in error_message.lower():
                            st.info("ℹ️ Your account has been deactivated. Please contact the library staff for assistance.")
                        elif "database" in error_message.lower() or 'DB_' in error_code:
                            st.error("⚠️ There was an error accessing the database. Please try again later.")

                    # Clear the verification state
                    st.session_state.verification_in_progress = False

            except Exception as e:
                with error_container:
                    show_error_message(f"An unexpected error occurred: {str(e)}", "error")
                    st.info("ℹ️ Please try again or contact support if the problem persists.")

            # Ensure we always clear the verification state
            st.session_state.verification_in_progress = False
            if 'rfid_hash' in st.session_state:
                del st.session_state.rfid_hash

        st.markdown('</div>', unsafe_allow_html=True)

# ---------------- STUDENT DASHBOARD ----------------
def refresh_rented_books_if_needed():
    """Refresh rented books from API if refresh flag is set"""
    if st.session_state.get('refresh_rented_books', False) and st.session_state.student_data:
        try:
            response = verify_student_api(st.session_state.student_data.get('pass_hash', ''))
            if response.get("status") == "success":
                st.session_state.rented_books = response.get("rented_books", [])
                st.session_state.refresh_rented_books = False
        except Exception as e:
            print(f"Error refreshing rented books: {e}")
            st.session_state.refresh_rented_books = False

def render_student_dashboard():
    """Render the student dashboard page"""
    student = st.session_state.student_data

    # Refresh rented books if needed
    refresh_rented_books_if_needed()

    # Student Info Section
    st.markdown("<h1 style='text-align: center; margin-bottom: 30px;'>👤 Student Dashboard</h1>", unsafe_allow_html=True)

    with st.container():
        st.markdown("""
        <div style='background: #f8f9fa; padding: 20px; border-radius: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin-bottom: 25px;'>
            <h2 style='margin: 0 0 15px 0; color: #2c3e50;'>Student Information</h2>
        """, unsafe_allow_html=True)

    with st.container():
        st.markdown('<div class="student-card">', unsafe_allow_html=True)

        col1, col2 = st.columns([1, 2])

        with col1:
            try:
                st.image(student.get("image", "https://cdn-icons-png.flaticon.com/512/3135/3135715.png"), width=150, caption="Student Photo")
            except:
                st.image("https://cdn-icons-png.flaticon.com/512/3135/3135715.png",
                        width=150, caption="Student Photo")

        with col2:
            st.markdown(f"### {student['name']}")

            col2a, col2b = st.columns(2)
            with col2a:
                st.markdown(f"**Department:** {student['department']}")
                st.markdown(f"**Register No:** `{student['register_no']}`")
            with col2b:
                st.markdown(f"**Academic Year:** {student['academic_year']}")
                st.markdown(f"**Wallet Balance:** ₹{student['wallet_balance']:.2f}")

            # Add Rent a Book button
            if st.button("📖 Rent a Book", key="rent_book_btn", use_container_width=True):
                show_rent_book_page()

        st.markdown('</div>', unsafe_allow_html=True)

    # Rented Books Section
    if st.session_state.rented_books:
        st.markdown("<h2 style='margin: 30px 0 15px 0;'>📚 Rented Books</h2>", unsafe_allow_html=True)

        # Sort books by priority: Expired -> Expiring Soon -> Active
        sorted_books = []
        expired_books = []
        expiring_books = []
        active_books = []

        for book in st.session_state.rented_books:
            expiry_date = datetime.strptime(book["Expiry"], "%Y-%m-%d").date()
            days_until_expiry = (expiry_date - date.today()).days

            if days_until_expiry < 0:
                # Expired/Overdue
                expired_books.append(book)
            elif days_until_expiry <= 3:
                # Expiring soon (1-3 days)
                expiring_books.append(book)
            else:
                # Active
                active_books.append(book)

        # Combine in priority order
        sorted_books = expired_books + expiring_books + active_books

        # Create responsive grid for book cards
        cols = st.columns(3)  # 3 columns for better space utilization

        for idx, book in enumerate(sorted_books):
            with cols[idx % 3]:  # Distribute books across columns
                # Convert string date to date object for comparison
                expiry_date = datetime.strptime(book["Expiry"], "%Y-%m-%d").date()
                is_overdue = expiry_date < date.today()
                days_until_expiry = (expiry_date - date.today()).days
                is_expiring_soon = 0 <= days_until_expiry <= 3

                # Create the main card container with styling
                card_container = st.container()
                with card_container:
                    # Apply card styling based on status using CSS (rendered inside this container)
                    if is_overdue:
                        st.markdown("""
                        <div class="book-card-expired" style="position: relative;">
                        """, unsafe_allow_html=True)
                    elif is_expiring_soon:
                        st.markdown("""
                        <div class="book-card-expiring" style="position: relative;">
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown("""
                        <div class="book-card-active" style="position: relative;">
                        """, unsafe_allow_html=True)

                    # Book image and basic info section
                    col_img, col_info = st.columns([1, 2])
                    with col_img:
                        try:
                            st.image(
                                book["Book_img"],
                                use_container_width=True,
                                output_format='auto',
                                width=120
                            )
                        except:
                            st.image(
                                "https://cdn-icons-png.flaticon.com/512/29/29302.png",
                                use_container_width=True,
                                output_format='auto',
                                width=120
                            )

                    with col_info:
                        st.markdown(f"**{book['Book_name']}**")
                        st.markdown(f"*by {book['Author']}*")
                        st.markdown(f"**Year:** {book['Year']}")

                        # Status badge
                        if is_overdue:
                            st.markdown("""
                            <div style="display: inline-block; padding: 6px 14px; border-radius: 20px;
                                       font-size: 0.85em; font-weight: 600; margin: 8px 0;
                                       background-color: #FFCDD2; color: #B71C1C; border: 1px solid #EF5350;">
                                OVERDUE
                            </div>
                            """, unsafe_allow_html=True)
                        elif is_expiring_soon:
                            st.markdown("""
                            <div style="display: inline-block; padding: 6px 14px; border-radius: 20px;
                                       font-size: 0.85em; font-weight: 600; margin: 8px 0;
                                       background-color: #FFE0B2; color: #E65100; border: 1px solid #FF9800;">
                                EXPIRING SOON
                            </div>
                            """, unsafe_allow_html=True)
                        else:
                            st.markdown("""
                            <div style="display: inline-block; padding: 6px 14px; border-radius: 20px;
                                       font-size: 0.85em; font-weight: 600; margin: 8px 0;
                                       background-color: #C8E6C9; color: #2E7D32; border: 1px solid #66BB6A;">
                                ACTIVE
                            </div>
                            """, unsafe_allow_html=True)

                    # Dates section
                    st.markdown("---")
                    col_date1, col_date2 = st.columns(2)
                    with col_date1:
                        st.markdown("**Rented:**")
                        st.markdown(f"{book['Rented_on']}")
                    with col_date2:
                        st.markdown("**Due:**")
                        st.markdown(f"{book['Expiry']}")

                    # Fine calculation and return button section
                    if is_overdue:
                        fine_amount = book.get("fine_amount", 0)
                        st.markdown(f"**Overdue Fine:** ₹{fine_amount:.2f}")

                        if st.button(f"📖 Return Book + Pay ₹{fine_amount:.2f} Fine",
                                     key=f"return_btn_{book['Book_id']}_{idx}",
                                     use_container_width=True,
                                     type="primary"):
                            handle_book_return(student["id"], book["Book_id"])
                    else:
                        st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)
                        if st.button("📖 Return Book",
                                     key=f"return_btn_{book['Book_id']}_{idx}_no_fine",
                                     use_container_width=True,
                                     type="primary"):
                            handle_book_return(student["id"], book["Book_id"])

                    # Close the card container div
                    st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.info("📭 This student has no books checked out.")

# ---------------- BOOK RETURN HANDLER ----------------
def handle_book_return(student_id: int, book_id: int):
    """Handle book return process"""
    with show_loading_spinner("Processing return..."):
        try:
            return_response = return_book_api(student_id, book_id)
            return_data = return_response

            if return_response.get("status") == "success":
                st.session_state.return_status = {
                    "success": True,
                    "message": "Book returned successfully!",
                    "fine_charged": return_data.get("fine_charged", 0),
                    "book_id": book_id
                }
                # Refresh rented books after return
                st.session_state.refresh_rented_books = True
                st.rerun()
            else:
                show_error_message(return_data.get("message", "Error returning book"))
        except Exception as e:
            show_error_message(f"Error: {str(e)}")

# ---------------- RENT BOOK PAGE ----------------
def render_rent_book_page():
    """Render the rent book page"""
    st.markdown("<h1 style='text-align: center;'>📖 Rent a Book</h1>", unsafe_allow_html=True)

    with st.container():
        st.markdown('<div class="rfid-box">', unsafe_allow_html=True)

        book_id_input = st.text_input(
            "**Book ID:**",
            placeholder="Enter book ID to rent...",
            key="book_id_input",
            value=st.session_state.get('rent_book_id', '')
        )

        if st.button("🔍 Get Book Details", use_container_width=True, type="primary"):
            if book_id_input and book_id_input.strip().isdigit():
                book_id = int(book_id_input.strip())
                st.session_state.rent_book_id = book_id
                try:
                    response = get_book_details_api(book_id)
                    if response.get("status") == "success":
                        st.session_state.rent_book_data = response.get("data")
                        st.success("Book details fetched successfully!")
                    else:
                        show_error_message(response.get("message", "Error fetching book details"))
                        st.session_state.rent_book_data = None
                except Exception as e:
                    show_error_message(f"Error: {str(e)}")
                    st.session_state.rent_book_data = None
            else:
                show_error_message("Please enter a valid book ID.", "warning")

        if st.session_state.rent_book_data:
            book = st.session_state.rent_book_data
            st.markdown("### Book Details")

            # Display book details in a styled container
            book_img = book.get("Book_img", "https://cdn-icons-png.flaticon.com/512/29/29302.png")
            book_name = book.get("Book_name", "Unknown")
            author = book.get("Author", "Unknown")
            publisher = book.get("Publisher", "Unknown")
            year = book.get("Year", "Unknown")
            description = book.get("Description", "No description available.")

            st.markdown(f"""
            <div class="book-card" style="background-color: #f0fff0;">
                <img src="{book_img}" alt="Book Image" style="width:150px; float:left; margin-right:20px; border-radius:8px;">
                <h3>{book_name}</h3>
                <p><strong>Author:</strong> {author}</p>
                <p><strong>Publisher:</strong> {publisher}</p>
                <p><strong>Year:</strong> {year}</p>
                <p><strong>Description:</strong> {description}</p>
            </div>
            """, unsafe_allow_html=True)

            if st.button("📚 Rent Book", use_container_width=True, type="secondary"):
                try:
                    rent_response = rent_book_api(book["Book_id"], st.session_state.student_data["id"])
                    if rent_response.get("status") == "success":
                        st.success(rent_response.get("message"))
                        st.info(f"Book rented until: {rent_response.get('expiry_date')}")
                        # Set flag to refresh rented books when returning to dashboard
                        st.session_state.refresh_rented_books = True
                        # Clear data and go back
                        st.session_state.rent_book_data = None
                        st.session_state.rent_book_id = None
                        time.sleep(2)
                        st.session_state.page = 'student_dashboard'
                        st.rerun()
                    else:
                        show_error_message(rent_response.get("message", "Error renting book"))
                except Exception as e:
                    show_error_message(f"Error: {str(e)}")

        if st.button("⬅️ Back to Dashboard", use_container_width=True):
            st.session_state.page = 'student_dashboard'
            st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

# ---------------- RETURN STATUS MESSAGE ----------------
def render_return_status():
    """Render return status messages"""
    if st.session_state.return_status:
        status = st.session_state.return_status
        if status["success"]:
            st.success(status["message"])
            if status.get("fine_charged", 0) > 0:
                st.info(f"💸 Fine of ₹{status['fine_charged']:.2f} was deducted from wallet")

            # Remove the returned book from the list
            if 'rented_books' in st.session_state and st.session_state.rented_books:
                st.session_state.rented_books = [
                    b for b in st.session_state.rented_books
                    if b["Book_id"] != status.get("book_id")
                ]

            # Clear the status after displaying
            time.sleep(2)
            st.session_state.return_status = None
            st.rerun()
        else:
            show_error_message(f"❌ {status['message']}")
            # Clear the status after displaying
            time.sleep(2)
            st.session_state.return_status = None
            st.rerun()

# ---------------- MAIN APP ----------------
def main():
    """Main application function"""
    # Initialize session state
    initialize_session_state()

    # Custom styling
    st.markdown("""
    <style>
        /* Main background */
        .stApp {
            background: white;
        }

        /* Main container */
        .main-container {
            background: white;
            padding: 20px;
            margin: 10px 0;
        }

        .book-card {
            border: 1px solid #e0e0e0;
            border-radius: 12px;
            padding: 20px;
            margin: 15px 0;
            background: white;
            box-shadow: 0 4px 12px rgba(0,0,0,0.08);
            transition: all 0.3s ease;
            position: relative;
            overflow: hidden;
        }

        .book-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 8px 20px rgba(0,0,0,0.12);
        }

        .book-card-expired {
            background: #FFE8E8 !important;
            border: 2px solid #FF4444 !important;
            border-radius: 15px !important;
            padding: 20px !important;
            margin: 15px 0 !important;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1) !important;
            transition: all 0.3s ease !important;
            position: relative !important;
        }

        .book-card-expiring {
            background: #FFF3E0 !important;
            border: 2px solid #FF9800 !important;
            border-radius: 15px !important;
            padding: 20px !important;
            margin: 15px 0 !important;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1) !important;
            transition: all 0.3s ease !important;
            position: relative !important;
        }

        .book-card-active {
            background: #E8FBE8 !important;
            border: 2px solid #4CAF50 !important;
            border-radius: 15px !important;
            padding: 20px !important;
            margin: 15px 0 !important;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1) !important;
            transition: all 0.3s ease !important;
            position: relative !important;
        }

        /* Buttons */
        .stButton button {
            border-radius: 8px;
            font-weight: bold;
            transition: all 0.3s;
        }

        .return-btn {
            background: linear-gradient(135deg, #ff6b6b 0%, #ee5a52 100%) !important;
            color: white !important;
        }

        .pay-btn {
            background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%) !important;
            color: white !important;
        }

        /* Responsive book cards */
        @media (max-width: 768px) {
            .book-card-container {
                margin: 10px 0 !important;
            }
            .book-card-expired, .book-card-expiring, .book-card-active {
                margin: 10px 0 !important;
                padding: 15px !important;
            }
            /* Ensure columns stack properly on mobile */
            .stColumns {
                gap: 1rem !important;
            }
        }

        /* Enhanced hover effects for book cards */
        .book-card-expired:hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 25px rgba(255, 68, 68, 0.2) !important;
        }
        .book-card-expiring:hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 25px rgba(255, 152, 0, 0.2) !important;
        }
        .book-card-active:hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 25px rgba(76, 175, 80, 0.2) !important;
        }

        /* Ensure proper containment */
        .book-card-expired, .book-card-expiring, .book-card-active {
            width: 100% !important;
            box-sizing: border-box !important;
        }
    </style>
    """, unsafe_allow_html=True)

    # Render sidebar
    render_sidebar()

    # Render main content based on current page
    if st.session_state.page == 'checkin':
        render_checkin_page()
    elif st.session_state.page == 'student_dashboard' and st.session_state.student_data:
        render_student_dashboard()
    elif st.session_state.page == 'rent_book' and st.session_state.student_data:
        render_rent_book_page()

    # Render return status messages
    render_return_status()

if __name__ == "__main__":
    main()