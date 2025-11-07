import sqlite3
import argparse
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("course-demo")


def init_db():
    conn = sqlite3.connect('course_demo.db')
    cursor = conn.cursor()

    # --- Students Table ---
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT
        )
    ''')

    # --- Attendance Table ---
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            status TEXT CHECK(status IN ('Present', 'Absent')) NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    ''')

    # --- Payments Table ---
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            date TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    ''')

    conn.commit()
    return conn, cursor

@mcp.tool()
def add_student(query: str) -> bool:
    """Add a new student record to the 'students' table using a SQL INSERT query.

    Args:
        query (str): SQL INSERT query following this format:
            INSERT INTO students (name, phone, email)
            VALUES ('Aysel Aliyeva', '+994505551122', 'aysel@academy.az')
        
    Schema:
        - name: Text field (required)
        - phone: Text field (optional)
        - email: Text field (optional)
        Note: 'id' field is auto-generated.
    
    Returns:
        bool: True if the data was inserted successfully, False otherwise.
    
    Example:
        >>> query = '''
        ... INSERT INTO students (name, phone, email)
        ... VALUES ('Rauf Hasanov', '+994501234567', 'rauf@academy.az')
        ... '''
        >>> add_student(query)
        True
    """
    conn, cursor = init_db()
    try:
        print(f"\nExecuting add_student with query:\n{query}\n")
        cursor.execute(query)
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Error inserting student: {e}")
        return False
    finally:
        conn.close()


# ---------------------------------------------------
#  Record Attendance Tool
# ---------------------------------------------------
@mcp.tool()
def record_attendance(query: str) -> bool:
    """Record a student's attendance in the 'attendance' table using a SQL INSERT query.

    Args:
        query (str): SQL INSERT query following this format:
            INSERT INTO attendance (student_id, date, status)
            VALUES (1, '2025-11-06', 'Present')
        
    Schema:
        - student_id: Integer (must reference 'students.id')
        - date: Text (YYYY-MM-DD)
        - status: Text ('Present' or 'Absent')
    
    Returns:
        bool: True if attendance was recorded successfully, False otherwise.
    
    Example:
        >>> query = '''
        ... INSERT INTO attendance (student_id, date, status)
        ... VALUES (1, '2025-11-06', 'Absent')
        ... '''
        >>> record_attendance(query)
        True
    """
    conn, cursor = init_db()
    try:
        print(f"\nExecuting record_attendance with query:\n{query}\n")
        cursor.execute(query)
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Error recording attendance: {e}")
        return False
    finally:
        conn.close()


# ---------------------------------------------------
#  Calculate Total Income Tool
# ---------------------------------------------------
@mcp.tool()
def calculate_total_income(query: str = "SELECT SUM(amount) FROM payments") -> list:
    """Calculate the total income for the course using a SQL SUM query.

    Args:
        query (str, optional): SQL SELECT query. Defaults to:
            "SELECT SUM(amount) FROM payments"
        You can also filter by date, for example:
            "SELECT SUM(amount) FROM payments WHERE date LIKE '2025-11-%'"
    
    Returns:
        list: A single-row list containing the total income (float).
              Example: [(2450.0,)]
    
    Example:
        >>> calculate_total_income()
        [(2450.0,)]

        >>> calculate_total_income("SELECT SUM(amount) FROM payments WHERE date LIKE '2025-10-%'")
        [(1800.0,)]
    """
    conn, cursor = init_db()
    try:
        print(f"\nExecuting calculate_total_income with query:\n{query}\n")
        cursor.execute(query)
        result = cursor.fetchall()
        return result
    except sqlite3.Error as e:
        print(f"Error calculating income: {e}")
        return []
    finally:
        conn.close()

if __name__ == "__main__":
    # Start the server
    print("Starting server... ")

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--server_type", type=str, default="sse", choices=["sse", "stdio"],
    )

    args = parser.parse_args()
    # Only pass server_type to run()
    mcp.run(args.server_type)