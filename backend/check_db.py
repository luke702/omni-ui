import sqlite3
conn = sqlite3.connect('instance/app.db')
c = conn.cursor()
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
print("Tables:", [r[0] for r in c.fetchall()])

# 查找包含execution的表
c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%exec%'")
print("Exec tables:", [r[0] for r in c.fetchall()])

# 查找包含qt的表
c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'qt_%'")
print("Qt tables:", [r[0] for r in c.fetchall()])
conn.close()
