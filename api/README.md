# Library RFID Check-in API

This small FastAPI app exposes a POST endpoint to check in students by RFID pass hash.

Requirements
- Python 3.9+
- Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Run (development)

```powershell
# Run directly (starts uvicorn if installed)
python student_page_api.py

# Or run with uvicorn explicitly
python -m uvicorn student_page_api:app --host 0.0.0.0 --port 8000 --reload
```
python -m streamlit run gui.py --server.port 8501 

Endpoint
- POST /api/student/checkin
  - JSON body: { "pass_hash": "..." }

Notes
- Update database credentials in `student_page_api.py` DB_CONFIG before running.
- On Windows PowerShell use `;` to chain commands on one line if needed.












📚 DATABASE: library_db
1️⃣ Table: student

Stores student profiles and wallet details.

Column	Type	Description
Std_id	INT (PK, AUTO_INCREMENT)	Unique student ID
Std_img	VARCHAR(255)	Path or URL to student image
Std_name	VARCHAR(100)	Full name of student
Std_Dept	VARCHAR(100)	Department name
Pass_hash	VARCHAR(255)	Hashed password or RFID key
Wallet_balance	DECIMAL(10,2)	Remaining wallet balance
Academic_year	INT	Current year of study
Std_register_no	VARCHAR(50)	College register/roll number

Sample Data Example

(1, 'std1.jpg', 'Arjun Kumar', 'CSE', 'hash1', 120.00, 3, 'CSE202301'),
(2, 'std2.jpg', 'Divya Menon', 'ECE', 'hash2', 80.50, 2, 'ECE202203'),
(3, 'std3.jpg', 'Rahul Das', 'MECH', 'hash3', 50.00, 4, 'MECH202101')

2️⃣ Table: book

Stores all library book information.

Column	Type	Description
Book_id	INT (PK, AUTO_INCREMENT)	Unique ID per book
Book_name	VARCHAR(255)	Title of the book
Description	TEXT	Summary or info about book
Author	VARCHAR(100)	Book author
Publisher	VARCHAR(100)	Publisher name
Year	INT	Year of publication
Copies_group	VARCHAR(100)	Copy identifier or section
Book_serial_no	VARCHAR(100)	Unique serial/barcode
Book_img	VARCHAR(255)	Image path or URL

Sample Data Example

(1, 'Python for Beginners', 'Learn basics of Python.', 'John Smith', 'TechPress', 2022, 'A1', 'PY001', 'python.jpg'),
(2, 'Data Structures in C', 'Core concepts with examples.', 'A. Tanenbaum', 'Pearson', 2019, 'A2', 'C002', 'cbook.jpg'),
(3, 'Artificial Intelligence', 'Intro to AI and ML.', 'S. Russell', 'McGraw Hill', 2021, 'A3', 'AI003', 'ai.jpg'),
(4, 'Database Management Systems', 'SQL, transactions, normalization.', 'Ramakrishnan', 'Pearson', 2020, 'A4', 'DB004', 'dbms.jpg'),
(5, 'Computer Networks', 'Network topologies and protocols.', 'Forouzan', 'McGraw Hill', 2018, 'A5', 'NET005', 'network.jpg')

3️⃣ Table: book_status

Tracks book issue and return status for each student.

Column	Type	Description
Std_id	INT (FK → student.Std_id)	Student borrowing the book
Book_id	INT (FK → book.Book_id)	Book being borrowed
Rented_on	DATE	Date of issue
Expiry	DATE	Due date for return

Sample Data Example

(1, 1, '2025-10-01', '2025-10-15'),
(2, 3, '2025-09-28', '2025-10-12'),
(3, 2, '2025-09-25', '2025-10-10'),
(1, 5, '2025-10-05', '2025-10-20')

4️⃣ Table: wallet_transaction

Records wallet deductions (fines, payments, etc.) per student.

Column	Type	Description
transaction_id	INT (PK, AUTO_INCREMENT)	Unique transaction ID
student_id	INT (FK → student.Std_id)	Student linked to transaction
returned_book_id	INT (FK → book.Book_id)	Book being returned
fine_amount	DECIMAL(10,2)	Fine or deduction amount
date_of_transaction	DATE	Date of transaction
time_of_transaction	TIME	Time of transaction

Sample Data Example

(1, 1, 1, 0.00, '2025-10-01', '10:15:00'),
(2, 2, 3, 10.00, '2025-10-10', '12:30:00'),
(3, 3, 5, 5.50, '2025-10-11', '14:20:00'),
(4, 1, 5, 2.00, '2025-10-11', '15:45:00')

⚙️ Relationships
Relation	Type
student.Std_id → book_status.Std_id	One-to-Many
book.Book_id → book_status.Book_id	One-to-Many
student.Std_id → wallet_transaction.student_id	One-to-Many
book.Book_id → wallet_transaction.returned_book_id	One-to-Many
🗂️ File Structure (recommended)
/library_system/
│
├── schema.sql                 # Contains all CREATE and INSERT statements
├── rfid_api.py                # FastAPI backend
├── main.py                    # Flask/FastAPI entrypoint (if merged)
├── static/
│   ├── student_images/
│   └── book_images/
├── templates/
│   └── index.html             # Web UI for managing library
└── README.md
