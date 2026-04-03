
import sqlite3

conn = sqlite3.connect('database.db')
c = conn.cursor()

# Add the admin
c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", ('admin', '123', 'admin'))
# Add the employee
c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", ('user', '123', 'employee'))

conn.commit()
conn.close()
print("Users added successfully!")