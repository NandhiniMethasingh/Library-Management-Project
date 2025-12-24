from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime, date
import mysql.connector
from fastapi.middleware.cors import CORSMiddleware
from fastapi import HTTPException
from pydantic import Field
from datetime import timedelta
import requests
import json

# Database config
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "root",
    "database": "library_db",
    "autocommit": True
}

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

# FastAPI app
app = FastAPI(title="Library RFID Check-in API")

# Allow CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request models
class PassHashRequest(BaseModel):
    pass_hash: str

class ReturnBookRequest(BaseModel):
    std_id: int
    book_id: int

class BookRentRequest(BaseModel):
    book_id: int
    student_id: int

class BookDetailsRequest(BaseModel):
    book_id: int

# API Base URL for client calls
API_BASE = "http://localhost:8000"

# ---------------- API CLIENT FUNCTIONS ----------------
# These functions are called by the GUI to interact with the API

def verify_student_api(pass_hash: str) -> dict:
    """
    Client-side function to call the student checkin API
    """
    try:
        response = requests.post(
            f"{API_BASE}/api/student/checkin",
            json={"pass_hash": pass_hash},
            timeout=10
        )
        return response.json()
    except requests.exceptions.Timeout:
        return {"status": "error", "message": "Request timed out. Please check your connection."}
    except requests.exceptions.ConnectionError:
        return {"status": "error", "message": "Could not connect to server. Please check if the API is running."}
    except Exception as e:
        return {"status": "error", "message": f"Unexpected error: {str(e)}"}

def return_book_api(std_id: int, book_id: int) -> dict:
    """
    Client-side function to call the return book API
    """
    try:
        response = requests.post(
            f"{API_BASE}/api/book/return",
            json={"std_id": std_id, "book_id": book_id},
            timeout=10
        )
        return response.json()
    except requests.exceptions.Timeout:
        return {"status": "error", "message": "Request timed out. Please check your connection."}
    except requests.exceptions.ConnectionError:
        return {"status": "error", "message": "Could not connect to server. Please check if the API is running."}
    except Exception as e:
        return {"status": "error", "message": f"Unexpected error: {str(e)}"}

def get_book_details_api(book_id: int) -> dict:
    """
    Client-side function to call the book details API
    """
    try:
        response = requests.post(
            f"{API_BASE}/api/book/details",
            json={"book_id": book_id},
            timeout=10
        )
        return response.json()
    except requests.exceptions.Timeout:
        return {"status": "error", "message": "Request timed out. Please check your connection."}
    except requests.exceptions.ConnectionError:
        return {"status": "error", "message": "Could not connect to server. Please check if the API is running."}
    except Exception as e:
        return {"status": "error", "message": f"Unexpected error: {str(e)}"}

def rent_book_api(book_id: int, student_id: int) -> dict:
    """
    Client-side function to call the rent book API
    """
    try:
        response = requests.post(
            f"{API_BASE}/api/book/rent",
            json={"book_id": book_id, "student_id": student_id},
            timeout=10
        )
        return response.json()
    except requests.exceptions.Timeout:
        return {"status": "error", "message": "Request timed out. Please check your connection."}
    except requests.exceptions.ConnectionError:
        return {"status": "error", "message": "Could not connect to server. Please check if the API is running."}
    except Exception as e:
        return {"status": "error", "message": f"Unexpected error: {str(e)}"}


def get_book_details(book_id: int):
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        query = """
            SELECT b.Book_id, b.Book_name, b.Description, b.Author,
                   b.Publisher, b.Year, b.Book_img
            FROM book b
            WHERE b.Book_id = %s
        """
        cur.execute(query, (book_id,))
        book = cur.fetchone()
        if not book:
            raise HTTPException(status_code=404, detail="Book not found")
        return book
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cur:
            cur.close()
        if conn and conn.is_connected():
            conn.close()

# API: Student RFID Check-in
@app.post("/api/student/checkin")
def student_checkin(payload: PassHashRequest):
    try:
        # Validate input
        if not payload.pass_hash or not payload.pass_hash.strip():
            return {
                "status": "error", 
                "message": "No student ID/RFID provided. Please scan your ID card or enter your student ID.",
                "code": "MISSING_ID"
            }
        
        # Get database connection
        try:
            conn = get_db_connection()
            cur = conn.cursor(dictionary=True)
        except Exception as e:
            print(f"Database connection error: {str(e)}")
            return {
                "status": "error",
                "message": "❌ Unable to connect to the database. Please try again later.",
                "code": "DB_CONNECTION_ERROR"
            }
        
        try:
            # Check if student exists
            query = """
                SELECT Std_id, Std_img, Std_name, Std_Dept, Academic_year, 
                       Std_register_no, Wallet_balance
                FROM student 
                WHERE Pass_hash = %s
            """
            
            cur.execute(query, (payload.pass_hash.strip(),))
            student = cur.fetchone()

            if not student:
                return {
                    "status": "error", 
                    "message": "❌ Student not found. Please check your ID/RFID and try again.",
                    "code": "STUDENT_NOT_FOUND"
                }
                
            # Get currently rented books for the student (not yet returned)
            cur.execute("""
                SELECT b.Book_id, b.Book_name, b.Author, b.Year, 
                       bs.Rented_on, bs.Expiry
                FROM book_status bs
                JOIN book b ON bs.Book_id = b.Book_id
                WHERE bs.Std_id = %s
            """, (student['Std_id'],))
            
            rented_books = []
            today = date.today()
            
            for book in cur.fetchall():
                try:
                    # Handle Expiry date (already a date object from MySQL)
                    expiry_date = book['Expiry']
                    
                    # Convert to date object if it's not None
                    if isinstance(expiry_date, str):
                        expiry_date = datetime.strptime(expiry_date, '%Y-%m-%d').date()
                    elif hasattr(expiry_date, 'date'):
                        expiry_date = expiry_date.date()
                    
                    # Calculate if book is overdue
                    is_overdue = expiry_date and expiry_date < today
                    
                    # Format dates for display
                    rented_on = book['Rented_on']
                    if rented_on and hasattr(rented_on, 'strftime'):
                        rented_on = rented_on.strftime('%Y-%m-%d')
                    
                    expiry_display = expiry_date.strftime('%Y-%m-%d') if expiry_date else None
                    
                    # Calculate fine (10 per day overdue)
                    fine_amount = 0
                    if is_overdue and expiry_date:
                        days_overdue = (today - expiry_date).days
                        fine_amount = max(0, days_overdue * 10)
                    
                    book_data = {
                        'Book_id': book['Book_id'],
                        'Book_name': book.get('Book_name', 'Unknown'),
                        'Author': book.get('Author', 'Unknown'),
                        'Year': book.get('Year', ''),
                        'Rented_on': rented_on,
                        'Expiry': expiry_display,
                        'is_overdue': is_overdue,
                        'fine_amount': fine_amount
                    }
                    rented_books.append(book_data)
                except Exception as e:
                    print(f"Error processing book {book.get('Book_id')}: {str(e)}")
                    continue
            
            # Prepare student data
            student_data = {
                'id': student['Std_id'],
                'name': student['Std_name'],
                'department': student['Std_Dept'],
                'academic_year': student['Academic_year'],
                'register_no': student['Std_register_no'],
                'wallet_balance': float(student['Wallet_balance']) if student['Wallet_balance'] is not None else 0.0,
                'image': student.get('Std_img')
            }
            
            return {
                "status": "success",
                "message": "✅ Student verified successfully",
                "student_data": student_data,
                "rented_books": rented_books
            }
            
        except Exception as e:
            print(f"Database query error: {str(e)}")
            return {
                "status": "error",
                "message": f"❌ Database error: {str(e)}",
                "code": "DB_QUERY_ERROR"
            }
            
        finally:
            # Always close the database connection
            if 'cur' in locals():
                cur.close()
            if 'conn' in locals():
                conn.close()
                
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        return {
            "status": "error",
            "message": "❌ An unexpected error occurred. Please try again.",
            "code": "INTERNAL_SERVER_ERROR"
        }
            
    except Exception as e:
        conn.rollback()
        cur.close()
        conn.close()
        return {
            "status": "error",
            "message": f"❌ Database error: {str(e)}"
        }

    # 2️⃣ Check academic year
    current_year = datetime.now().year
    if student["Academic_year"] < current_year:
        cur.close()
        conn.close()
        return {
            "status": "invalid",
            "message": f"❌ Academic year expired. Your access expired in {student['Academic_year']} (current year: {current_year}). Please contact the library staff.",
            "academic_year": student["Academic_year"],
            "current_year": current_year
        }

    std_id = student["Std_id"]

    # 3️⃣ Get rented books for student with fine calculation
    cur.execute("""
        SELECT bs.Book_id, bs.Rented_on, bs.Expiry,
               b.Book_name, b.Description, b.Author, b.Year, 
               b.Book_serial_no, b.Book_img,
               CASE 
                   WHEN bs.Expiry < CURDATE() THEN 
                       DATEDIFF(CURDATE(), bs.Expiry) * 10  -- ₹10 per day fine
                   ELSE 0 
               END as fine_amount
        FROM book_status bs
        JOIN book b ON bs.Book_id = b.Book_id
        WHERE bs.Std_id = %s
    """, (std_id,))
    rented_books = cur.fetchall()

    cur.close()
    conn.close()

    # Prepare response
    response = {
        "status": "ok",
        "student_data": student,
        "rented_books": rented_books,
    }

    return response

# API: Return Book
@app.post("/api/book/return")
def return_book(payload: ReturnBookRequest):
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        
        # Start transaction
        conn.start_transaction()
        
        # First, check if the book exists and get its status
        cur.execute("""
            SELECT Expiry, 
                   CASE 
                       WHEN Expiry < CURDATE() THEN 
                           DATEDIFF(CURDATE(), Expiry) * 10
                       ELSE 0 
                   END as fine_amount
            FROM book_status 
            WHERE Std_id = %s AND Book_id = %s
            LIMIT 1
            FOR UPDATE
        """, (payload.std_id, payload.book_id))
        
        book_data = cur.fetchone()
        
        # Ensure we consume any remaining results
        while cur.nextset():
            pass
        
        if not book_data:
            conn.rollback()
            return {"status": "error", "message": "Book not found or already returned"}
        
        fine_amount = float(book_data["fine_amount"])
        
        # Delete the book status record
        cur.execute("""
            DELETE FROM book_status 
            WHERE Std_id = %s AND Book_id = %s
        """, (payload.std_id, payload.book_id))
        
        # Ensure we consume any remaining results from previous query
        while cur.nextset():
            pass
            
        # Deduct fine from wallet if applicable
        if fine_amount > 0:
            # Get current wallet balance with row locking
            cur.execute("""
                SELECT Wallet_balance 
                FROM student 
                WHERE Std_id = %s
                LIMIT 1
                FOR UPDATE
            """, (payload.std_id,))
            
            wallet = cur.fetchone()
            
            # Ensure we consume any remaining results
            while cur.nextset():
                pass
                
            if not wallet:
                conn.rollback()
                return {"status": "error", "message": "Student not found"}
                
            if wallet["Wallet_balance"] < fine_amount:
                conn.rollback()
                return {"status": "error", "message": "Insufficient wallet balance"}
            
            # Record the transaction
            current_datetime = datetime.now()
            cur.execute("""
                INSERT INTO wallet_transaction 
                (student_id, returned_book_id, fine_amount, date_of_transaction, time_of_transaction)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                payload.std_id, 
                payload.book_id, 
                fine_amount, 
                current_datetime.date(), 
                current_datetime.time()
            ))
            
            # Ensure we consume any remaining results
            while cur.nextset():
                pass
            
            # Update wallet balance
            cur.execute("""
                UPDATE student 
                SET Wallet_balance = Wallet_balance - %s 
                WHERE Std_id = %s
            """, (fine_amount, payload.std_id))
            
            # Ensure we consume any remaining results
            while cur.nextset():
                pass
        
        # Commit the transaction
        conn.commit()
        
        return {
            "status": "success", 
            "fine_charged": fine_amount,
            "book_id": payload.book_id
        }
        
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"Error in return_book: {str(e)}")
        return {"status": "error", "message": f"Error processing return: {str(e)}"}
    finally:
        if cur:
            cur.close()
        if conn and conn.is_connected():
            conn.close()


@app.post("/api/book/details")
def book_details(request: BookDetailsRequest):
    try:
        book = get_book_details(request.book_id)
        return {"status": "success", "data": book}
    except HTTPException as e:
        return {"status": "error", "message": e.detail}


@app.post("/api/book/rent")
def rent_book(request: BookRentRequest):
    conn = None
    cur = None
    try:
        # Validate book exists
        book = get_book_details(request.book_id)

        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)

        # Check if book is currently rented (expiry in future)
        check_query = """
            SELECT * FROM book_status
            WHERE Book_id = %s AND Expiry > %s
        """
        cur.execute(check_query, (request.book_id, datetime.now().date()))
        rows = cur.fetchall()

        if rows:
            renting_std_id = rows[0].get('Std_id')
            student_name = 'Unknown'
            try:
                cur.execute("SELECT Std_name FROM student WHERE Std_id = %s", (renting_std_id,))
                s = cur.fetchone()
                if s:
                    student_name = s.get('Std_name', 'Unknown')
            except Exception:
                pass

            return {"status": "error", "message": f"Book is already rented by {student_name}."}

        # Calculate expiry date (14 days from now)
        expiry_date = datetime.now() + timedelta(days=14)

        insert_query = """
            INSERT INTO book_status (Std_id, Book_id, Rented_on, Expiry)
            VALUES (%s, %s, %s, %s)
        """
        cur.execute(insert_query, (
            request.student_id,
            request.book_id,
            datetime.now().date(),
            expiry_date.date()
        ))

        conn.commit()

        return {"status": "success", "message": "Book rented successfully", "expiry_date": expiry_date.date().isoformat()}

    except HTTPException as e:
        return {"status": "error", "message": e.detail}
    except Exception as e:
        if conn:
            conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        if cur:
            cur.close()
        if conn and conn.is_connected():
            conn.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)