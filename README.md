# 🌌 Space Resource Scanner & Miner

Welcome to the **Space Resource Scanner & Miner** console. This application is a tactical simulation of intergalactic resource exploration, extraction, and global trade, designed with a high-fidelity **LCARS (Library Computer Access/Retrieval System)** interface.

## 🚀 Overview

The console allows operators to scan deep space sectors using 3D coordinates (X, Y, Z), identify valuable real-world minerals, manage personnel training, acquire advanced mining technology, and facilitate international trade between major terrestrial powers.

## 🛠️ Tech Stack

- **Backend:** Python 3.13 with Flask
- **Database:** SQLite 3 (Dynamic Universe Model)
- **Mapping Engine:** Pillow (Server-side procedural sensor map generation)
- **Data Export:** 
    - `fpdf2` (Mission Status Reports)
    - `pandas` / `openpyxl` (Strategic Resource Spreadsheets)
    - `python-pptx` (Executive Briefing Slides)
- **Styling:** Custom CSS (Star Trek LCARS Design Language)

## ✨ Key Features

### 📡 Deep Space Sensor Array
- **Coordinate Scanning:** Input manual X, Y, and Z coordinates to target specific sectors of the local cluster.
- **Orbital Mechanics:** Features a simulated Lunar orbit. As mission time elapses, the Moon moves relative to Earth (0,0,0).
- **Procedural Anomalies:** Every scan is unique, detecting materials like Platinum, Helium-3, and Water Ice with precise pixel-to-list correlation.

### 💎 Economic & Logistics Engine
- **Multinational Management:** Switch between different countries (USA, Japan, EU, etc.), each with their own treasury and strategic reserves.
- **Resource Valuation:** Real-time valuation of assets in Euros per gram.
- **Mining Logistics:** Detailed predictions for human labor, AI drone requirements, operational duration, and mission cost.
- **Atmospheric Re-entry:** Multiple delivery methods (Parachutes, Thermal Pods, Space Elevators) with varying risk factors for atmospheric burn-up.

### 🎓 Personnel & Tech Progression
- **Skill Training:** Level up personnel in **Mining Operations**, **Laser Physics**, **Robotics**, and **Gas Dynamics**.
- **Equipment Requisition:** Acquire advanced tools like **Deep Core Bores**, **Plasma Cutters**, and **Ion Net Collectors**. Higher-tier gear requires specific skill certifications.

### 💹 Global Market Exchange
- **Dynamic Bidding:** Mined resources attract purchase orders from other global powers.
- **Trade Execution:** Facilitate the transfer of resources for capital to fund further deep-space expansion.

### 💾 Data Archival
- **Save Data To File:** Export comprehensive project datasets into professional PDF, XLSX, or PPTX formats.

## 🐳 Production Deployment (Docker)



To run the application in a production-ready environment using Docker:



1.  **Configure Environment:**

    Copy the example environment file and set your secret key:

    ```bash

    cp .env.example .env

    # Edit .env and set a secure FLASK_SECRET_KEY

    ```



2.  **Build & Run:**

    ```bash

    docker-compose up -d --build

    ```



3.  **Access Interface:**

    Navigate to `http://localhost` (Port 80).

    The application is served via Nginx, which proxies requests to Gunicorn running the Flask app.



4.  **Database Persistence:**

    The SQLite database is stored in the `./data` directory on your host machine, ensuring data persists across container restarts.



## 🛰️ Development Instructions (Local)



1.  **Initialize Database:**

    ```bash

    python init_db.py

    ```

2.  **Start Console:**

    ```bash

    python app.py

    ```

3.  **Access Interface:**

    Navigate to `http://127.0.0.1:5000`.



---

**OPERATIONAL STATUS:** SYSTEM ONLINE
**ENCRYPTION:** 256-BIT STARFLEET SECURE
**AUTHOR:** TATTLE TALE
