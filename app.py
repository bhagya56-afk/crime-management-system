from flask import Flask, render_template, request, redirect, url_for
import mysql.connector

# Initialize Flask app first
app = Flask(__name__)

# Database Configuration
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'bhagya@56sree',
    'database': 'crime_db'
}

def get_db_connection():
    return mysql.connector.connect(**db_config)

@app.route('/')
def index():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    query = """
        SELECT f.fir_id, f.date, f.description, 
               ps.name AS station, o.name AS officer, 
               c.name AS criminal, 
               GROUP_CONCAT(DISTINCT v.name SEPARATOR ', ') AS victims,
               GROUP_CONCAT(DISTINCT e.description SEPARATOR ' | ') AS evidence_list
        FROM fir f
        JOIN police_station ps ON f.station_id = ps.station_id
        JOIN officer o ON f.officer_id = o.officer_id
        JOIN criminal c ON f.criminal_id = c.criminal_id
        LEFT JOIN victim v ON f.fir_id = v.fir_id
        LEFT JOIN evidence e ON f.fir_id = e.fir_id
        GROUP BY f.fir_id
    """
    cursor.execute(query)
    fir_records = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('index.html', records=fir_records)

@app.route('/add', methods=['GET', 'POST'])
def add_fir():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        try:
            # Handle Criminal Name & ID Calculation
            criminal_name = request.form['criminal_name'].strip()
            cursor.execute("SELECT criminal_id FROM criminal WHERE name = %s", (criminal_name,))
            result = cursor.fetchone()

            if result:
                c_id = result['criminal_id']
            else:
                # Calculate next ID manually if not found
                cursor.execute("SELECT MAX(criminal_id) AS max_id FROM criminal")
                max_res = cursor.fetchone()
                c_id = (max_res['max_id'] if max_res['max_id'] else 0) + 1
                cursor.execute("INSERT INTO criminal (criminal_id, name) VALUES (%s, %s)", (c_id, criminal_name))

            # Add the FIR
            cursor.execute("""
                INSERT INTO fir (fir_id, date, description, station_id, officer_id, criminal_id) 
                VALUES (%s, %s, %s, %s, %s, %s)""",
                (request.form['fir_id'], request.form['date'], request.form['description'], 
                 request.form['station_id'], request.form['officer_id'], c_id))
            
            # Add Victim
            cursor.execute("INSERT INTO victim (victim_id, name, fir_id) VALUES (%s, %s, %s)",
                           (request.form['victim_id'], request.form['victim_name'], request.form['fir_id']))
            
            # Add Evidence
            cursor.execute("INSERT INTO evidence (evidence_id, description, fir_id) VALUES (%s, %s, %s)",
                           (request.form['evidence_id'], request.form['evidence_desc'], request.form['fir_id']))
            
            conn.commit()
            return redirect(url_for('index'))
        except Exception as e:
            conn.rollback()
            return f"Database Error: {e}"
        finally:
            cursor.close()
            conn.close()

    # Dropdowns for GET request
    cursor.execute("SELECT station_id, name FROM police_station")
    stations = cursor.fetchall()
    cursor.execute("SELECT officer_id, name FROM officer")
    officers = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('add_fir.html', stations=stations, officers=officers)

if __name__ == '__main__':
    app.run(debug=True)