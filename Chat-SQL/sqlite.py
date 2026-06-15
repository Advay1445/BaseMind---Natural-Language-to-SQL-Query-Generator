import sqlite3

##connect to sqlite
connection = sqlite3.connect("student_data")

##create cursor object to perform CRUD operations
cursor = connection.cursor()

##create the database table
# table_data = """
# create table STUDENT(NAME VARCHAR(25),CLASS VARCHAR(25),SECTION VARCHAR(25),MARKS INT)
# """

##execute the query to build the database
# cursor.execute(table_data)

##Insert some records in the database
cursor.execute('''Insert Into STUDENT values('John','Artificial Intelligence','A','88')''')
cursor.execute('''Insert Into STUDENT values('Amit','Data Science','B','90')''')
cursor.execute('''Insert Into STUDENT values('Rahul','Artificial Intelligence','A','95')''')
cursor.execute('''Insert Into STUDENT values('Mukesh','Artificial Intelligence','B','45')''')
cursor.execute('''Insert Into STUDENT values('Alex','Civil','A','80')''')
cursor.execute('''Insert Into STUDENT values('Kriti','IT','A','28')''')
cursor.execute('''Insert Into STUDENT values('Priya','IT','A','66')''')
cursor.execute('''Insert Into STUDENT values('Suraj','Data Science','B','46')''')

##Display all the records
print("The inserted records are")
data=cursor.execute('''Select * from STUDENT''')
for row in data:
    print(row)

##Commit changes in the database
connection.commit()
connection.close()