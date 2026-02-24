import sqlite3
import random
import io
from PIL import Image, ImageDraw
import math
import pandas as pd
from fpdf import FPDF
from pptx import Presentation
from pptx.util import Inches, Pt
import datetime

DB_PATH = 'data/universe.db'

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL;')
    return conn

# --- Map & Scanning ---
def generate_sensor_map(scan_data, scan_x, scan_y, scan_z, moon_pos=None):
    width, height = 800, 500
    scale = 2.0
    img = Image.new('RGB', (width, height), color='black')
    draw = ImageDraw.Draw(img)
    
    view_width_units = width / scale
    view_height_units = height / scale
    min_x = scan_x - (view_width_units / 2)
    min_y = scan_y - (view_height_units / 2)

    def world_to_screen(wx, wy):
        sx = (wx - min_x) * scale
        sy = height - ((wy - min_y) * scale)
        return sx, sy

    for i in range(int(min_x // 50) * 50, int(min_x + view_width_units) + 50, 50):
        sx, _ = world_to_screen(i, 0)
        if 0 <= sx <= width: draw.line((sx, 0, sx, height), fill='#222222')
    for i in range(int(min_y // 50) * 50, int(min_y + view_height_units) + 50, 50):
        _, sy = world_to_screen(0, i)
        if 0 <= sy <= height: draw.line((0, sy, width, sy), fill='#222222')

    ex, ey = world_to_screen(0, 0)
    if -50 < ex < width + 50 and -50 < ey < height + 50:
        draw.ellipse([ex-12, ey-12, ex+12, ey+12], fill='#1E90FF', outline='white')
        draw.text((ex+15, ey-5), "TERRA (0,0)", fill="#1E90FF")

    if moon_pos:
        mx, my = world_to_screen(moon_pos['x'], moon_pos['y'])
        if -20 < mx < width + 20 and -20 < my < height + 20:
            draw.ellipse([mx-6, my-6, mx+6, my+6], fill='#AAAAAA', outline='white')
            draw.text((mx+10, my-5), "LUNA", fill="#AAAAAA")

    for item in scan_data:
        px, py = world_to_screen(item['x'], item['y'])
        if 0 <= px <= width and 0 <= py <= height:
            if item.get('type') == 'planet':
                # Draw Planet
                radius = 40
                p_color = '#FF6347' if 'Lava' in item['planet_type'] else \
                          '#32CD32' if 'Forest' in item['planet_type'] else \
                          '#00FFFF' if 'Ice' in item['planet_type'] else \
                          '#F4A460' # Default Rocky
                draw.ellipse([px-radius, py-radius, px+radius, py+radius], fill=p_color, outline='white', width=2)
                draw.text((px-20, py+radius+5), f"PLANET: {item['name']}", fill=p_color)
            elif item.get('type') == 'phenomenon':
                color = item['color_hex']
                draw.ellipse([px-10, py-10, px+10, py+10], outline=color, width=2)
                draw.text((px+12, py+12), f"ANOMALY #{item['scan_index']}", fill=color)
            else:
                color = item['color_hex']
                draw.rectangle([px-3, py-3, px+3, py+3], fill=color)
                draw.text((px+5, py+5), f"#{item['scan_index']}", fill=color)

    draw.text((10, 10), f"SECTOR: [{scan_x}, {scan_y}, {scan_z}]", fill="#FF9900")
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)
    return img_byte_arr

def generate_planet_visual(planet_type, seed_name):
    # Procedural generation based on type
    size = 300
    img = Image.new('RGB', (size, size), color='black')
    draw = ImageDraw.Draw(img)
    
    # Hash name for consistent random generation
    random.seed(seed_name)
    
    # Define palette based on type
    if 'Lava' in planet_type:
        base_color = (139, 0, 0)
        accent_color = (255, 69, 0)
        atmosphere_color = (255, 140, 0)
    elif 'Forest' in planet_type:
        base_color = (34, 139, 34)
        accent_color = (0, 100, 0)
        atmosphere_color = (135, 206, 235)
    elif 'Ice' in planet_type:
        base_color = (224, 255, 255)
        accent_color = (176, 224, 230)
        atmosphere_color = (240, 255, 255)
    elif 'Gas' in planet_type:
        base_color = (random.randint(100, 200), random.randint(50, 150), random.randint(100, 200))
        accent_color = (random.randint(50, 100), random.randint(20, 80), random.randint(50, 100))
        atmosphere_color = None
    else: # Rocky
        base_color = (160, 82, 45)
        accent_color = (139, 69, 19)
        atmosphere_color = (200, 200, 200)

    # Draw Planet Base
    cx, cy, r = size//2, size//2, 100
    draw.ellipse([cx-r, cy-r, cx+r, cy+r], fill=base_color)
    
    # Add Texture
    for _ in range(20):
        # Random patches/bands
        if 'Gas' in planet_type:
            # Bands
            y = random.randint(cy-r, cy+r)
            h = random.randint(5, 20)
            draw.rectangle([cx-r, y, cx+r, y+h], fill=accent_color)
        else:
            # Craters/Patches
            px = random.randint(cx-r+20, cx+r-20)
            py = random.randint(cy-r+20, cy+r-20)
            pr = random.randint(5, 20)
            draw.ellipse([px-pr, py-pr, px+pr, py+pr], fill=accent_color)

    # Re-draw mask to keep circle shape clean (simple clipping hack)
    mask = Image.new('L', (size, size), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.ellipse([cx-r, cy-r, cx+r, cy+r], fill=255)
    
    # Apply shading (Shadow)
    shadow = Image.new('RGBA', (size, size), (0,0,0,0))
    shadow_draw = ImageDraw.Draw(shadow)
    # Crescent shadow
    shadow_draw.pieslice([cx-r-20, cy-r, cx+r+20, cy+r], 90, 270, fill=(0, 0, 0, 150))
    
    img.paste(shadow, (0,0), shadow)

    # Atmosphere glow
    if atmosphere_color:
        draw.ellipse([cx-r-5, cy-r-5, cx+r+5, cy+r+5], outline=atmosphere_color, width=2)

    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)
    return img_byte_arr

def get_planet_pois(planet_id):
    conn = get_db_connection()
    planet = conn.execute('SELECT * FROM planets WHERE id = ?', (planet_id,)).fetchone()
    conn.close()
    if not planet: return []

    # Deterministic seed
    random.seed(planet['name'])
    width, height = 800, 400
    num_pois = random.randint(2, 5)
    pois = []
    for i in range(num_pois):
        px = random.randint(50, width-50)
        py = random.randint(50, height-50)
        poi_type = random.choice(['RUINS', 'MINERALS', 'LIFE', 'ENERGY'])
        color = '#FFD700'
        if poi_type == 'RUINS': color = '#FF00FF'
        elif poi_type == 'LIFE': color = '#00FF00'
        elif poi_type == 'ENERGY': color = '#00FFFF'
        
        pois.append({
            'id': i,
            'x': px,
            'y': py,
            'type': poi_type,
            'color': color
        })
    return pois

def generate_surface_map(planet_id):
    conn = get_db_connection()
    planet = conn.execute('SELECT * FROM planets WHERE id = ?', (planet_id,)).fetchone()
    conn.close()
    
    if not planet: return None

    # Deterministic seed for terrain
    random.seed(planet['name'])
    
    width, height = 800, 400
    img = Image.new('RGB', (width, height), color='black')
    draw = ImageDraw.Draw(img)
    
    # Background based on type
    p_type = planet['type']
    if 'Lava' in p_type: bg = (50, 0, 0); fg = (139, 0, 0)
    elif 'Forest' in p_type: bg = (0, 50, 0); fg = (34, 139, 34)
    elif 'Ice' in p_type: bg = (200, 250, 255); fg = (255, 255, 255)
    elif 'Gas' in p_type: bg = (70, 0, 70); fg = (120, 50, 150) # Clouds
    else: bg = (100, 50, 0); fg = (160, 82, 45) # Rocky
    
    draw.rectangle([0, 0, width, height], fill=bg)
    
    # Draw Terrain Features
    for _ in range(30):
        x = random.randint(0, width)
        y = random.randint(0, height)
        r = random.randint(20, 80)
        draw.ellipse([x-r, y-r, x+r, y+r], fill=fg, outline=None)
        
    # Draw Grid
    for x in range(0, width, 50):
        draw.line((x, 0, x, height), fill=(0,0,0,50))
    for y in range(0, height, 50):
        draw.line((0, y, width, y), fill=(0,0,0,50))
        
    # Generate POIs using the shared helper
    pois = get_planet_pois(planet_id)
    for poi in pois:
        px, py = poi['x'], poi['y']
        color = poi['color']
        
        # Draw Marker
        draw.ellipse([px-8, py-8, px+8, py+8], outline=color, width=2)
        draw.line((px-12, py, px+12, py), fill=color, width=2)
        draw.line((px, py-12, px, py+12), fill=color, width=2)
        draw.text((px+10, py-10), f"{poi['type']} READING", fill=color)

    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)
    return img_byte_arr

def generate_ship_visual(ship_class):
    # Top-down ship silhouette
    size = 100
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    draw = ImageDraw.Draw(img)
    
    color = (200, 200, 200, 255) # Starfleet Gray
    
    if 'Shuttle' in ship_class:
        # Simple boxy shape
        draw.rectangle([30, 20, 70, 80], fill=color)
        draw.rectangle([35, 15, 65, 30], fill=(100, 100, 255, 255)) # Windows
    elif 'Science' in ship_class:
        # Oval saucer + small nacelles
        draw.ellipse([20, 30, 80, 70], fill=color)
        draw.rectangle([25, 65, 35, 90], fill=(255, 0, 0, 255)) # Nacelle Red
        draw.rectangle([65, 65, 75, 90], fill=(255, 0, 0, 255))
    elif 'Cruiser' in ship_class:
        # Classic Enterprise shape
        draw.ellipse([20, 10, 80, 50], fill=color) # Saucer
        draw.rectangle([45, 45, 55, 75], fill=color) # Neck
        draw.rectangle([10, 70, 30, 95], fill=(50, 100, 255, 255)) # Nacelle Blue
        draw.rectangle([70, 70, 90, 95], fill=(50, 100, 255, 255))
    else: # Default
        draw.polygon([(50, 10), (20, 90), (80, 90)], fill=color)

    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)
    return img_byte_arr

def generate_planet_name():
    prefixes = ['Kep', 'Gliese', 'Prox', 'Trapp', 'Cent', 'Vega', 'Sol', 'Xen', 'Nov']
    suffixes = ['-b', '-c', '-prime', '-IV', '-X', ' Major', ' Minor', 'field']
    return random.choice(prefixes) + random.choice(suffixes) + "-" + str(random.randint(1, 99))

def perform_scan(center_x, center_y, center_z, day_offset=0):
    conn = get_db_connection()
    resources_db = conn.execute('SELECT * FROM resources').fetchall()
    phenomena_db = conn.execute('SELECT * FROM phenomena').fetchall()
    
    # Check for existing planet
    planet = conn.execute('SELECT * FROM planets WHERE sector_x = ? AND sector_y = ? AND sector_z = ?', 
                          (center_x, center_y, center_z)).fetchone()
    
    scan_results = []
    
    # If no planet exists, chance to spawn one
    if not planet and random.random() < 0.2: # 20% chance per sector scan
        p_name = generate_planet_name()
        p_type = random.choice(['Rocky World', 'Gas Giant', 'Ice World', 'Lava World', 'Forest World'])
        
        # New Realism Stats
        gravity = round(random.uniform(0.1, 2.5), 2)
        atmosphere = round(random.uniform(0, 1.5), 2)
        if 'Gas' in p_type: gravity = round(random.uniform(2.0, 5.0), 2); atmosphere = round(random.uniform(1.0, 5.0), 2)

        conn.execute('''INSERT INTO planets (name, type, sector_x, sector_y, sector_z, discovery_date, description, gravity, atmosphere_density)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''', 
                        (p_name, p_type, center_x, center_y, center_z, datetime.datetime.now().strftime("%Y-%m-%d"), "A newly discovered world.", gravity, atmosphere))
        conn.commit()
        planet = conn.execute('SELECT * FROM planets WHERE sector_x = ? AND sector_y = ? AND sector_z = ?', 
                          (center_x, center_y, center_z)).fetchone()

    conn.close()

    if planet:
        scan_results.append({
            'scan_index': 0,
            'type': 'planet',
            'id': planet['id'], # Added ID for hacking route
            'name': planet['name'],
            'planet_type': planet['type'],
            'x': center_x, # Planet is at sector center
            'y': center_y,
            'z': center_z,
            'description': planet['description'],
            'discovered_by': planet['discovered_by_country_id']
        })

    angle = (day_offset % 27.3) / 27.3 * math.pi * 2
    moon_dist = 384
    moon_pos = {'x': math.cos(angle) * moon_dist, 'y': math.sin(angle) * moon_dist, 'z': 0}

    # Generate Resources
    if random.random() > 0.1:
        num_items = random.randint(3, 10)
        for i in range(num_items):
            res = random.choice(resources_db)
            rel_x = random.randint(-180, 180)
            rel_y = random.randint(-100, 100)
            rel_z = random.randint(-50, 50)
            quantity = random.randint(50, 10000)
            
            scan_results.append({
                'scan_index': i + 1,
                'type': 'resource',
                'resource_id': res['id'],
                'name': res['name'],
                'color_hex': res['color_hex'],
                'value_per_gram': res['value_per_gram'],
                'difficulty': res['difficulty_factor'],
                'required_equipment': res['required_equipment_type'],
                'quantity': quantity,
                'x': center_x + rel_x,
                'y': center_y + rel_y,
                'z': center_z + rel_z
            })
            
    # Generate Phenomena
    if random.random() > 0.3:
        num_phen = random.randint(1, 3)
        for i in range(num_phen):
            phen = random.choice(phenomena_db)
            rel_x = random.randint(-180, 180)
            rel_y = random.randint(-100, 100)
            rel_z = random.randint(-50, 50)
            
            scan_results.append({
                'scan_index': len(scan_results) + 1,
                'type': 'phenomenon',
                'phenomenon_id': phen['id'],
                'name': phen['name'],
                'phen_type': phen['type'],
                'color_hex': phen['color_hex'],
                'risk_factor': phen['risk_factor'],
                'durability_impact': phen['durability_impact'],
                'description': phen['description'],
                'x': center_x + rel_x,
                'y': center_y + rel_y,
                'z': center_z + rel_z,
                'required_equipment': 'sensor' if phen['type'] == 'force' else 'collector'
            })
            
    return scan_results, moon_pos

def calculate_mining_prediction(resource_id, quantity, distance_units):
    conn = get_db_connection()
    res = conn.execute('SELECT * FROM resources WHERE id = ?', (resource_id,)).fetchone()
    conn.close()

    if not res: return None
    
    diff = res['difficulty_factor']
    dist_mult = 1.0 + (distance_units / 1000.0)

    humans_needed = math.ceil((quantity / 1000.0) * diff * dist_mult)
    ai_needed = math.ceil((quantity / 200.0) * diff * dist_mult)
    time_hours = round((quantity / 150.0) * diff * dist_mult, 1)
    
    cost_euros = ((humans_needed * 2000) + (ai_needed * 5000) + (time_hours * 500))
    
    value_mult = 1.0
    if res['name'] in ['Hawking Radiation', 'Anomalous Data', 'Energy Crystals']:
        value_mult = 1.5

    return {
        'resource_id': res['id'],
        'resource_name': res['name'],
        'required_equipment': res['required_equipment_type'],
        'quantity': quantity,
        'humans': humans_needed,
        'ai_drones': ai_needed,
        'time_hours': time_hours,
        'total_cost': round(cost_euros, 2),
        'total_value': round(quantity * res['value_per_gram'] * value_mult, 2),
        'profit_margin': round((quantity * res['value_per_gram'] * value_mult) - cost_euros, 2)
    }

def calculate_phenomenon_prediction(phen_id, dist_units):
    conn = get_db_connection()
    phen = conn.execute('SELECT * FROM phenomena WHERE id = ?', (phen_id,)).fetchone()
    
    resource_map = {
        'remnant': 'Hawking Radiation',
        'force': 'Anomalous Data',
        'anomaly': 'Energy Crystals',
        'nebula': 'Helium-3'
    }
    res_name = resource_map.get(phen['type'], 'Anomalous Data')
    res = conn.execute('SELECT * FROM resources WHERE name = ?', (res_name,)).fetchone()
    conn.close()

    if not res: return None
    
    dist_mult = 1.0 + (dist_units / 1000.0)
    quantity = random.randint(500, 2000)
    diff = res['difficulty_factor'] * 2.5
    
    humans_needed = math.ceil((quantity / 500.0) * diff * dist_mult)
    ai_needed = math.ceil((quantity / 100.0) * diff * dist_mult)
    time_hours = round((quantity / 100.0) * diff * dist_mult, 1)
    
    cost_euros = ((humans_needed * 5000) + (ai_needed * 10000) + (time_hours * 1000))
    
    return {
        'resource_id': res['id'],
        'resource_name': res['name'],
        'required_equipment': 'sensor' if phen['type'] == 'force' else 'shielding',
        'quantity': quantity,
        'humans': humans_needed,
        'ai_drones': ai_needed,
        'time_hours': time_hours,
        'total_cost': round(cost_euros, 2),
        'total_value': round(quantity * res['value_per_gram'] * 2.5, 2),
        'profit_margin': round((quantity * res['value_per_gram'] * 2.5) - cost_euros, 2),
        'is_phenomenon': True,
        'phenomenon_name': phen['name'],
        'risk_factor': phen['risk_factor']
    }

def execute_mining_operation(country_id, resource_id, quantity, method_risk, cost):
    conn = get_db_connection()
    cur = conn.execute('SELECT funds FROM countries WHERE id = ?', (country_id,))
    funds = cur.fetchone()['funds']
    
    if funds < cost:
        conn.close()
        return False, "INSUFFICIENT FUNDS FOR OPERATION."
    
    # Check Active Ship
    ship_row = conn.execute('''
        SELECT cs.*, s.max_shield as base_shield, s.max_armor as base_armor, s.cargo_capacity as base_capacity, s.name as ship_class_name
        FROM country_ships cs
        JOIN ships s ON cs.ship_id = s.id
        WHERE cs.country_id = ? AND cs.is_active = 1
    ''', (country_id,)).fetchone()
    
    if not ship_row:
        conn.close()
        return False, "NO ACTIVE STARSHIP DESIGNATED."

    # Apply Upgrades to Stats
    ship = dict(ship_row)
    upgrades = conn.execute('SELECT * FROM ship_upgrades WHERE ship_instance_id = ?', (ship['id'],)).fetchall()
    
    ship['max_armor'] = ship['base_armor']
    ship['max_shield'] = ship['base_shield']
    ship['cargo_capacity'] = ship['base_capacity']
    
    for u in upgrades:
        lvl = u['level']
        if u['upgrade_type'] == 'armor':
            ship['max_armor'] += ship['base_armor'] * 0.1 * lvl
        elif u['upgrade_type'] == 'shield':
            ship['max_shield'] += ship['base_shield'] * 0.1 * lvl
        elif u['upgrade_type'] == 'cargo':
            ship['cargo_capacity'] += ship['base_capacity'] * 0.2 * lvl

    if ship['current_armor'] <= 0:
        conn.close()
        return False, "SHIP CRITICALLY DAMAGED. REPAIRS REQUIRED."

    # Check Cargo Capacity
    inv = conn.execute('SELECT SUM(quantity) as total FROM inventory WHERE country_id = ?', (country_id,)).fetchone()
    current_load = inv['total'] if inv['total'] else 0
    if current_load + quantity > ship['cargo_capacity']:
        conn.close()
        return False, f"CARGO CAPACITY EXCEEDED. LIMIT: {ship['cargo_capacity']:.0f}g"

    res = conn.execute('SELECT required_equipment_type, name, difficulty_factor FROM resources WHERE id = ?', (resource_id,)).fetchone()
    req_type = res['required_equipment_type']
    
    equip = conn.execute('''
        SELECT ce.id, ce.durability, e.name 
        FROM country_equipment ce
        JOIN equipment e ON ce.equipment_id = e.id
        WHERE ce.country_id = ? AND e.type = ?
        ORDER BY ce.durability DESC LIMIT 1
    ''', (country_id, req_type)).fetchone()
    
    if not equip or equip['durability'] <= 0:
        conn.close()
        return False, f"CRITICAL: {req_type.upper()} EQUIPMENT IS DAMAGED OR MISSING."

    conn.execute('UPDATE countries SET funds = ? WHERE id = ?', (funds - cost, country_id))
    
    # Calculate Hazard Damage
    hazard_damage = 0
    if res['name'] in ['Hawking Radiation', 'Black Hole Remnant']:
        # Shield Check
        if ship['current_shield'] < 50:
            conn.close()
            return False, "SHIELDS TOO LOW FOR HIGH-GRAVITY OPERATION."
        hazard_damage = random.randint(10, 30)
    elif res['name'] in ['Anomalous Data', 'Energy Crystals']:
        hazard_damage = random.randint(5, 15)
        
    # Apply Damage to Shield First
    new_shield = max(0, ship['current_shield'] - hazard_damage)
    shield_loss = ship['current_shield'] - new_shield
    remaining_damage = hazard_damage - shield_loss
    
    # Then Armor
    new_armor = max(0, ship['current_armor'] - remaining_damage)
    conn.execute('UPDATE country_ships SET current_shield = ?, current_armor = ? WHERE id = ?', 
                 (new_shield, new_armor, ship['id']))
    
    # Equipment Wear
    wear_tear = random.uniform(1.0, 5.0)
    new_durability = max(0, equip['durability'] - wear_tear)
    conn.execute('UPDATE country_equipment SET durability = ? WHERE id = ?', (new_durability, equip['id']))

    if new_armor <= 0:
        conn.commit()
        conn.close()
        return False, f"CATASTROPHIC FAILURE: {ship['name']} DESTROYED BY ENVIRONMENTAL HAZARDS."

    if random.random() < method_risk:
        conn.commit()
        conn.close()
        return False, f"OPERATION FAILED: Extraction aborted due to instability. Hull at {new_armor:.0f}."

    cur = conn.execute('SELECT * FROM inventory WHERE country_id = ? AND resource_id = ?', 
                       (country_id, resource_id))
    row = cur.fetchone()
    
    if row:
        new_qty = row['quantity'] + quantity
        conn.execute('UPDATE inventory SET quantity = ? WHERE id = ?', (new_qty, row['id']))
    else:
        conn.execute('INSERT INTO inventory (country_id, resource_id, quantity) VALUES (?, ?, ?)',
                     (country_id, resource_id, quantity))
    
    conn.commit()
    conn.close()
    return True, f"SUCCESS. Secured {quantity}g. {ship['name']} Integrity: {new_armor:.0f}/{ship['max_armor']:.0f}. Shields: {new_shield:.0f}"

# --- Bartering & Diplomacy ---

def get_relation_affinity(country_a, country_b):
    conn = get_db_connection()
    # Normalize order so we check both ways
    c1, c2 = min(country_a, country_b), max(country_a, country_b)
    rel = conn.execute('SELECT affinity FROM country_relations WHERE country_a_id = ? AND country_b_id = ?', (c1, c2)).fetchone()
    conn.close()
    return rel['affinity'] if rel else 0.0

def update_affinity(country_a, country_b, amount):
    conn = get_db_connection()
    c1, c2 = min(country_a, country_b), max(country_a, country_b)
    conn.execute('UPDATE country_relations SET affinity = affinity + ? WHERE country_a_id = ? AND country_b_id = ?', (amount, c1, c2))
    conn.commit()
    conn.close()

def get_market_inventory(country_id):
    conn = get_db_connection()
    inventory = conn.execute('''
        SELECT r.id as resource_id, r.name, r.value_per_gram, i.quantity, r.color_hex 
        FROM inventory i
        JOIN resources r ON i.resource_id = r.id
        WHERE i.country_id = ? AND i.quantity > 0
    ''', (country_id,)).fetchall()
    
    market_data = []
    all_countries = conn.execute('SELECT * FROM countries WHERE id != ?', (country_id,)).fetchall()
    
    for item in inventory:
        bids = []
        num_bids = random.randint(1, 3)
        potential_buyers = random.sample(all_countries, min(len(all_countries), num_bids))
        for buyer in potential_buyers:
            affinity = get_relation_affinity(country_id, buyer['id'])
            
            # Emotional Pricing: Friend bonus (pay more) or Rival penalty (lowball)
            # Affinity range typically -100 to 100
            price_mult = 1.0 + (affinity / 200.0) # -0.5 to +0.5 shift
            base_val = item['value_per_gram']
            bid_price = base_val * price_mult * random.uniform(0.9, 1.3)
            
            bids.append({
                'buyer_id': buyer['id'],
                'buyer_name': buyer['name'],
                'affinity': round(affinity, 1),
                'price_per_gram': round(bid_price, 2),
                'total_offer': round(bid_price * item['quantity'], 2)
            })
        market_data.append({
            'resource_id': item['resource_id'],
            'name': item['name'],
            'quantity': item['quantity'],
            'base_value': item['value_per_gram'],
            'color': item['color_hex'],
            'bids': bids
        })
    conn.close()
    return market_data

def execute_trade(seller_id, buyer_id, resource_id, quantity, price_per_gram):
    conn = get_db_connection()
    total_cost = quantity * price_per_gram
    
    buyer = conn.execute('SELECT funds FROM countries WHERE id = ?', (buyer_id,)).fetchone()
    if buyer['funds'] < total_cost:
        conn.close()
        return False, "BUYER HAS INSUFFICIENT FUNDS."
        
    seller_inv = conn.execute('SELECT quantity, id FROM inventory WHERE country_id = ? AND resource_id = ?', (seller_id, resource_id)).fetchone()
    if not seller_inv or seller_inv['quantity'] < quantity:
        conn.close()
        return False, "INSUFFICIENT INVENTORY."
        
    conn.execute('UPDATE countries SET funds = funds - ? WHERE id = ?', (total_cost, buyer_id))
    conn.execute('UPDATE countries SET funds = funds + ? WHERE id = ?', (total_cost, seller_id))
    
    new_seller_qty = seller_inv['quantity'] - quantity
    if new_seller_qty <= 0:
        conn.execute('DELETE FROM inventory WHERE id = ?', (seller_inv['id'],))
    else:
        conn.execute('UPDATE inventory SET quantity = ? WHERE id = ?', (new_seller_qty, seller_inv['id']))
        
    buyer_inv = conn.execute('SELECT quantity, id FROM inventory WHERE country_id = ? AND resource_id = ?', (buyer_id, resource_id)).fetchone()
    if buyer_inv:
        conn.execute('UPDATE inventory SET quantity = quantity + ? WHERE id = ?', (quantity, buyer_inv['id']))
    else:
        conn.execute('INSERT INTO inventory (country_id, resource_id, quantity) VALUES (?, ?, ?)', (buyer_id, resource_id, quantity))

    conn.commit()
    conn.close()
    
    # Successful trade improves relationships!
    update_affinity(seller_id, buyer_id, 5.0)
    
    return True, f"TRADE SUCCESSFUL. Affinity with buyer increased."

def get_countries():
    conn = get_db_connection()
    countries = conn.execute('SELECT * FROM countries').fetchall()
    conn.close()
    return [dict(c) for c in countries]

def get_country_details(country_id):
    conn = get_db_connection()
    country = conn.execute('SELECT * FROM countries WHERE id = ?', (country_id,)).fetchone()
    conn.close()
    return dict(country) if country else None

def get_available_equipment():
    conn = get_db_connection()
    eq = conn.execute('SELECT * FROM equipment').fetchall()
    conn.close()
    return [dict(e) for e in eq]

def get_country_equipment(country_id):
    conn = get_db_connection()
    eq = conn.execute('''
        SELECT ce.id as instance_id, e.id as catalog_id, e.name, e.type, e.description, ce.durability, e.cost
        FROM country_equipment ce
        JOIN equipment e ON ce.equipment_id = e.id
        WHERE ce.country_id = ?
    ''', (country_id,)).fetchall()
    conn.close()
    return [dict(e) for e in eq]

def repair_equipment(country_id, ce_id):
    conn = get_db_connection()
    equip = conn.execute('''
        SELECT ce.durability, e.cost, e.name
        FROM country_equipment ce
        JOIN equipment e ON ce.equipment_id = e.id
        WHERE ce.id = ? AND ce.country_id = ?
    ''', (ce_id, country_id)).fetchone()
    
    if not equip:
        conn.close()
        return False, "EQUIPMENT NOT FOUND."
    
    if equip['durability'] >= 100:
        conn.close()
        return False, "EQUIPMENT ALREADY AT 100%."
    
    repair_cost = (100 - equip['durability']) / 100.0 * equip['cost'] * 0.8
    funds = conn.execute('SELECT funds FROM countries WHERE id = ?', (country_id,)).fetchone()['funds']
    
    if funds < repair_cost:
        conn.close()
        return False, f"INSUFFICIENT FUNDS. NEED €{repair_cost:,.2f}"
        
    conn.execute('UPDATE countries SET funds = funds - ? WHERE id = ?', (repair_cost, country_id))
    conn.execute('UPDATE country_equipment SET durability = 100.0 WHERE id = ?', (ce_id,))
    conn.commit()
    conn.close()
    return True, f"REPAIRED {equip['name']} FOR €{repair_cost:,.2f}."

def check_mining_capability(country_id, required_type):
    conn = get_db_connection()
    row = conn.execute('''
        SELECT count(*) 
        FROM country_equipment ce
        JOIN equipment e ON ce.equipment_id = e.id
        WHERE ce.country_id = ? AND e.type = ? AND ce.durability > 0
    ''', (country_id, required_type)).fetchone()
    conn.close()
    return row[0] > 0

def get_country_skills(country_id):
    conn = get_db_connection()
    skills = conn.execute('''
        SELECT cs.skill_code, cs.level, s.name, s.description, s.id as skill_def_id
        FROM country_skills cs
        JOIN skills s ON cs.skill_code = s.code
        WHERE cs.country_id = ?
    ''', (country_id,)).fetchall()
    conn.close()
    return [dict(s) for s in skills]

def train_skill(country_id, skill_code):
    conn = get_db_connection()
    curr = conn.execute('SELECT level FROM country_skills WHERE country_id = ? AND skill_code = ?', (country_id, skill_code)).fetchone()
    if not curr: return False, "SKILL NOT FOUND"
    current_level = curr['level']
    if current_level >= 3:
        conn.close()
        return False, "MAX LEVEL REACHED."
    cost = 100000.0 if current_level == 1 else 500000.0
    funds = conn.execute('SELECT funds FROM countries WHERE id = ?', (country_id,)).fetchone()['funds']
    if funds < cost:
        conn.close()
        return False, f"INSUFFICIENT FUNDS. NEED €{cost:,.0f}"
    conn.execute('UPDATE countries SET funds = funds - ? WHERE id = ?', (cost, country_id))
    conn.execute('UPDATE country_skills SET level = level + 1 WHERE country_id = ? AND skill_code = ?', (country_id, skill_code))
    conn.commit()
    conn.close()
    return True, f"TRAINING COMPLETE. {skill_code.upper()} LEVEL {current_level + 1}."

def purchase_equipment(country_id, equipment_id):
    conn = get_db_connection()
    country = conn.execute('SELECT funds FROM countries WHERE id = ?', (country_id,)).fetchone()
    item = conn.execute('SELECT * FROM equipment WHERE id = ?', (equipment_id,)).fetchone()
    if country['funds'] < item['cost']:
        conn.close()
        return False, "INSUFFICIENT FUNDS"
    req_code = item['req_skill_code']
    req_level = item['req_skill_level']
    user_skill = conn.execute('SELECT level FROM country_skills WHERE country_id = ? AND skill_code = ?', (country_id, req_code)).fetchone()
    if not user_skill or user_skill['level'] < req_level:
        conn.close()
        return False, f"SKILL LEVEL TOO LOW."
    conn.execute('UPDATE countries SET funds = ? WHERE id = ?', (country['funds'] - item['cost'], country_id))
    conn.execute('INSERT INTO country_equipment (country_id, equipment_id, durability) VALUES (?, ?, 100.0)', (country_id, equipment_id))
    conn.commit()
    conn.close()
    return True, f"PURCHASED {item['name']}"

def export_as_spreadsheet(country_id):
    conn = get_db_connection()
    inv = conn.execute('SELECT r.name as Resource, i.quantity as Grams, r.value_per_gram as EuroPerGram FROM inventory i JOIN resources r ON i.resource_id = r.id WHERE i.country_id = ?', (country_id,)).fetchall()
    equip = conn.execute('SELECT e.name as Equipment, e.type as Type, ce.durability FROM country_equipment ce JOIN equipment e ON ce.equipment_id = e.id WHERE ce.country_id = ?', (country_id,)).fetchall()
    conn.close()
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        pd.DataFrame([dict(x) for x in inv]).to_excel(writer, sheet_name='Inventory', index=False)
        pd.DataFrame([dict(x) for x in equip]).to_excel(writer, sheet_name='Equipment', index=False)
    output.seek(0)
    return output

def export_as_pdf(country_id, country_name, funds):
    conn = get_db_connection()
    
    # 1. Fetch all data
    inventory = conn.execute('''
        SELECT r.name, i.quantity 
        FROM inventory i 
        JOIN resources r ON i.resource_id = r.id 
        WHERE i.country_id = ? AND i.quantity > 0
    ''', (country_id,)).fetchall()
    
    equipment = conn.execute('''
        SELECT e.name, e.type, ce.durability 
        FROM country_equipment ce 
        JOIN equipment e ON ce.equipment_id = e.id 
        WHERE ce.country_id = ?
    ''', (country_id,)).fetchall()
    
    ships = conn.execute('''
        SELECT cs.name, s.class, cs.current_armor, cs.current_shield, cs.is_active
        FROM country_ships cs 
        JOIN ships s ON cs.ship_id = s.id 
        WHERE cs.country_id = ?
    ''', (country_id,)).fetchall()
    
    vessels = conn.execute('''
        SELECT ctv.name, tv.name as model, tv.type, ctv.current_armor, ctv.current_fuel, ctv.is_active
        FROM country_transport_vessels ctv 
        JOIN transport_vessels tv ON ctv.vessel_id = tv.id 
        WHERE ctv.country_id = ?
    ''', (country_id,)).fetchall()
    
    crew = conn.execute('''
        SELECT name, role, skill_level 
        FROM crew 
        WHERE country_id = ?
    ''', (country_id,)).fetchall()
    
    skills = conn.execute('''
        SELECT s.name, cs.level 
        FROM country_skills cs 
        JOIN skills s ON cs.skill_code = s.code 
        WHERE cs.country_id = ?
    ''', (country_id,)).fetchall()
    
    conn.close()

    # 2. Generate PDF
    pdf = FPDF()
    pdf.add_page()
    
    # Header
    pdf.set_font("Arial", 'B', 20)
    pdf.cell(0, 15, txt="SPACE RESOURCE MINER - MISSION REPORT", ln=True, align='C')
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, txt=f"COUNTRY: {country_name.upper()}", ln=True, align='C')
    pdf.cell(0, 10, txt=f"REPORT GENERATED: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}", ln=True, align='C')
    pdf.ln(5)
    
    # Financials
    pdf.set_font("Arial", 'B', 12)
    pdf.set_fill_color(200, 220, 255)
    pdf.cell(0, 10, txt=f"REMAINING FUNDS: EURO {funds:,.2f}", ln=True, fill=True)
    pdf.ln(5)

    # 1. Resources (Inventory)
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, txt="CURRENT RESOURCE INVENTORY", ln=True)
    pdf.set_font("Arial", '', 10)
    if not inventory:
        pdf.cell(0, 10, txt="No resources in inventory.", ln=True)
    else:
        for item in inventory:
            pdf.cell(0, 8, txt=f"- {item['name']}: {item['quantity']:,} grams", ln=True)
    pdf.ln(5)

    # 2. Equipment
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, txt="OWNED EQUIPMENT", ln=True)
    pdf.set_font("Arial", '', 10)
    if not equipment:
        pdf.cell(0, 10, txt="No equipment owned.", ln=True)
    else:
        for item in equipment:
            pdf.cell(0, 8, txt=f"- {item['name']} ({item['type']}): {item['durability']}% Durability", ln=True)
    pdf.ln(5)

    # 3. Spacecraft (Ships)
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, txt="SPACE FLEET (STARSHIPS)", ln=True)
    pdf.set_font("Arial", '', 10)
    if not ships:
        pdf.cell(0, 10, txt="No starships in fleet.", ln=True)
    else:
        for ship in ships:
            status = "[ACTIVE]" if ship['is_active'] else ""
            pdf.cell(0, 8, txt=f"- {ship['name']} ({ship['class']} Class) {status}", ln=True)
            pdf.cell(0, 8, txt=f"  Armor: {ship['current_armor']:.0f}, Shields: {ship['current_shield']:.0f}", ln=True)
    pdf.ln(5)

    # 4. Landcraft (Transport Vessels)
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, txt="PLANETSIDE TRANSPORT FLEET", ln=True)
    pdf.set_font("Arial", '', 10)
    if not vessels:
        pdf.cell(0, 10, txt="No transport vessels owned.", ln=True)
    else:
        for v in vessels:
            status = "[ACTIVE]" if v['is_active'] else ""
            pdf.cell(0, 8, txt=f"- {v['name']} ({v['model']} - {v['type']}) {status}", ln=True)
            pdf.cell(0, 8, txt=f"  Armor: {v['current_armor']:.0f}, Fuel: {v['current_fuel']:.0f}", ln=True)
    pdf.ln(5)

    # 5. Crew
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, txt="CREW ROSTER", ln=True)
    pdf.set_font("Arial", '', 10)
    if not crew:
        pdf.cell(0, 10, txt="No crew members recruited.", ln=True)
    else:
        for member in crew:
            pdf.cell(0, 8, txt=f"- {member['name']} ({member['role']}): Skill Level {member['skill_level']}", ln=True)
    pdf.ln(5)

    # 6. Skills
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, txt="COUNTRY TRAINING & SKILLS", ln=True)
    pdf.set_font("Arial", '', 10)
    for skill in skills:
        pdf.cell(0, 8, txt=f"- {skill['name']}: Level {skill['level']}", ln=True)

    output = io.BytesIO()
    pdf.output(output)
    output.seek(0)
    return output

def export_as_pptx(country_id, country_name, funds):
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "MISSION BRIEFING"
    output = io.BytesIO()
    prs.save(output)
    output.seek(0)
    return output

# --- Crew Management ---

def get_crew_roster(country_id):
    conn = get_db_connection()
    crew = conn.execute('SELECT * FROM crew WHERE country_id = ?', (country_id,)).fetchall()
    conn.close()
    return [dict(c) for c in crew]

def recruit_crew_member(country_id, role):
    conn = get_db_connection()
    country = conn.execute('SELECT funds FROM countries WHERE id = ?', (country_id,)).fetchone()
    cost = 1000000.0
    
    # Normalize role
    role = role.title() # Ensure 'engineer' becomes 'Engineer'
    
    if country['funds'] < cost:
        conn.close()
        return False, f"INSUFFICIENT FUNDS. RECRUITMENT COSTS €{cost:,.0f}"
    
    # We create a random name
    first_names = ['James', 'Jean-Luc', 'Kathryn', 'Benjamin', 'Nyota', 'Spock', 'Leonard', 'Beverly', 'Geordi', 'Data', 'Worf', 'Jadzia', 'Seven', 'Montgomery', 'Hikaru', 'Pavel']
    last_names = ['Kirk', 'Picard', 'Janeway', 'Sisko', 'Uhura', 'McCoy', 'Crusher', 'La Forge', 'Dax', 'Scott', 'Paris', 'Torres', 'Kim', 'Sulu', 'Chekov']
    
    name = f"{random.choice(first_names)} {random.choice(last_names)}"
    
    desc_map = {
        'Hacker': 'Cyber-Warfare Specialist',
        'Science': 'Science Officer',
        'Medical': 'Chief Medical Officer',
        'Captain': 'Commanding Officer',
        'Engineer': 'Chief Engineer'
    }
    
    conn.execute('UPDATE countries SET funds = funds - ? WHERE id = ?', (cost, country_id))
    conn.execute('INSERT INTO crew (name, role, country_id, description) VALUES (?, ?, ?, ?)', 
                 (name, role, country_id, desc_map.get(role, 'Crew Member')))
    conn.commit()
    conn.close()
    return True, f"RECRUITED {role.upper()}: {name}"

def perform_hack(country_id, planet_id):
    conn = get_db_connection()
    
    # Check for hacker
    hacker = conn.execute("SELECT * FROM crew WHERE country_id = ? AND role = 'Hacker' AND status = 'Active'", (country_id,)).fetchone()
    if not hacker:
        conn.close()
        return False, "HACK FAILED: NO ACTIVE HACKER IN CREW."
    
    planet = conn.execute("SELECT * FROM planets WHERE id = ?", (planet_id,)).fetchone()
    if not planet:
        conn.close()
        return False, "TARGET NOT FOUND."
        
    # Hack logic: Extract data = Money
    base_payout = 50000
    payout = base_payout * hacker['skill_level'] + random.randint(0, 50000)
    
    conn.execute("UPDATE countries SET funds = funds + ? WHERE id = ?", (payout, country_id))
    
    msg = f"HACK SUCCESSFUL. DATA SOLD FOR €{payout:,.0f}."

    # Skill up chance (30%)
    if random.random() < 0.3:
        conn.execute("UPDATE crew SET skill_level = skill_level + 1 WHERE id = ?", (hacker['id'],))
        msg += f" {hacker['name']} LEVEL UP!"
        
    conn.commit()
    conn.close()
    return True, msg

def train_crew_member(country_id, crew_id):
    conn = get_db_connection()
    member = conn.execute("SELECT * FROM crew WHERE id = ? AND country_id = ?", (crew_id, country_id)).fetchone()
    
    if not member:
        conn.close()
        return False, "CREW MEMBER NOT FOUND."
        
    current_level = member['skill_level']
    cost = 500000.0 * current_level
    
    funds = conn.execute("SELECT funds FROM countries WHERE id = ?", (country_id,)).fetchone()['funds']
    
    if funds < cost:
        conn.close()
        return False, f"INSUFFICIENT FUNDS. TRAINING COSTS €{cost:,.0f}"
        
    conn.execute("UPDATE countries SET funds = funds - ? WHERE id = ?", (cost, country_id))
    conn.execute("UPDATE crew SET skill_level = skill_level + 1 WHERE id = ?", (crew_id,))
    
    conn.commit()
    conn.close()
    return True, f"TRAINING COMPLETE. {member['name']} PROMOTED TO LEVEL {current_level + 1}."

# --- Ship Management ---

def get_available_ships():
    conn = get_db_connection()
    ships = conn.execute('SELECT * FROM ships ORDER BY cost ASC').fetchall()
    conn.close()
    return [dict(s) for s in ships]

def get_country_fleet(country_id):
    conn = get_db_connection()
    fleet = conn.execute('''
        SELECT cs.*, s.class, s.max_armor as base_armor, s.max_shield as base_shield, s.cargo_capacity as base_capacity
        FROM country_ships cs
        JOIN ships s ON cs.ship_id = s.id
        WHERE cs.country_id = ?
    ''', (country_id,)).fetchall()
    
    # Calculate current cargo load
    inv = conn.execute('SELECT SUM(quantity) as total_mass FROM inventory WHERE country_id = ?', (country_id,)).fetchone()
    current_mass = inv['total_mass'] if inv['total_mass'] else 0
    
    fleet_list = []
    for f in fleet:
        ship = dict(f)
        ship['is_active'] = bool(ship['is_active'])
        
        # Apply Upgrades
        upgrades = conn.execute('SELECT * FROM ship_upgrades WHERE ship_instance_id = ?', (ship['id'],)).fetchall()
        
        # Defaults
        ship['max_armor'] = ship['base_armor']
        ship['max_shield'] = ship['base_shield']
        ship['cargo_capacity'] = ship['base_capacity']
        
        for u in upgrades:
            lvl = u['level']
            if u['upgrade_type'] == 'armor':
                ship['max_armor'] += ship['base_armor'] * 0.1 * lvl
            elif u['upgrade_type'] == 'shield':
                ship['max_shield'] += ship['base_shield'] * 0.1 * lvl
            elif u['upgrade_type'] == 'cargo':
                ship['cargo_capacity'] += ship['base_capacity'] * 0.2 * lvl
        
        ship['current_cargo'] = current_mass if ship['is_active'] else 0 
        fleet_list.append(ship)
        
    conn.close()
    return fleet_list

def purchase_ship(country_id, ship_id):
    conn = get_db_connection()
    country = conn.execute('SELECT funds FROM countries WHERE id = ?', (country_id,)).fetchone()
    ship = conn.execute('SELECT * FROM ships WHERE id = ?', (ship_id,)).fetchone()
    
    if country['funds'] < ship['cost']:
        conn.close()
        return False, "INSUFFICIENT FUNDS."
        
    conn.execute('UPDATE countries SET funds = funds - ? WHERE id = ?', (ship['cost'], country_id))
    
    # Generate name
    prefix = "USS "
    name_pool = ["Enterprise", "Voyager", "Defiant", "Discovery", "Excelsior", "Reliant", "Grissom", "Saratoga", "Yorktown", "Farragut"]
    ship_name = f"{prefix}{random.choice(name_pool)}-{random.randint(1, 999)}"
    
    conn.execute('''INSERT INTO country_ships (country_id, ship_id, name, current_armor, current_shield)
                    VALUES (?, ?, ?, ?, ?)''', 
                    (country_id, ship_id, ship_name, ship['max_armor'], ship['max_shield']))
    
    conn.commit()
    conn.close()
    return True, f"COMMISSIONED NEW VESSEL: {ship_name} ({ship['class']})"

def set_active_ship(country_id, ship_instance_id):
    conn = get_db_connection()
    conn.execute('UPDATE country_ships SET is_active = 0 WHERE country_id = ?', (country_id,))
    conn.execute('UPDATE country_ships SET is_active = 1 WHERE id = ? AND country_id = ?', (ship_instance_id, country_id))
    conn.commit()
    conn.close()
    return True, "FLAGSHIP DESIGNATED."

def repair_ship(country_id, ship_instance_id):
    conn = get_db_connection()
    ship = conn.execute('''
        SELECT cs.*, s.max_armor, s.cost
        FROM country_ships cs
        JOIN ships s ON cs.ship_id = s.id
        WHERE cs.id = ? AND cs.country_id = ?
    ''', (ship_instance_id, country_id)).fetchone()
    
    if not ship:
        conn.close()
        return False, "SHIP NOT FOUND."
        
    damage = ship['max_armor'] - ship['current_armor']
    if damage <= 0:
        conn.close()
        return False, "HULL INTEGRITY 100%."
        
    cost = damage * 500 # 500 per armor point
    funds = conn.execute('SELECT funds FROM countries WHERE id = ?', (country_id,)).fetchone()['funds']
    
    if funds < cost:
        conn.close()
        return False, f"INSUFFICIENT FUNDS. REPAIR COST: €{cost:,.0f}"
        
    conn.execute('UPDATE countries SET funds = funds - ? WHERE id = ?', (cost, country_id))
    conn.execute('UPDATE country_ships SET current_armor = ? WHERE id = ?', (ship['max_armor'], ship_instance_id))
    conn.commit()
    conn.close()
    return True, f"HULL REPAIRED FOR €{cost:,.0f}"

# --- Planetside Operations ---

def get_country_transport_vessels(country_id):
    conn = get_db_connection()
    vessels = conn.execute('''
        SELECT ctv.*, tv.name as model_name, tv.type, tv.max_armor, tv.max_capacity, tv.max_fuel, tv.base_speed,
               tv.can_store_solid, tv.can_store_liquid, tv.can_store_gas, tv.description
        FROM country_transport_vessels ctv
        JOIN transport_vessels tv ON ctv.vessel_id = tv.id
        WHERE ctv.country_id = ?
    ''', (country_id,)).fetchall()
    
    result = []
    for v in vessels:
        v_dict = dict(v)
        # Calculate current cargo load from planetside_inventory
        inv = conn.execute('SELECT SUM(quantity) as total FROM planetside_inventory WHERE vessel_instance_id = ?', (v['id'],)).fetchone()
        v_dict['current_capacity_used'] = inv['total'] if inv['total'] else 0
        result.append(v_dict)
    conn.close()
    return result

def get_active_transport_vessel(country_id):
    vessels = get_country_transport_vessels(country_id)
    return next((v for v in vessels if v['is_active']), None)

def set_active_transport_vessel(country_id, vessel_instance_id):
    conn = get_db_connection()
    conn.execute('UPDATE country_transport_vessels SET is_active = 0 WHERE country_id = ?', (country_id,))
    conn.execute('UPDATE country_transport_vessels SET is_active = 1 WHERE id = ? AND country_id = ?', (vessel_instance_id, country_id))
    conn.commit()
    conn.close()

def move_transport_vessel(vessel_instance_id, dx, dy, planet_id):
    conn = get_db_connection()
    vessel = conn.execute('''
        SELECT ctv.*, tv.base_speed, tv.max_capacity, tv.max_fuel
        FROM country_transport_vessels ctv
        JOIN transport_vessels tv ON ctv.vessel_id = tv.id
        WHERE ctv.id = ?
    ''', (vessel_instance_id,)).fetchone()
    
    planet = conn.execute('SELECT gravity, atmosphere_density FROM planets WHERE id = ?', (planet_id,)).fetchone()
    
    if not vessel or vessel['current_fuel'] <= 0:
        conn.close()
        return False
        
    inv = conn.execute('SELECT SUM(quantity) as total FROM planetside_inventory WHERE vessel_instance_id = ?', (vessel_instance_id,)).fetchone()
    current_load = inv['total'] if inv['total'] else 0
    
    # Physics: Gravity and Load impact speed
    gravity = planet['gravity'] if planet else 1.0
    load_factor = current_load / vessel['max_capacity']
    
    speed = vessel['base_speed'] / (gravity * (1.0 + load_factor))
    
    # Fuel Consumption
    fuel_cost = 0.5 * gravity * (1.0 + load_factor)
    new_fuel = max(0, vessel['current_fuel'] - fuel_cost)
    
    new_x = max(0, min(800, vessel['current_x'] + dx * speed))
    new_y = max(0, min(400, vessel['current_y'] + dy * speed))
    
    conn.execute('UPDATE country_transport_vessels SET current_x = ?, current_y = ?, current_fuel = ? WHERE id = ?', (new_x, new_y, new_fuel, vessel_instance_id))
    conn.commit()
    conn.close()
    return True

def refuel_vessel(country_id, vessel_instance_id):
    conn = get_db_connection()
    vessel = conn.execute('''
        SELECT ctv.current_fuel, tv.max_fuel, tv.cost
        FROM country_transport_vessels ctv
        JOIN transport_vessels tv ON ctv.vessel_id = tv.id
        WHERE ctv.id = ?
    ''', (vessel_instance_id,)).fetchone()
    
    fuel_needed = vessel['max_fuel'] - vessel['current_fuel']
    cost = fuel_needed * 1000.0 # 1000 per fuel unit
    
    funds = conn.execute('SELECT funds FROM countries WHERE id = ?', (country_id,)).fetchone()['funds']
    if funds < cost:
        conn.close()
        return False, "INSUFFICIENT FUNDS."
        
    conn.execute('UPDATE countries SET funds = funds - ? WHERE id = ?', (cost, country_id))
    conn.execute('UPDATE country_transport_vessels SET current_fuel = ? WHERE id = ?', (vessel['max_fuel'], vessel_instance_id))
    conn.commit()
    conn.close()
    return True, f"REFUELED VESSEL FOR €{cost:,.0f}."

def generate_tactical_surface_map(planet_id, vessel):
    # This is the "Second Map Type" (Local/Tactical)
    img_bytes = generate_surface_map(planet_id) # Reuse base surface map
    img = Image.open(img_bytes)
    draw = ImageDraw.Draw(img)
    
    # Draw Vessel Icon
    vx, vy = vessel['current_x'], vessel['current_y']
    v_type = vessel['type']
    
    if v_type == 'Hovercraft':
        # Draw Hovercraft icon (diamond shape)
        draw.polygon([(vx, vy-15), (vx+10, vy), (vx, vy+15), (vx-10, vy)], fill='cyan', outline='white')
        draw.text((vx-20, vy-25), "HOVERCRAFT", fill="cyan")
    else:
        # Draw Wheeled icon (rectangle with circles)
        draw.rectangle([vx-12, vy-8, vx+12, vy+8], fill='orange', outline='white')
        draw.ellipse([vx-14, vy-10, vx-8, vy-4], fill='black') # Wheels
        draw.ellipse([vx+8, vy-10, vx+14, vy-4], fill='black')
        draw.ellipse([vx-14, vy+4, vx-8, vy+10], fill='black')
        draw.ellipse([vx+8, vy+4, vx+14, vy+10], fill='black')
        draw.text((vx-20, vy-25), "ROVER", fill="orange")

    # Draw Armor Bar
    armor_pct = vessel['current_armor'] / vessel['max_armor']
    draw.rectangle([vx-20, vy+20, vx+20, vy+25], outline='white')
    draw.rectangle([vx-20, vy+20, vx-20 + (40 * armor_pct), vy+25], fill='green' if armor_pct > 0.5 else 'red')
    
    # Draw Fuel Bar
    fuel_pct = vessel['current_fuel'] / vessel['max_fuel']
    draw.rectangle([vx-20, vy+27, vx+20, vy+32], outline='white')
    draw.rectangle([vx-20, vy+27, vx-20 + (40 * fuel_pct), vy+32], fill='yellow')

    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)
    return img_byte_arr

def collect_resource_planetside(vessel_instance_id, planet_id):
    conn = get_db_connection()
    vessel = conn.execute('''
        SELECT ctv.*, tv.max_capacity, tv.can_store_solid, tv.can_store_liquid, tv.can_store_gas
        FROM country_transport_vessels ctv
        JOIN transport_vessels tv ON ctv.vessel_id = tv.id
        WHERE ctv.id = ?
    ''', (vessel_instance_id,)).fetchone()
    
    pois = get_planet_pois(planet_id)
    vx, vy = vessel['current_x'], vessel['current_y']
    
    collected_msg = ""
    for poi in pois:
        dist = math.sqrt((vx - poi['x'])**2 + (vy - poi['y'])**2)
        if dist < 30: # Within interaction range
            # Map POI type to resources
            poi_res_map = {
                'MINERALS': ['Iron-Nickel', 'Platinum', 'Gold', 'Titanium'],
                'ENERGY': ['Energy Crystals', 'Helium-3'],
                'LIFE': ['Exotic Flora'],
                'RUINS': ['Anomalous Data']
            }
            res_names = poi_res_map.get(poi['type'], ['Iron-Nickel'])
            res_name = random.choice(res_names)
            res = conn.execute('SELECT * FROM resources WHERE name = ?', (res_name,)).fetchone()
            
            # Check vessel storage capability
            can_store = False
            if res['state'] == 'solid' and vessel['can_store_solid']: can_store = True
            elif res['state'] == 'liquid' and (vessel['can_store_liquid'] or vessel['upgraded_liquid']): can_store = True
            elif res['state'] == 'gas' and (vessel['can_store_gas'] or vessel['upgraded_gas']): can_store = True
            elif res['state'] in ['data', 'energy', 'life']: can_store = True # Specialized/Manual
            
            if not can_store:
                return f"INCOMPATIBLE STORAGE: Cannot store {res['state']} resources."

            # Check capacity
            inv = conn.execute('SELECT SUM(quantity) as total FROM planetside_inventory WHERE vessel_instance_id = ?', (vessel_instance_id,)).fetchone()
            current_load = inv['total'] if inv['total'] else 0
            
            amount = random.randint(100, 1000)
            if current_load + amount > vessel['max_capacity']:
                amount = vessel['max_capacity'] - current_load
                if amount <= 0: return "VESSEL FULL."

            # Update inventory
            row = conn.execute('SELECT * FROM planetside_inventory WHERE vessel_instance_id = ? AND resource_id = ?', (vessel_instance_id, res['id'])).fetchone()
            if row:
                conn.execute('UPDATE planetside_inventory SET quantity = quantity + ? WHERE id = ?', (amount, row['id']))
            else:
                conn.execute('INSERT INTO planetside_inventory (vessel_instance_id, resource_id, quantity) VALUES (?, ?, ?)', (vessel_instance_id, res['id'], amount))
            
            conn.commit()
            collected_msg = f"COLLECTED {amount}g of {res_name}."
            break
            
    conn.close()
    return collected_msg

def return_to_ship(country_id, vessel_instance_id):
    # Transfer all planetside inventory to main inventory
    conn = get_db_connection()
    planetside_inv = conn.execute('SELECT * FROM planetside_inventory WHERE vessel_instance_id = ?', (vessel_instance_id,)).fetchall()
    
    for item in planetside_inv:
        res_id = item['resource_id']
        qty = item['quantity']
        
        row = conn.execute('SELECT * FROM inventory WHERE country_id = ? AND resource_id = ?', (country_id, res_id)).fetchone()
        if row:
            conn.execute('UPDATE inventory SET quantity = quantity + ? WHERE id = ?', (qty, row['id']))
        else:
            conn.execute('INSERT INTO inventory (country_id, resource_id, quantity) VALUES (?, ?, ?)', (country_id, res_id, qty))
            
    conn.execute('DELETE FROM planetside_inventory WHERE vessel_instance_id = ?', (vessel_instance_id,))
    conn.commit()
    conn.close()
    return True

def check_teleporter_unlock(country_id):
    conn = get_db_connection()
    skill_sum_row = conn.execute('SELECT SUM(level) FROM country_skills WHERE country_id = ?', (country_id,)).fetchone()
    skill_sum = skill_sum_row[0] if skill_sum_row[0] else 0
    res_sum_row = conn.execute('SELECT SUM(quantity) FROM inventory WHERE country_id = ?', (country_id,)).fetchone()
    res_sum = res_sum_row[0] if res_sum_row[0] else 0
    equip_count_row = conn.execute('SELECT COUNT(DISTINCT equipment_id) FROM country_equipment WHERE country_id = ?', (country_id,)).fetchone()
    equip_count = equip_count_row[0] if equip_count_row[0] else 0
    conn.close()
    
    if skill_sum >= 10 and res_sum >= 100000 and equip_count >= 3:
        return True
    return False

def purchase_vessel_upgrade(country_id, vessel_instance_id, upgrade_type):
    conn = get_db_connection()
    cost = 250000.0
    country = conn.execute('SELECT funds FROM countries WHERE id = ?', (country_id,)).fetchone()
    
    if country['funds'] < cost:
        conn.close()
        return False, "INSUFFICIENT FUNDS."
        
    if upgrade_type == 'liquid':
        conn.execute('UPDATE country_transport_vessels SET upgraded_liquid = 1 WHERE id = ?', (vessel_instance_id,))
    elif upgrade_type == 'gas':
        conn.execute('UPDATE country_transport_vessels SET upgraded_gas = 1 WHERE id = ?', (vessel_instance_id,))
    else:
        conn.close()
        return False, "INVALID UPGRADE TYPE."
        
    conn.execute('UPDATE countries SET funds = funds - ? WHERE id = ?', (cost, country_id))
    conn.commit()
    conn.close()
    return True, f"UPGRADED {upgrade_type.upper()} STORAGE."

def perform_historical_scan(center_x, center_y, center_z):
    # This captures light from the past
    # It generates "Echoes" instead of current physical objects
    random.seed(f"history_{center_x}_{center_y}_{center_z}")
    
    echoes = []
    num_echoes = random.randint(2, 5)
    
    echo_types = [
        {'name': 'Ancient Shipwreck', 'color': '#808080', 'desc': 'A ghost ship from the early Warp era.'},
        {'name': 'Extinct Colony Trace', 'color': '#FF69B4', 'desc': 'Faint energy signatures of a lost civilization.'},
        {'name': 'Depleted Monolith', 'color': '#00FF7F', 'desc': 'A mysterious structure that existed 10,000 years ago.'},
        {'name': 'Supernova Remnant Echo', 'color': '#FFD700', 'desc': 'The flash of a star that died long ago.'}
    ]
    
    for i in range(num_echoes):
        etype = random.choice(echo_types)
        echoes.append({
            'scan_index': f"E-{i+1}",
            'type': 'echo',
            'name': etype['name'],
            'color_hex': etype['color'],
            'description': etype['desc'],
            'x': center_x + random.randint(-150, 150),
            'y': center_y + random.randint(-80, 80),
            'z': center_z + random.randint(-40, 40),
            'is_historical': True
        })
        
    return echoes

# --- Engineering ---

def get_ship_upgrades(ship_instance_id):
    conn = get_db_connection()
    upgrades = conn.execute('SELECT * FROM ship_upgrades WHERE ship_instance_id = ?', (ship_instance_id,)).fetchall()
    conn.close()
    return {u['upgrade_type']: u['level'] for u in upgrades}

def get_upgrade_cost(upgrade_type, current_level):
    # Base Costs
    credits = 0; resources = []
    
    if upgrade_type == 'armor':
        credits = 5000 * (current_level + 1)
        resources = [{'name': 'Iron-Nickel', 'amount': 100 * (current_level + 1)}]
    elif upgrade_type == 'shield':
        credits = 10000 * (current_level + 1)
        resources = [{'name': 'Gold', 'amount': 20 * (current_level + 1)}]
    elif upgrade_type == 'cargo':
        credits = 8000 * (current_level + 1)
        resources = [{'name': 'Titanium', 'amount': 50 * (current_level + 1)}]
        
    return credits, resources

def craft_ship_upgrade(country_id, ship_instance_id, upgrade_type):
    conn = get_db_connection()
    
    # Check current level
    row = conn.execute('SELECT level FROM ship_upgrades WHERE ship_instance_id = ? AND upgrade_type = ?', (ship_instance_id, upgrade_type)).fetchone()
    current_level = row['level'] if row else 0
    
    if current_level >= 5: # Max level 5
        conn.close()
        return False, "MAX UPGRADE LEVEL REACHED."

    cost_credits, cost_resources = get_upgrade_cost(upgrade_type, current_level)
    
    # Check Funds
    funds = conn.execute('SELECT funds FROM countries WHERE id = ?', (country_id,)).fetchone()['funds']
    if funds < cost_credits:
        conn.close()
        return False, f"INSUFFICIENT FUNDS. NEED €{cost_credits:,.0f}"

    # Check Resources
    for res in cost_resources:
        inv = conn.execute('''
            SELECT quantity FROM inventory 
            JOIN resources r ON inventory.resource_id = r.id
            WHERE country_id = ? AND r.name = ?
        ''', (country_id, res['name'])).fetchone()
        
        if not inv or inv['quantity'] < res['amount']:
            conn.close()
            return False, f"MISSING RESOURCES: {res['amount']}g {res['name']}"

    # Deduct Cost
    conn.execute('UPDATE countries SET funds = funds - ? WHERE id = ?', (cost_credits, country_id))
    for res in cost_resources:
        res_id = conn.execute('SELECT id FROM resources WHERE name = ?', (res['name'],)).fetchone()['id']
        conn.execute('UPDATE inventory SET quantity = quantity - ? WHERE country_id = ? AND resource_id = ?', (res['amount'], country_id, res_id))

    # Apply Upgrade
    if row:
        conn.execute('UPDATE ship_upgrades SET level = level + 1 WHERE ship_instance_id = ? AND upgrade_type = ?', (ship_instance_id, upgrade_type))
    else:
        conn.execute('INSERT INTO ship_upgrades (ship_instance_id, upgrade_type, level) VALUES (?, ?, 1)', (ship_instance_id, upgrade_type))
        
    # Update Ship Stats
    ship = conn.execute('SELECT * FROM country_ships WHERE id = ?', (ship_instance_id,)).fetchone()
    ship_base = conn.execute('SELECT * FROM ships WHERE id = ?', (ship['ship_id'],)).fetchone()
    
    # Calculate new max based on base + (level * bonus)
    # Armor: +10% base per level
    # Shield: +10% base per level
    # Cargo: +20% base per level
    
    new_level = current_level + 1
    
    if upgrade_type == 'armor':
        bonus = ship_base['max_armor'] * 0.1 * new_level
    
    conn.commit()
    conn.close()
    return True, f"UPGRADE SUCCESSFUL: {upgrade_type.upper()} LEVEL {new_level}"

def perform_engineering_action(country_id, action_type):
    conn = get_db_connection()
    
    # Check for Engineer
    engineer = conn.execute("SELECT * FROM crew WHERE country_id = ? AND role = 'Engineer' AND status = 'Active'", (country_id,)).fetchone()
    if not engineer:
        conn.close()
        return False, "ACTION FAILED: NO CHIEF ENGINEER."

    ship = conn.execute("SELECT * FROM country_ships WHERE country_id = ? AND is_active = 1", (country_id,)).fetchone()
    if not ship:
        conn.close()
        return False, "NO ACTIVE SHIP."
        
    ship_base = conn.execute("SELECT * FROM ships WHERE id = ?", (ship['ship_id'],)).fetchone()

    msg = ""
    success = False
    
    if action_type == 'field_repair':
        # Cost: 500 Iron-Nickel
        cost_res = 'Iron-Nickel'; cost_amt = 500
        inv = conn.execute("SELECT quantity, inventory.id FROM inventory JOIN resources r ON inventory.resource_id = r.id WHERE country_id = ? AND r.name = ?", (country_id, cost_res)).fetchone()
        
        if not inv or inv['quantity'] < cost_amt:
            conn.close()
            return False, f"NEED {cost_amt}g {cost_res}."
            
        repair_amount = ship_base['max_armor'] * 0.25 # 25% repair
        new_armor = min(ship_base['max_armor'], ship['current_armor'] + repair_amount)
        
        conn.execute("UPDATE country_ships SET current_armor = ? WHERE id = ?", (new_armor, ship['id']))
        conn.execute("UPDATE inventory SET quantity = quantity - ? WHERE id = ?", (cost_amt, inv['id']))
        msg = f"FIELD REPAIR COMPLETE. HULL AT {new_armor:.0f}."
        success = True
        
    elif action_type == 'shield_boost':
        # Cost: 100 Energy Crystals
        cost_res = 'Energy Crystals'; cost_amt = 100
        inv = conn.execute("SELECT quantity, inventory.id FROM inventory JOIN resources r ON inventory.resource_id = r.id WHERE country_id = ? AND r.name = ?", (country_id, cost_res)).fetchone()
        
        if not inv or inv['quantity'] < cost_amt:
            conn.close()
            return False, f"NEED {cost_amt}g {cost_res}."
            
        # Overcharge shields to 150% temporarily? Or just restore full + 20%?
        # Let's just restore 50% shield.
        repair_amount = ship_base['max_shield'] * 0.5
        new_shield = min(ship_base['max_shield'] * 1.5, ship['current_shield'] + repair_amount) # Allow overcharge up to 150%
        
        conn.execute("UPDATE country_ships SET current_shield = ? WHERE id = ?", (new_shield, ship['id']))
        conn.execute("UPDATE inventory SET quantity = quantity - ? WHERE id = ?", (cost_amt, inv['id']))
        msg = f"SHIELDS BOOSTED TO {new_shield:.0f}."
        success = True

    conn.commit()
    conn.close()
    return success, msg


