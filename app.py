from flask import Flask, render_template, request, send_file, session, redirect, url_for, flash
from utils import (perform_scan, generate_sensor_map, calculate_mining_prediction, 
                   get_countries, execute_mining_operation, get_market_inventory,
                   get_country_details, get_available_equipment, get_country_equipment,
                   purchase_equipment, check_mining_capability, execute_trade,
                   get_country_skills, train_skill, export_as_spreadsheet, export_as_pdf, export_as_pptx,
                   get_crew_roster, recruit_crew_member, perform_hack,
                   get_available_ships, get_country_fleet, purchase_ship, set_active_ship, repair_ship,
                   generate_planet_visual, generate_surface_map, generate_ship_visual,
                   train_crew_member,
                   get_country_transport_vessels, get_active_transport_vessel,
                   set_active_transport_vessel, move_transport_vessel,
                   generate_tactical_surface_map, collect_resource_planetside,
                   return_to_ship, check_teleporter_unlock, purchase_vessel_upgrade,
                   repair_equipment, refuel_vessel, perform_historical_scan,
                   perform_engineering_action, craft_ship_upgrade, get_ship_upgrades)
import uuid
import datetime
import math
import io
import random

from werkzeug.middleware.proxy_fix import ProxyFix
import os

app = Flask(__name__)
# Apply ProxyFix middleware for correct handling of X-Forwarded headers behind Nginx
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'star_trek_rocks_enterprise_nx_01')

active_scans = {}

@app.context_processor
def inject_context():
    cid = session.get('selected_country_id', 1)
    details = get_country_details(cid)
    funds = details['funds'] if details else 0
    
    # Check for Mirror
    has_mirror = check_mining_capability(cid, 'mirror')
    
    # Get active ship info for global display
    from utils import get_db_connection
    conn = get_db_connection()
    active_ship = conn.execute('''
        SELECT cs.*, s.class FROM country_ships cs 
        JOIN ships s ON cs.ship_id = s.id 
        WHERE cs.country_id = ? AND cs.is_active = 1
    ''', (cid,)).fetchone()
    conn.close()
    
    vessel = get_active_transport_vessel(cid)
    teleporter_unlocked = check_teleporter_unlock(cid)
    
    return dict(all_countries=get_countries(), current_funds=funds, active_ship=active_ship, active_vessel=vessel, teleporter_unlocked=teleporter_unlocked, has_mirror=has_mirror)

@app.route('/')
def index():
    if 'mission_start' not in session:
        session['mission_start'] = datetime.datetime.now().timestamp()
        session['days_elapsed'] = 0
    if 'selected_country_id' not in session:
        session['selected_country_id'] = 1 
        session['selected_country_name'] = "United Federation (Global)"
    return render_template('index.html')

@app.route('/set_country/<int:country_id>')
def set_country(country_id):
    countries = get_countries()
    for c in countries:
        if c['id'] == country_id:
            session['selected_country_id'] = c['id']
            session['selected_country_name'] = c['name']
            break
    return redirect(request.referrer or url_for('index'))

@app.route('/ship_visual/<ship_class>')
def ship_visual(ship_class):
    img = generate_ship_visual(ship_class)
    return send_file(img, mimetype='image/png')

@app.route('/travel')
def travel():
    target = request.args.get('target', 'Sector')
    dest_url = request.args.get('dest_url', '/')
    return render_template('travel.html', target=target, dest_url=dest_url)

@app.route('/shipyard')
def view_shipyard():
    cid = session.get('selected_country_id', 1)
    fleet = get_country_fleet(cid)
    catalog = get_available_ships()
    
    # Planetside vessels
    from utils import get_country_transport_vessels, get_db_connection
    transport_fleet = get_country_transport_vessels(cid)
    conn = get_db_connection()
    transport_catalog = conn.execute('SELECT * FROM transport_vessels').fetchall()
    conn.close()
    
    return render_template('shipyard.html', fleet=fleet, catalog=catalog, 
                           transport_fleet=transport_fleet, transport_catalog=transport_catalog)

@app.route('/purchase_ship/<int:ship_id>')
def buy_ship(ship_id):
    cid = session.get('selected_country_id', 1)
    success, msg = purchase_ship(cid, ship_id)
    return render_template('mining_result.html', success=success, message=msg)

@app.route('/set_active_ship/<int:ship_instance_id>')
def make_ship_active(ship_instance_id):
    cid = session.get('selected_country_id', 1)
    set_active_ship(cid, ship_instance_id)
    return redirect(url_for('view_shipyard'))

@app.route('/repair_ship/<int:ship_instance_id>')
def repair_hull(ship_instance_id):
    cid = session.get('selected_country_id', 1)
    repair_ship(cid, ship_instance_id)
    return redirect(url_for('view_shipyard'))

@app.route('/purchase_vessel/<int:vessel_id>')
def buy_vessel(vessel_id):
    cid = session.get('selected_country_id', 1)
    from utils import get_db_connection
    conn = get_db_connection()
    country = conn.execute('SELECT funds FROM countries WHERE id = ?', (cid,)).fetchone()
    vessel = conn.execute('SELECT * FROM transport_vessels WHERE id = ?', (vessel_id,)).fetchone()
    
    if country['funds'] < vessel['cost']:
        conn.close()
        return render_template('mining_result.html', success=False, message="INSUFFICIENT FUNDS.")
        
    conn.execute('UPDATE countries SET funds = funds - ? WHERE id = ?', (vessel['cost'], cid))
    conn.execute('INSERT INTO country_transport_vessels (country_id, vessel_id, name, current_armor) VALUES (?, ?, ?, ?)', 
                 (cid, vessel_id, f"{vessel['name']}-{random.randint(1, 99)}", vessel['max_armor']))
    conn.commit()
    conn.close()
    return render_template('mining_result.html', success=True, message=f"PURCHASED {vessel['name']}.")

@app.route('/set_active_vessel/<int:vessel_instance_id>')
def make_vessel_active(vessel_instance_id):
    cid = session.get('selected_country_id', 1)
    set_active_transport_vessel(cid, vessel_instance_id)
    return redirect(url_for('view_shipyard'))

@app.route('/crew')
def view_crew():
    cid = session.get('selected_country_id', 1)
    crew_list = get_crew_roster(cid)
    return render_template('crew.html', crew=crew_list)

@app.route('/recruit/<role>')
def recruit(role):
    cid = session.get('selected_country_id', 1)
    success, msg = recruit_crew_member(cid, role)
    # Using mining_result template for consistency in feedback
    return render_template('mining_result.html', success=success, message=msg)

@app.route('/train_crew/<int:crew_id>')
def train_officer(crew_id):
    cid = session.get('selected_country_id', 1)
    success, msg = train_crew_member(cid, crew_id)
    return render_template('mining_result.html', success=success, message=msg)

@app.route('/hack_planet/<int:planet_id>')
def hack_planet(planet_id):
    cid = session.get('selected_country_id', 1)
    success, msg = perform_hack(cid, planet_id)
    return render_template('mining_result.html', success=success, message=msg)

@app.route('/orbit/<int:planet_id>')
def orbit_planet(planet_id):
    from utils import get_db_connection, get_planet_pois
    conn = get_db_connection()
    planet = conn.execute('SELECT * FROM planets WHERE id = ?', (planet_id,)).fetchone()
    conn.close()
    if not planet: return redirect(url_for('index'))
    pois = get_planet_pois(planet_id)
    return render_template('orbit.html', planet=planet, pois=pois)

@app.route('/inspect_poi/<int:planet_id>/<int:poi_id>')
def inspect_poi(planet_id, poi_id):
    from utils import get_planet_pois
    pois = get_planet_pois(planet_id)
    poi = next((p for p in pois if p['id'] == poi_id), None)
    if not poi: return redirect(url_for('orbit_planet', planet_id=planet_id))
    
    # Simple logic: rewarding the player based on POI type
    cid = session.get('selected_country_id', 1)
    from utils import get_db_connection
    conn = get_db_connection()
    
    msg = f"TRANSCEIVER LOG: Investigated {poi['type']} site. "
    if poi['type'] == 'MINERALS':
        amount = 50000
        conn.execute('UPDATE countries SET funds = funds + ? WHERE id = ?', (amount, cid))
        msg += f"Found surface deposits worth €{amount:,.0f}."
    elif poi['type'] == 'ENERGY':
        msg += "Detected stable energy signatures. Potential fuel source identified."
    elif poi['type'] == 'LIFE':
        msg += "Biological readings confirmed. Data uploaded to Science Council."
    else: # RUINS
        msg += "Ancient structures detected. Scans indicate high-tech remnants."
        
    conn.commit()
    conn.close()
    return render_template('mining_result.html', success=True, message=msg)

@app.route('/land/<int:planet_id>')
def land_on_planet(planet_id):
    cid = session.get('selected_country_id', 1)
    vessel = get_active_transport_vessel(cid)
    if not vessel:
        flash("NO ACTIVE TRANSPORT VESSEL. ACQUIRE ONE IN SHIPYARD.")
        return redirect(url_for('orbit_planet', planet_id=planet_id))
        
    from utils import get_db_connection
    conn = get_db_connection()
    planet = conn.execute('SELECT * FROM planets WHERE id = ?', (planet_id,)).fetchone()
    conn.close()
    
    return render_template('landing.html', planet=planet, vessel=vessel)

@app.route('/tactical_map/<int:planet_id>/<int:vessel_instance_id>')
def tactical_map(planet_id, vessel_instance_id):
    from utils import get_db_connection
    conn = get_db_connection()
    vessel = conn.execute('''
        SELECT ctv.*, tv.type, tv.max_armor, tv.max_fuel
        FROM country_transport_vessels ctv
        JOIN transport_vessels tv ON ctv.vessel_id = tv.id
        WHERE ctv.id = ?
    ''', (vessel_instance_id,)).fetchone()
    conn.close()
    
    if not vessel: return "Vessel not found", 404
    
    img = generate_tactical_surface_map(planet_id, vessel)
    return send_file(img, mimetype='image/png')

@app.route('/vessel_move/<int:vessel_instance_id>/<int:planet_id>/<dx>/<dy>')
def vessel_move(vessel_instance_id, planet_id, dx, dy):
    move_transport_vessel(vessel_instance_id, int(dx), int(dy), planet_id)
    return redirect(url_for('land_on_planet', planet_id=planet_id))

@app.route('/vessel_refuel/<int:vessel_instance_id>/<int:planet_id>')
def vessel_refuel(vessel_instance_id, planet_id):
    cid = session.get('selected_country_id', 1)
    success, msg = refuel_vessel(cid, vessel_instance_id)
    flash(msg)
    return redirect(url_for('land_on_planet', planet_id=planet_id))

@app.route('/vessel_collect/<int:vessel_instance_id>/<int:planet_id>')
def vessel_collect(vessel_instance_id, planet_id):
    msg = collect_resource_planetside(vessel_instance_id, planet_id)
    if msg: flash(msg)
    return redirect(url_for('land_on_planet', planet_id=planet_id))

@app.route('/vessel_return/<int:vessel_instance_id>/<int:planet_id>')
def vessel_return(vessel_instance_id, planet_id):
    cid = session.get('selected_country_id', 1)
    return_to_ship(cid, vessel_instance_id)
    return redirect(url_for('orbit_planet', planet_id=planet_id))

@app.route('/vessel_upgrade/<int:vessel_instance_id>/<int:planet_id>/<upgrade_type>')
def vessel_upgrade(vessel_instance_id, planet_id, upgrade_type):
    cid = session.get('selected_country_id', 1)
    success, msg = purchase_vessel_upgrade(cid, vessel_instance_id, upgrade_type)
    flash(msg)
    return redirect(url_for('land_on_planet', planet_id=planet_id))

@app.route('/teleport/<int:planet_id>')
def teleport(planet_id):
    cid = session.get('selected_country_id', 1)
    if check_teleporter_unlock(cid):
        flash("TELEPORTATION SUCCESSFUL. TRANSPORTED TO SURFACE COORDINATES.")
        return redirect(url_for('land_on_planet', planet_id=planet_id))
    else:
        flash("TELEPORTER OFFLINE. TECH LEVEL INSUFFICIENT.")
        return redirect(url_for('orbit_planet', planet_id=planet_id))

@app.route('/surface_map/<int:planet_id>')
def surface_map(planet_id):
    img = generate_surface_map(planet_id)
    if not img: return "Error", 404
    return send_file(img, mimetype='image/png')

@app.route('/scan', methods=['POST', 'GET'])
def scan():
    if request.method == 'POST':
        try:
            cx = int(request.form.get('coord_x', 0))
            cy = int(request.form.get('coord_y', 0))
            cz = int(request.form.get('coord_z', 0))
        except ValueError:
            cx=0; cy=0; cz=0
        session['days_elapsed'] = session.get('days_elapsed', 0) + 3
        scan_results, moon_pos = perform_scan(cx, cy, cz, session['days_elapsed'])
        scan_id = str(uuid.uuid4())
        active_scans[scan_id] = {'results': scan_results, 'center_x': cx, 'center_y': cy, 'center_z': cz, 'moon_pos': moon_pos}
        
        # Redirect to travel animation
        dest = url_for('scan', scan_id=scan_id)
        return redirect(url_for('travel', target=f"SECTOR [{cx},{cy},{cz}]", dest_url=dest))
    else:
        scan_id = request.args.get('scan_id'); selected_index = request.args.get('selected_index')
        if selected_index is not None: selected_index = int(selected_index)
        if not scan_id or scan_id not in active_scans: return redirect(url_for('index'))

    data = active_scans[scan_id]
    start_date = datetime.datetime.fromtimestamp(session['mission_start'])
    current_mission_date = start_date + datetime.timedelta(days=session['days_elapsed'])
    can_mine = False; mining_message = ""; selected_item = None
    cid = session.get('selected_country_id', 1)
    has_mirror = check_mining_capability(cid, 'mirror')

    if selected_index is not None and 0 <= selected_index < len(data['results']):
        selected_item = data['results'][selected_index]
        if selected_item.get('type') != 'planet': # Planets don't need mining equipment check yet
            can_mine = check_mining_capability(session['selected_country_id'], selected_item.get('required_equipment', 'drill'))
            if not can_mine: mining_message = f"MISSING EQUIPMENT: {selected_item.get('required_equipment', 'unknown').upper()}"

    return render_template('scan.html', scan_id=scan_id, results=data['results'], mission_date=current_mission_date.strftime("%Y-%m-%d"), days_elapsed=session['days_elapsed'], center_x=data['center_x'], center_y=data['center_y'], center_z=data['center_z'], selected_index=selected_index, selected_item=selected_item, can_mine=can_mine, mining_message=mining_message, has_mirror=has_mirror)

@app.route('/planet_visual/<planet_type>/<planet_name>')
def planet_visual(planet_type, planet_name):
    img_bytes = generate_planet_visual(planet_type, planet_name)
    return send_file(img_bytes, mimetype='image/png')

@app.route('/scan_image/<scan_id>')
def scan_image(scan_id):
    data = active_scans.get(scan_id)
    if not data: return "Expired", 404
    img_bytes = generate_sensor_map(data['results'], data['center_x'], data['center_y'], data['center_z'], data['moon_pos'])
    return send_file(img_bytes, mimetype='image/png')

@app.route('/historical_scan/<scan_id>')
def historical_scan(scan_id):
    data = active_scans.get(scan_id)
    if not data: return redirect(url_for('index'))
    
    # Generate echoes from the past
    echoes = perform_historical_scan(data['center_x'], data['center_y'], data['center_z'])
    
    # Merge echoes into current scan results (or replace? Let's add them)
    # To keep it simple, we'll replace current results with echoes for this view
    active_scans[scan_id]['results'] = echoes
    
    flash("QUANTUM MIRROR ACTIVE: VIEWING TEMPORAL ECHOES.")
    return redirect(url_for('scan', scan_id=scan_id))

@app.route('/predict/<scan_id>/<int:resource_index>')
def predict(scan_id, resource_index):
    data = active_scans.get(scan_id)
    if not data: return "Scan expired", 404
    item = data['results'][resource_index]
    dist = math.sqrt(item['x']**2 + item['y']**2 + item['z']**2)
    
    from utils import calculate_phenomenon_prediction
    if item.get('type') == 'phenomenon':
        prediction = calculate_phenomenon_prediction(item['phenomenon_id'], dist)
    elif item.get('type') == 'echo':
        # Echoes don't have resources, just a data value
        prediction = {
            'resource_name': 'Temporal Data',
            'quantity': 1,
            'total_cost': 5000,
            'total_value': 50000,
            'profit_margin': 45000,
            'time_hours': 1,
            'is_echo': True
        }
    else:
        prediction = calculate_mining_prediction(item['resource_id'], item['quantity'], dist)
        
    return render_template('prediction.html', data=prediction, scan_id=scan_id, resource_index=resource_index, countries=get_countries())

@app.route('/mine', methods=['POST'])
def mine():
    resource_id, quantity, target_country_id, cost, delivery_method = int(request.form.get('resource_id')), float(request.form.get('quantity')), int(request.form.get('target_country')), float(request.form.get('total_cost')), request.form.get('delivery_method')
    risk = 0.5
    if delivery_method == 'parachute': risk = 0.3
    elif delivery_method == 'pod': risk = 0.05
    elif delivery_method == 'tether': risk = 0.01
    success, message = execute_mining_operation(session['selected_country_id'], resource_id, quantity, risk, cost)
    return render_template('mining_result.html', success=success, message=message)

@app.route('/resources')
def view_resources():
    country_id = session.get('selected_country_id', 1)
    market_data = get_market_inventory(country_id)
    return render_template('resources.html', market_data=market_data)

@app.route('/sell', methods=['POST'])
def sell_resource():
    resource_id, quantity, buyer_id, price = int(request.form.get('resource_id')), float(request.form.get('quantity')), int(request.form.get('buyer_id')), float(request.form.get('price_per_gram'))
    success, msg = execute_trade(session.get('selected_country_id', 1), buyer_id, resource_id, quantity, price)
    return render_template('mining_result.html', success=success, message=msg)

@app.route('/equipment')
def view_equipment():
    cid = session.get('selected_country_id', 1)
    owned = get_country_equipment(cid)
    available = get_available_equipment()
    skills = get_country_skills(cid)
    
    skill_map = {s['skill_code']: s['level'] for s in skills}
    
    for item in available:
        item['owned'] = any(o['catalog_id'] == item['id'] for o in owned)
        user_level = skill_map.get(item['req_skill_code'], 0)
        item['can_buy'] = user_level >= item['req_skill_level']
        item['skill_status'] = f"{item['req_skill_code'].upper()} {user_level}/{item['req_skill_level']}"
        
    return render_template('equipment.html', equipment=available, owned_fleet=owned)

@app.route('/buy_equipment/<int:equip_id>')
def buy_equipment(equip_id):
    success, msg = purchase_equipment(session.get('selected_country_id', 1), equip_id)
    return redirect(url_for('view_equipment'))

@app.route('/repair/<int:ce_id>')
def repair(ce_id):
    success, msg = repair_equipment(session.get('selected_country_id', 1), ce_id)
    flash(msg)
    return redirect(url_for('view_equipment'))

@app.route('/training')
def view_training():
    return render_template('training.html', skills=get_country_skills(session.get('selected_country_id', 1)))

@app.route('/train/<skill_code>')
def train(skill_code):
    success, msg = train_skill(session.get('selected_country_id', 1), skill_code)
    return render_template('mining_result.html', success=success, message=msg)

# --- NEW: ENGINEERING ROUTES ---

@app.route('/engineering')
def view_engineering():
    cid = session.get('selected_country_id', 1)
    
    # Get Active Ship
    from utils import get_db_connection
    conn = get_db_connection()
    ship_row = conn.execute('''
        SELECT cs.*, s.max_armor as base_armor, s.max_shield as base_shield, s.cargo_capacity as base_capacity, s.name as ship_name
        FROM country_ships cs
        JOIN ships s ON cs.ship_id = s.id
        WHERE cs.country_id = ? AND cs.is_active = 1
    ''', (cid,)).fetchone()
    
    current_cargo = 0
    upgrades = {}
    ship = None
    
    if ship_row:
        ship = dict(ship_row)
        # Re-calc stats logic
        upgrades = get_ship_upgrades(ship['id'])
        
        # Defaults
        ship['max_armor'] = ship['base_armor']
        ship['max_shield'] = ship['base_shield']
        ship['cargo_capacity'] = ship['base_capacity']
        
        for type, lvl in upgrades.items():
            if type == 'armor': ship['max_armor'] += ship['base_armor'] * 0.1 * lvl
            elif type == 'shield': ship['max_shield'] += ship['base_shield'] * 0.1 * lvl
            elif type == 'cargo': ship['cargo_capacity'] += ship['base_capacity'] * 0.2 * lvl

        inv = conn.execute('SELECT SUM(quantity) as total FROM inventory WHERE country_id = ?', (cid,)).fetchone()
        current_cargo = inv['total'] if inv['total'] else 0

    # Get Engineer
    engineer = conn.execute("SELECT * FROM crew WHERE country_id = ? AND role = 'Engineer' AND status = 'Active'", (cid,)).fetchone()
    conn.close()
    
    return render_template('engineering.html', ship=ship, engineer=engineer, upgrades=upgrades, current_cargo=current_cargo)

@app.route('/perform_eng_action/<action>')
def perform_eng_action(action):
    cid = session.get('selected_country_id', 1)
    success, msg = perform_engineering_action(cid, action)
    if success:
        flash(msg)
        return redirect(url_for('view_engineering'))
    else:
        return render_template('mining_result.html', success=False, message=msg)

@app.route('/craft_upgrade/<int:ship_id>/<upgrade_type>')
def craft_upgrade(ship_id, upgrade_type):
    cid = session.get('selected_country_id', 1)
    success, msg = craft_ship_upgrade(cid, ship_id, upgrade_type)
    if success:
        flash(msg)
        return redirect(url_for('view_engineering'))
    else:
        return render_template('mining_result.html', success=False, message=msg)

# --- NEW: SAVE DATA ROUTES ---

@app.route('/save_options')
def save_options():
    return render_template('save_options.html')

@app.route('/export/<format_type>')
def export_data(format_type):
    cid = session.get('selected_country_id', 1)
    details = get_country_details(cid)
    cname = details['name']; funds = details['funds']

    if format_type == 'spreadsheet':
        file_obj = export_as_spreadsheet(cid)
        return send_file(file_obj, as_attachment=True, download_name=f"{cname}_Inventory.xlsx", mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    elif format_type == 'pdf':
        file_obj = export_as_pdf(cid, cname, funds)
        return send_file(file_obj, as_attachment=True, download_name=f"{cname}_MissionReport.pdf", mimetype='application/pdf')
    elif format_type == 'powerpoint':
        file_obj = export_as_pptx(cid, cname, funds)
        return send_file(file_obj, as_attachment=True, download_name=f"{cname}_Briefing.pptx", mimetype='application/vnd.openxmlformats-officedocument.presentationml.presentation')
    
    return redirect(url_for('index'))

@app.route('/reset')
def reset():
    session.clear(); return redirect(url_for('index'))

@app.route('/astrometrics')
def view_astrometrics():
    from utils import get_db_connection
    conn = get_db_connection()
    planets = conn.execute('SELECT * FROM planets ORDER BY name ASC').fetchall()
    conn.close()
    return render_template('astrometrics.html', planets=planets)

if __name__ == '__main__':
    # Only run in debug mode if executed directly (local development)
    app.run(debug=True, port=5000)
