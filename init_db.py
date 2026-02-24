import sqlite3
import os
import sys
import random
import datetime

import sys

def init_db(force=False):
    db_path = 'data/universe.db'
    if os.path.exists(db_path) and not force:
        print(f"Database already exists at {db_path}. Use --force to overwrite.")
        return

    if not os.path.exists('data'):
        os.makedirs('data')

    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # 1. Skills
    c.execute('DROP TABLE IF EXISTS skills')
    c.execute('''CREATE TABLE skills (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, code TEXT, description TEXT)''')
    skills = [('Mining Operations', 'mining', 'Drills and extractors.'), ('Laser Physics', 'laser', 'Energy beams.'),
              ('Robotics & Drones', 'robotics', 'Autonomous swarms.'), ('Gas Dynamics', 'gas', 'Nebular scoops.'),
              ('Shielding & Protection', 'shielding', 'Defensive systems.'),
              ('Neural Computing', 'ai', 'Shipboard AI optimization.'),
              ('Chronoscopic Theory', 'chrono', 'Temporal light observation.')]
    c.executemany('INSERT INTO skills (name, code, description) VALUES (?, ?, ?)', skills)

    # 2. Country Skills
    c.execute('DROP TABLE IF EXISTS country_skills')
    c.execute('''CREATE TABLE country_skills (id INTEGER PRIMARY KEY AUTOINCREMENT, country_id INTEGER, skill_code TEXT, level INTEGER DEFAULT 1)''')

    # 3. Resources
    c.execute('DROP TABLE IF EXISTS resources')
    c.execute('''CREATE TABLE resources (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, value_per_gram REAL, difficulty_factor REAL, color_hex TEXT, required_equipment_type TEXT, state TEXT DEFAULT 'solid')''')
    resources = [
        ('Platinum', 28.0, 2.0, '#E5E4E2', 'laser', 'solid'), 
        ('Helium-3', 1000.0, 5.0, '#87CEFA', 'scoop', 'gas'),
        ('Water Ice', 0.1, 0.5, '#00FFFF', 'drill', 'solid'), 
        ('Iron-Nickel', 0.05, 0.8, '#B87333', 'laser', 'solid'),
        ('Gold', 55.0, 1.8, '#FFD700', 'laser', 'solid'), 
        ('Palladium', 35.0, 2.1, '#CED0DD', 'laser', 'solid'),
        ('Rare Earth Elements', 15.0, 2.5, '#FF00FF', 'laser', 'solid'), 
        ('Titanium', 12.0, 1.5, '#708090', 'drill', 'solid'),
        ('Diamond (Industrial)', 80.0, 3.0, '#E0FFFF', 'laser', 'solid'), 
        ('Anomalous Data', 5000.0, 10.0, '#FFFFFF', 'sensor', 'data'),
        ('Hawking Radiation', 15000.0, 15.0, '#FF4500', 'collector', 'energy'), 
        ('Energy Crystals', 2000.0, 8.0, '#00FF00', 'laser', 'solid'),
        ('Liquid Methane', 5.0, 1.2, '#FFA500', 'scoop', 'liquid'),
        ('Exotic Flora', 500.0, 3.0, '#7FFF00', 'manual', 'life'),
        ('Rare Gases', 100.0, 2.0, '#EE82EE', 'scoop', 'gas')
    ]
    c.executemany('INSERT INTO resources (name, value_per_gram, difficulty_factor, color_hex, required_equipment_type, state) VALUES (?, ?, ?, ?, ?, ?)', resources)

    # 4. Equipment
    c.execute('DROP TABLE IF EXISTS equipment')
    c.execute('''CREATE TABLE equipment (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, type TEXT, cost REAL, description TEXT, req_skill_code TEXT, req_skill_level INTEGER)''')
    equipment = [('Std. Ice Drill', 'drill', 5000.0, 'Basic drill.', 'mining', 1), ('Deep Core Bore', 'drill', 45000.0, 'Heavy drill.', 'mining', 2),
                 ('Sonic Resonance Drill', 'drill', 120000.0, 'Sound drill.', 'mining', 3), ('Mining Laser Mk.I', 'laser', 25000.0, 'Standard laser.', 'laser', 1),
                 ('Pulse Laser Mk.II', 'laser', 85000.0, 'Pulse laser.', 'laser', 2), ('Plasma Cutter Array', 'laser', 250000.0, 'Plasma array.', 'laser', 3),
                 ('Gas Scoop Array', 'scoop', 150000.0, 'Helium scoop.', 'gas', 1), ('Ion Net Collector', 'scoop', 400000.0, 'Net collector.', 'gas', 3),
                 ('Radiation Collector', 'collector', 500000.0, 'Hawking collector.', 'shielding', 2), ('Quantum Sensor', 'sensor', 300000.0, 'Dark matter sensor.', 'shielding', 1),
                 ('Gemini Neural Core', 'ai_core', 750000.0, 'Enhanced AI processing.', 'ai', 2),
                 ('Quantum Mirror Array', 'mirror', 1500000.0, 'Views light from the past.', 'chrono', 1)]
    c.executemany('INSERT INTO equipment (name, type, cost, description, req_skill_code, req_skill_level) VALUES (?, ?, ?, ?, ?, ?)', equipment)

    # 5. Phenomena
    c.execute('DROP TABLE IF EXISTS phenomena')
    c.execute('''CREATE TABLE phenomena (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, type TEXT, risk_factor REAL, durability_impact REAL, description TEXT, color_hex TEXT)''')
    phenomena = [('Black Hole Remnant', 'remnant', 0.8, 40.0, 'Extreme gravity.', '#000000'), ('Pulsar Beam', 'remnant', 0.6, 25.0, 'Radiation pulses.', '#ADD8E6'),
                 ('Active Nebula', 'nebula', 0.3, 5.0, 'Particulate clouds.', '#9370DB'), ('Dark Matter Pocket', 'force', 0.2, 10.0, 'Gravitational anomaly.', '#191970'),
                 ('Magnetar Surge', 'anomaly', 0.7, 30.0, 'EMP Surge.', '#FFD700')]
    c.executemany('INSERT INTO phenomena (name, type, risk_factor, durability_impact, description, color_hex) VALUES (?, ?, ?, ?, ?, ?)', phenomena)

    # 6. Countries
    c.execute('DROP TABLE IF EXISTS countries')
    c.execute('''CREATE TABLE countries (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, code TEXT, funds REAL DEFAULT 1000000000.0)''')
    countries = [('United Federation', 'UFP', 1000000000.0), ('United States', 'USA', 500000000.0), ('European Union', 'ESA', 500000000.0),
                 ('China', 'CNSA', 500000000.0), ('Japan', 'JAXA', 500000000.0), ('India', 'ISRO', 400000000.0),
                 ('Russia', 'ROS', 400000000.0), ('Brazil', 'AEB', 300000000.0)]
    c.executemany('INSERT INTO countries (name, code, funds) VALUES (?, ?, ?)', countries)

    # 7. Inventory & Ownership
    c.execute('DROP TABLE IF EXISTS inventory')
    c.execute('''CREATE TABLE inventory (id INTEGER PRIMARY KEY AUTOINCREMENT, country_id INTEGER, resource_id INTEGER, quantity REAL)''')
    c.execute('DROP TABLE IF EXISTS country_equipment')
    c.execute('''CREATE TABLE country_equipment (id INTEGER PRIMARY KEY AUTOINCREMENT, country_id INTEGER, equipment_id INTEGER, durability REAL DEFAULT 100.0)''')

    # 8. NEW: Country Relations (Human Emotions Simulator)
    c.execute('DROP TABLE IF EXISTS country_relations')
    c.execute('''CREATE TABLE country_relations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    country_a_id INTEGER,
                    country_b_id INTEGER,
                    affinity REAL DEFAULT 0.0,
                    last_interaction TEXT,
                    UNIQUE(country_a_id, country_b_id)
                )''')
    
    # 9. Planets
    c.execute('DROP TABLE IF EXISTS planets')
    c.execute('''CREATE TABLE planets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            type TEXT,
            sector_x INTEGER,
            sector_y INTEGER,
            sector_z INTEGER,
            discovered_by_country_id INTEGER,
            discovery_date TEXT,
            description TEXT,
            resource_richness REAL DEFAULT 1.0,
            gravity REAL DEFAULT 1.0,
            atmosphere_density REAL DEFAULT 1.0,
            image_style TEXT
        )''')

    # 10. Crew
    c.execute('DROP TABLE IF EXISTS crew')
    c.execute('''CREATE TABLE crew (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            role TEXT,
            country_id INTEGER,
            skill_level INTEGER DEFAULT 1,
            status TEXT DEFAULT 'Active',
            description TEXT
        )''')

    # 11. Ships
    c.execute('DROP TABLE IF EXISTS ships')
    c.execute('''CREATE TABLE ships (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            class TEXT,
            cost REAL,
            max_armor REAL,
            max_shield REAL,
            cargo_capacity REAL,
            description TEXT
        )''')
    ships_data = [
        ('Shuttle Mk.I', 'Shuttle', 500000.0, 100.0, 50.0, 5000.0, 'Basic shuttle.'),
        ('Science Scout', 'Science', 250000.0, 200.0, 300.0, 15000.0, 'Fast scout.'),
        ('Heavy Cruiser', 'Cruiser', 10000000.0, 1000.0, 800.0, 100000.0, 'Powerful vessel.')
    ]
    c.executemany('INSERT INTO ships (name, class, cost, max_armor, max_shield, cargo_capacity, description) VALUES (?, ?, ?, ?, ?, ?, ?)', ships_data)

    # 12. Country Ships
    c.execute('DROP TABLE IF EXISTS country_ships')
    c.execute('''CREATE TABLE country_ships (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER,
            ship_id INTEGER,
            name TEXT,
            current_armor REAL,
            current_shield REAL,
            is_active INTEGER DEFAULT 0
        )''')

    # 13. NEW: Transport Vessels (Planetside)
    c.execute('DROP TABLE IF EXISTS transport_vessels')
    c.execute('''CREATE TABLE transport_vessels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            type TEXT, -- 'Hovercraft' or 'Wheeled'
            cost REAL,
            max_armor REAL,
            max_capacity REAL, -- Grams
            max_fuel REAL DEFAULT 100.0,
            base_speed REAL,
            can_store_solid INTEGER DEFAULT 1,
            can_store_liquid INTEGER DEFAULT 0,
            can_store_gas INTEGER DEFAULT 0,
            description TEXT
        )''')
    vessels = [
        ('Dust Runner', 'Wheeled', 100000.0, 150.0, 20000.0, 100.0, 5.0, 1, 0, 0, 'Sturdy 6-wheeled rover.'),
        ('Sky Wraith', 'Hovercraft', 250000.0, 80.0, 15000.0, 150.0, 10.0, 1, 0, 0, 'Fast hovercraft for flat terrain.'),
        ('Heavy Hauler', 'Wheeled', 500000.0, 300.0, 100000.0, 200.0, 3.0, 1, 1, 0, 'Slow but massive capacity.'),
        ('Aero Scout', 'Hovercraft', 400000.0, 100.0, 10000.0, 120.0, 12.0, 1, 0, 1, 'Scout with gas containment.')
    ]
    c.executemany('''INSERT INTO transport_vessels (name, type, cost, max_armor, max_capacity, max_fuel, base_speed, can_store_solid, can_store_liquid, can_store_gas, description) 
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', vessels)

    # 14. NEW: Country Transport Vessels
    c.execute('DROP TABLE IF EXISTS country_transport_vessels')
    c.execute('''CREATE TABLE country_transport_vessels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER,
            vessel_id INTEGER,
            name TEXT,
            current_armor REAL,
            current_fuel REAL DEFAULT 100.0,
            current_x REAL DEFAULT 400,
            current_y REAL DEFAULT 200,
            is_active INTEGER DEFAULT 0,
            upgraded_liquid INTEGER DEFAULT 0,
            upgraded_gas INTEGER DEFAULT 0
        )''')

    # 15. NEW: Planetside Inventory
    c.execute('DROP TABLE IF EXISTS planetside_inventory')
    c.execute('''CREATE TABLE planetside_inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vessel_instance_id INTEGER,
            resource_id INTEGER,
            quantity REAL
        )''')

    c.execute('SELECT id FROM countries')
    ids = [r[0] for r in c.fetchall()]
    for a in ids:
        for b in ids:
            if a != b:
                # Random starting affinity (-20 to +40) to simulate initial biases
                affinity = random.uniform(-20, 40)
                c.execute('INSERT INTO country_relations (country_a_id, country_b_id, affinity) VALUES (?, ?, ?)', (a, b, affinity))
        
        # Initial Skills and Equipment
        c.execute('INSERT INTO country_equipment (country_id, equipment_id, durability) VALUES (?, 1, 100.0)', (a,))
        for code in ['mining', 'laser', 'robotics', 'gas', 'shielding', 'ai', 'chrono']:
             c.execute('INSERT INTO country_skills (country_id, skill_code, level) VALUES (?, ?, 1)', (a, code))
        
        # Initial Ship
        c.execute("INSERT INTO country_ships (country_id, ship_id, name, current_armor, current_shield, is_active) VALUES (?, 1, 'Pioneer-01', 100.0, 50.0, 1)", (a,))
        
        # Initial Transport Vessel
        c.execute("INSERT INTO country_transport_vessels (country_id, vessel_id, name, current_armor, current_fuel, is_active) VALUES (?, 1, 'Rover-01', 150.0, 100.0, 1)", (a,))

    conn.commit()
    conn.close()
    print("Database re-initialized with all tables, physics stats, and increased funds.")

if __name__ == '__main__':
    force_init = '--force' in sys.argv
    init_db(force=force_init)