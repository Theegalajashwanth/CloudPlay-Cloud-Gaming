# CloudPlay – Cloud Gaming Infrastructure Prototype

A beginner-friendly Flask web application demonstrating the main ideas in the CloudPlay PBL report: user accounts, Space Arena workload/session assignment, multiple logical game servers, weighted load balancing, monitoring, auto-scaling, failure simulation and an admin dashboard.

## Requirements
- Python 3.10 or newer
- VS Code (recommended)
- Internet connection for the optional Google Fonts import in the stylesheet

## Run on Windows
1. Extract the ZIP file.
2. Open the extracted `CloudPlay` folder in VS Code.
3. Open **Terminal → New Terminal**.
4. Create and activate a virtual environment:

   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```

5. Install packages:

   ```powershell
   pip install -r requirements.txt
   ```

6. Start the application:

   ```powershell
   python app.py
   ```

7. Open http://127.0.0.1:5000 in your browser.

## Demo accounts
- Admin username: `admin`
- Admin password: `admin123`

You can also register a normal user. The admin account is created automatically the first time you start the app.

## Features to demonstrate
- Register and log in with a SQLite-backed account.
- Start a Space Arena demo session. The load balancer chooses the server with the lowest weighted CPU, RAM, player-count and latency score.
- Watch server metrics refresh automatically.
- Log in as `admin` to simulate traffic, stop a server for failure testing, and reset the demo.
- The monitor adjusts simulated CPU/RAM/latency and scales the local server fleet up or down within configured limits.

## Important project scope
This is an educational **infrastructure prototype**. The Space Arena area represents a game workload; it is not a full real-time streamed game. Server metrics and server fleet are simulated in one local Flask process. It does not provision actual AWS/Azure virtual machines or stream rendered video. For real cloud deployment, replace the local server simulator with cloud VM/container orchestration and secure the admin operations.

## Project structure
```text
CloudPlay/
├── app.py
├── requirements.txt
├── README.md
├── templates/
│   ├── base.html
│   ├── landing.html
│   ├── auth.html
│   └── dashboard.html
└── static/
    ├── css/style.css
    └── js/app.js
```

## GitHub
Create a new repository, then run these commands from this folder:
```bash
git init
git add .
git commit -m "Initial commit - CloudPlay"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/CloudPlay.git
git push -u origin main
```

Do not commit real passwords, API keys, or private credentials.
