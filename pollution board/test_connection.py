import mysql.connector

try:
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='D@ta12Crud',
        database='pollution_monitoring'
    )
    
    if conn.is_connected():
        print("✓ Connection SUCCESSFUL!")
        print(f"Connected to: {conn.get_server_info()}")
        
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Users LIMIT 1")
        result = cursor.fetchone()
        print(f"✓ Database 'pollution_monitoring' is working")
        print(f"✓ Users table exists")
        cursor.close()
        conn.close()
    
except mysql.connector.Error as err:
    if err.errno == 2003:
        print("✗ ERROR: Cannot connect to MySQL server")
        print("  - Make sure MySQL is running")
        print("  - Check host is correct (localhost)")
    elif err.errno == 1045:
        print("✗ ERROR: Wrong username or password")
        print("  - Check user: root")
        print("  - Check password: D@ta12Crud")
    elif err.errno == 1049:
        print("✗ ERROR: Database 'pollution_monitoring' does not exist")
        print("  - Run database.sql first")
    else:
        print(f"✗ ERROR: {err}")
except Exception as e:
    print(f"✗ Unexpected error: {e}")
