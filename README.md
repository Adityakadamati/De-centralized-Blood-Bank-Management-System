# De-centralized Blood Bank Management System

A small web application that connects blood donors with people who need blood.
Each city keeps its own blood stock, so the system works without one central
store. Anyone can search a city to see how many units are available and which
donors are registered there.

## Features

- Register donors with name, age, blood group, phone and city
- Keep blood stock per city and blood group
- Search a city for available units and matching donors
- Validation for age, blood group and phone number

## Tech stack

- Python 3 (standard library only: `http.server`, `sqlite3`)
- SQL (SQLite) for storage
- HTML and CSS for the interface

No third-party packages are needed.

## Getting started

```bash
git clone https://github.com/<your-username>/blood-bank-management-system.git
cd blood-bank-management-system
python app.py
```

Then open http://127.0.0.1:8000 in your browser.

The database file `bloodbank.db` is created automatically on the first run from
`schema.sql`. To use a different location, set the `BLOOD_BANK_DB` environment
variable. To use a different port, set `PORT`.

## Project structure

```
blood-bank-management-system/
├── app.py            # Server, routes, validation and HTML pages
├── schema.sql        # Database tables
├── static/
│   └── style.css     # Page styling
├── .gitignore
└── README.md
```

## How it works

1. **Register donor** saves a donor row in the `donors` table after validation.
2. **Blood stock** stores one row per city and blood group in `blood_stock`.
   Saving the same city and blood group again updates the units.
3. **Search** looks up the stock and the donors for the chosen city and blood group.
